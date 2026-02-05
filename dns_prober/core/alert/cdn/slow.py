from ..base import BaseRule

class CDNSlowRule(BaseRule):
    category = "cdn"
    type = "CDN_SLOW"

    def check(self, result, state):
        limit = self.cfg["alerts_limit"]["slow_threshold"]

        domain = result.domain
        st = state.get(result.domain, {
            "connect_fail_consecutive": 0,
            "slow_consecutive": 0,
            "timeout_consecutive": 0,
            "http5xx_consecutive": False,
        })
        st['slow_consecutive'] = result.time_total

        if result.time_total > limit:
            return [{
                "type": self.type,
                "level": "WARNING",
                "msg": (
                    f"**⚠️ CDN 响应慢**\n\n"
                    f"- 域名: `{result.domain}`\n"
                    f"- 耗时: {result.time_total:.2f}s (>{limit}s)\n"
                )
            }]
        return []
