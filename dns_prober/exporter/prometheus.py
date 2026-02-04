from prometheus_client import Gauge, start_http_server

STATUS_MAP = {"OK": 0, "DNS_DOWN": 1, "POLLUTED": 2}

g_status = Gauge("dns_domain_status", "domain status", ["domain"])
g_score = Gauge("dns_domain_score", "pollution score", ["domain"])
g_diff = Gauge("dns_domain_diff", "diff", ["domain"])
g_ttl = Gauge("dns_domain_ttl", "ttl", ["domain"])

def start(port=9223):
    start_http_server(port)

def update(result):
    g_status.labels(result.domain).set(STATUS_MAP[result.status])
    g_score.labels(result.domain).set(result.score)
    g_diff.labels(result.domain).set(result.diff)
    g_ttl.labels(result.domain).set(result.ttl)
