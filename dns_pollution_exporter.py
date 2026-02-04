#!/usr/bin/env python3
import time, yaml, json, os
from concurrent.futures import ThreadPoolExecutor, as_completed

import dns.resolver, dns.message, dns.query, dns.rdatatype

from prometheus_client import (
    Gauge, start_http_server
)

# ================= 基础配置 =================
CONFIG = "config.yaml"
STATE = "state.json"
LOG = "logs/prober.jsonl"

STATUS_MAP = {
    "OK": 0,
    "DNS_DOWN": 1,
    "POLLUTED": 2,
}

# ================= Prometheus Metrics =================
g_status = Gauge(
    "dns_domain_status",
    "Domain status: 0=OK,1=DNS_DOWN,2=POLLUTED",
    ["domain"]
)

g_score = Gauge(
    "dns_domain_score",
    "DNS pollution score",
    ["domain"]
)

g_diff = Gauge(
    "dns_domain_diff",
    "DNS result diff between groups",
    ["domain"]
)

g_consecutive = Gauge(
    "dns_domain_consecutive",
    "Consecutive polluted count",
    ["domain"]
)

g_recursive_ok = Gauge(
    "dns_domain_recursive_ok",
    "Recursive DNS has answer (0/1)",
    ["domain", "group"]
)

g_authoritative_ok = Gauge(
    "dns_domain_authoritative_ok",
    "Authoritative DNS has answer (0/1)",
    ["domain"]
)

g_ttl = Gauge(
    "dns_domain_ttl",
    "Observed DNS TTL",
    ["domain", "group"]
)

# ================= 工具函数 =================

def ensure():
    os.makedirs("logs", exist_ok=True)

def load_yaml(p):
    with open(p, "r") as f:
        return yaml.safe_load(f)

def load_state():
    if not os.path.exists(STATE):
        return {}
    return json.load(open(STATE))

def save_state(s):
    json.dump(s, open(STATE,"w"), indent=2)

def log_json(obj):
    with open(LOG,"a") as f:
        f.write(json.dumps(obj, ensure_ascii=False)+"\n")

def dig(name, rtype, server, timeout):
    q = dns.message.make_query(name, getattr(dns.rdatatype, rtype))
    return dns.query.udp(q, server, timeout=timeout)

def query_records(name, server, rtypes, timeout):
    ips, cnames, ttl = [], [], 0
    for rt in rtypes:
        try:
            resp = dig(name, rt, server, timeout)
            for rrset in resp.answer:
                ttl = rrset.ttl or ttl
                if rrset.rdtype == dns.rdatatype.CNAME:
                    for r in rrset:
                        cnames.append(str(r.target).rstrip("."))
                elif rrset.rdtype in (dns.rdatatype.A, dns.rdatatype.AAAA):
                    for r in rrset:
                        ips.append(r.address)
        except Exception:
            pass
    return sorted(set(ips)), sorted(set(cnames)), ttl

def get_authoritative_ns(domain):
    r = dns.resolver.resolve(domain, "NS")
    return [str(x.target).rstrip(".") for x in r]

# ================= 核心探测逻辑 =================

def probe_domain(domain_cfg, cfg):
    name = domain_cfg["name"]
    rtypes = domain_cfg.get("record_types", ["A","AAAA","CNAME"])
    expected = domain_cfg.get("expected", {})
    mode = domain_cfg["mode"]

    result = {
        "domain": name,
        "status": "OK",
        "score": 0,
        "diff": 0,
        "ttl": 0,
        "details": {}
    }

    # ---------- 权威 ----------
    try:
        ns = get_authoritative_ns(name)
        auth_ips, auth_cnames, auth_ttl = query_records(
            name, ns[0], rtypes, cfg["timeout_sec"]
        )
        auth_ok = bool(auth_ips or auth_cnames)
    except Exception:
        auth_ok = False
        auth_ips, auth_cnames, auth_ttl = [], [], 0

    # ---------- 递归 ----------
    groups = {}
    for g, servers in cfg["dns_groups"].items():
        ips, cnames, ttl = [], [], 0
        for s in servers:
            i, c, t = query_records(name, s, rtypes, cfg["timeout_sec"])
            ips += i
            cnames += c
            ttl = ttl or t
        groups[g] = {
            "ips": sorted(set(ips)),
            "cnames": sorted(set(cnames)),
            "ttl": ttl,
            "ok": bool(ips or cnames)
        }

    # ---------- DNS_DOWN ----------
    if not any(v["ok"] for v in groups.values()):
        result["status"] = "DNS_DOWN"
        return result, groups, auth_ok, auth_ttl

    # ---------- 差分 ----------
    if groups["china_isp"]["ips"] != groups["public"]["ips"] or \
       groups["china_isp"]["cnames"] != groups["public"]["cnames"]:
        result["diff"] = 1
        result["score"] += 1

    # ---------- 权威偏离 ----------
    if auth_ok:
        for g in groups.values():
            if g["ok"] and (set(g["ips"]) != set(auth_ips) or set(g["cnames"]) != set(auth_cnames)):
                result["score"] += 1
                break

    # ---------- 预期校验 ----------
    if mode == "cname_track":
        ok = False
        for c in groups["public"]["cnames"]:
            for suf in expected.get("cname_suffix_any", []):
                if c.endswith(suf):
                    ok = True
        if not ok:
            result["score"] += 1

    if result["score"] >= cfg["defaults"]["polluted_score_threshold"]:
        result["status"] = "POLLUTED"

    result["ttl"] = groups["public"]["ttl"] or groups["china_isp"]["ttl"]
    return result, groups, auth_ok, auth_ttl

# ================= 主程序 =================

def main():
    ensure()
    cfg = load_yaml(CONFIG)
    state = load_state()

    # 启动 Prometheus HTTP
    start_http_server(9223)

    while True:
        with ThreadPoolExecutor(max_workers=cfg["max_workers"]) as ex:
            futs = [ex.submit(probe_domain, d, cfg) for d in cfg["domains"]]
            for f in as_completed(futs):
                r, groups, auth_ok, auth_ttl = f.result()
                name = r["domain"]

                # 连续计数
                st = state.get(name, {"consec": 0})
                if r["status"] == "POLLUTED":
                    st["consec"] += 1
                else:
                    st["consec"] = 0
                state[name] = st

                # ===== Prometheus 指标 =====
                g_status.labels(name).set(STATUS_MAP[r["status"]])
                g_score.labels(name).set(r["score"])
                g_diff.labels(name).set(r["diff"])
                g_consecutive.labels(name).set(st["consec"])
                g_authoritative_ok.labels(name).set(1 if auth_ok else 0)

                for g, v in groups.items():
                    g_recursive_ok.labels(name, g).set(1 if v["ok"] else 0)
                    g_ttl.labels(name, g).set(v["ttl"] or 0)

                # 日志保留
                log_json(r)

        save_state(state)
        time.sleep(cfg["interval_sec"])

if __name__ == "__main__":
    main()