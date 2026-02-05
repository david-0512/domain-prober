from prometheus_client import Gauge, start_http_server
from ..core import DNSProbeResult, CDNProbeResult

STATUS_MAP = {"OK": 0, "DNS_DOWN": 1, "POLLUTED": 2}

# ================= DNS =================
g_dns_status = Gauge("dns_domain_status", "domain status", ["domain"])
g_dns_score = Gauge("dns_domain_score", "pollution score", ["domain"])
g_dns_diff = Gauge("dns_domain_diff", "diff", ["domain"])
g_dns_ttl = Gauge("dns_domain_ttl", "ttl", ["domain"])

# ================= CDN =================
g_cdn_connect_fail_consecutive = Gauge(
    "cdn_connect_fail_consecutive",
    "connect fail consecutive",
    ["domain"]
)

g_cdn_http5xx = Gauge(
    "cdn_http5xx",
    "cdn http5xx count",
    ["domain"]
)

g_cdn_slow = Gauge(
    "cdn_slow",
    "cdn slow count",
    ["domain"]
)

g_cdn_timeout = Gauge(
    "cdn_timeout",
    "cdn timeout count",
    ["domain"]
)


def start(port=9223):
    start_http_server(port)


def update(result, state=None):
    """
    自动根据 result 类型更新不同指标
    """

    # ================= DNS =================
    if isinstance(result, DNSProbeResult):
        g_dns_status.labels(result.domain).set(
            STATUS_MAP.get(result.status, 99)
        )
        g_dns_score.labels(result.domain).set(result.score)
        g_dns_diff.labels(result.domain).set(result.diff)
        g_dns_ttl.labels(result.domain).set(result.ttl)

    # ================= CDN =================
    elif isinstance(result, CDNProbeResult):
        st = state.get(result.domain, {})

        g_cdn_connect_fail_consecutive.labels(result.domain).set(
            st.get("connect_fail_consecutive", 0)
        )
        g_cdn_http5xx.labels(result.domain).set(
            st.get("http5xx_consecutive", 0)
        )
        g_cdn_slow.labels(result.domain).set(
            st.get("slow_consecutive", 0)
        )
        g_cdn_timeout.labels(result.domain).set(
            st.get("timeout_consecutive", 0)
        )