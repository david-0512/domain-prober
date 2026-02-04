import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .core import detect, ProbeResult
from .metrics import query_records, get_authoritative
from .exporter import start, update
from .infra import load_config, load_state, save_state, log_event
from .alert_rules import check_rules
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

def probe_domain(domain_cfg, cfg):
    name = domain_cfg["name"]
    rtypes = domain_cfg.get("record_types", ["A", "AAAA", "CNAME"])

    auth = {"ok": False, "ips": [], "cnames": [], "ttl": 0}
    try:
        ns = get_authoritative(name)
        ips, cnames, ttl = query_records(name, ns, rtypes, cfg["timeout_sec"])
        auth = {"ok": bool(ips or cnames), "ips": ips, "cnames": cnames, "ttl": ttl}
    except Exception:
        pass

    groups = {}
    for g, servers in cfg["dns_groups"].items():
        ips, cnames, ttl = [], [], 0
        for s in servers:
            i, c, t = query_records(name, s, rtypes, cfg["timeout_sec"])
            ips += i
            cnames += c
            ttl = ttl or t
        groups[g] = {
            "ips": list(set(ips)),
            "cnames": list(set(cnames)),
            "ttl": ttl,
            "ok": bool(ips or cnames)
        }

    return detect(name, groups, auth, cfg)

def alert(cfg, alerts):
    """
    接收 alert_rules 返回的告警列表并发送
    """
    for a in alerts:
        log_event({"msg": f"告警触发: {a['type']}", "domain": a.get("domain"), "level": a["level"]})
        send(cfg, a["msg"])

def main():
    log_event("系统启动...")
    cfg = load_config()
    log_event({"msg": "配置加载完成", "config": cfg})
    state = load_state()
    log_event({"msg": "状态加载完成", "state": state})

    start(9223)
    log_event({"msg": "指标服务器启动完成"})

    log_event("系统启动完成")

    while True:
        with ThreadPoolExecutor(max_workers=cfg["max_workers"]) as ex:
            fut_to_domain = {}
            for d in cfg["domains"]:
                start_ts = time.time()  # 记录线程任务开始时间
                fut = ex.submit(probe_domain, d, cfg)
                fut_to_domain[fut] = start_ts

            for f in as_completed(fut_to_domain):
                try:
                    r = f.result()
                    duration = time.time() - fut_to_domain[f]  # 计算耗时（秒）
                    log_event({"msg": "线程执行完成", "domain": r.domain, "duration_sec": round(duration, 3)})

                    # ---------- 开发模式注入随机告警 ----------
                    # r = inject_test_alerts(r)

                    # 更新状态
                    st = state.get(r.domain, {"consec": 0})
                    st["consec"] = st["consec"] + 1 if r.status == "POLLUTED" else 0
                    state[r.domain] = st

                    # Prometheus 更新
                    try:
                        update(r)
                    except Exception as e:
                        log_event({"msg": "Prometheus 更新失败", "domain": r.domain, "error": str(e)})

                    # 写入详细结果日志
                    try:
                        log_event(r.__dict__)
                    except Exception as e:
                        print(f"日志写入失败: {e}")

                    # ---------- 统一规则判断 ----------
                    try:
                        alerts = check_rules(cfg, r, state)
                    except Exception as e:
                        alerts = []
                        log_event({"msg": "规则检查失败", "domain": r.domain, "error": str(e)})

                    # ---------- 发送告警 ----------
                    if alerts:
                        log_event({"msg": "域名状态不对，开始告警", "domain": r.domain})
                        try:
                            alert(cfg, alerts)
                        except Exception as e:
                            log_event({"msg": "告警发送失败", "domain": r.domain, "error": str(e)})

                    save_state(state)
                    log_event({"msg": "记录状态，并开始休眠", "interval_sec": cfg["interval_sec"]}) 
                    time.sleep(cfg["interval_sec"])

                except Exception as e:
                    # 捕获 probe_domain 或整个任务异常
                    log_event({"msg": "线程任务异常", "error": str(e)})

main()