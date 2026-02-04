from .models import ProbeResult

STATUS_OK = "OK"
STATUS_DNS_DOWN = "DNS_DOWN"
STATUS_POLLUTED = "POLLUTED"

def detect(domain: str, groups: dict, auth: dict, cfg: dict) -> ProbeResult:
    score = 0
    diff = 0

    if not any(g["ok"] for g in groups.values()):
        return ProbeResult(domain, STATUS_DNS_DOWN, 0, 0, 0)

    if groups["china_isp"]["ips"] != groups["public"]["ips"] or \
       groups["china_isp"]["cnames"] != groups["public"]["cnames"]:
        diff = 1
        score += 1

    if auth["ok"]:
        for g in groups.values():
            if g["ok"] and (
                set(g["ips"]) != set(auth["ips"]) or
                set(g["cnames"]) != set(auth["cnames"])
            ):
                score += 1
                break

    status = STATUS_POLLUTED if score >= cfg["defaults"]["polluted_score_threshold"] else STATUS_OK
    ttl = groups["public"]["ttl"] or groups["china_isp"]["ttl"]

    return ProbeResult(domain, status, score, diff, ttl)
