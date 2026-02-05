import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from .core import DNSProbe, DNSProbeResult, CDNProbe, CDNProbeResult, AlertEngine
from .exporter import start, update
from .infra import load_config, load_state, save_state, log_event
from .notifier import send

import random

def inject_test_alerts(result):
    """
    开发/测试模式专用：随机修改探测结果以触发告警规则
    - 10% 概率模拟 DNS_DOWN
    - 10% 概率模拟 POLLUTED
    - 10% 概率修改 TTL（过低或过高）
    """
    # 随机 DNS_DOWN
    if random.random() < 0.1:
        result.status = "DNS_DOWN"
    # 随机 POLLUTED
    elif random.random() < 0.1:
        result.status = "POLLUTED"
        result.score = max(result.score, 2)
    # 随机修改 TTL
    if random.random() < 0.1:
        result.ttl = random.choice([1, 10000])
    return result

def alert(cfg, alerts):
    """
    接收 alert_rules 返回的告警列表并发送
    """
    for a in alerts:
        log_event({"msg": f"告警触发: {a['type']}", "domain": a.get("domain"), "level": a["level"]})
        send(cfg, a["msg"])

def run_probe(probe_cls, cfg, alert_cfg, state, ex, engine):
    """
    通用探测执行器
    probe_cls: DNSProbe / CDNProbe
    """
    probe = probe_cls(alert_cfg)

    fut_to_domain = {}

    for d in alert_cfg["domains"]:
        start_ts = time.time()
        fut = ex.submit(probe.probe, d)
        fut_to_domain[fut] = start_ts

    for f in as_completed(fut_to_domain):
        try:
            r = f.result()
            log_event({"msg": "检查结果", "result": r.__dict__})

            duration = time.time() - fut_to_domain[f]

            log_event({
                "msg": "线程执行完成",
                "domain": r.domain,
                "duration_sec": round(duration, 3)
            })

            # ---------- 更新状态 ----------
            st = state.setdefault(r.domain, {"consec": 0})

            # DNS 用 status，CDN 用 connect_ok
            if hasattr(r, "status"):
                fail = (r.status == "POLLUTED")
            else:
                fail = (not getattr(r, "connect_ok", True))

            st["consec"] = st["consec"] + 1 if fail else 0

            # ---------- 统一规则引擎 ----------
            alerts = engine.check(r, state)

            # ---------- metrics ----------
            update(r, state)

            # ---------- log ----------
            log_event(r.__dict__)

            if alerts:
                log_event({"msg": "域名状态异常，发送告警", "domain": r.domain})
                alert(cfg, alerts)

        except Exception as e:
            err = traceback.format_exc()
            log_event({"msg": "线程任务异常", "error": err})

    save_state(state)

def main():
    log_event("系统启动...")

    cfg = load_config()
    state = load_state()

    engine = AlertEngine(cfg)

    start(9223)

    log_event("系统启动完成")

    while True:
        with ThreadPoolExecutor(max_workers=cfg["max_workers"]) as ex:
            # DNS
            run_probe(DNSProbe, cfg, cfg["dns_detection"], state, ex, engine)

            # CDN
            run_probe(CDNProbe, cfg, cfg["cdn_detection"], state, ex, engine)

        log_event({
            "msg": "记录状态，并开始休眠",
            "interval_sec": cfg["interval_sec"]
        })

        time.sleep(cfg["interval_sec"])

main()