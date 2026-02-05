from ..base import BaseRule

class DNSPollutedRule(BaseRule):
    type = "POLLUTED"
    level = "WARNING"

    def check(self, result, state):
        domain = result.domain
        st = state.get(domain, {"consec": 0})
        threshold = self.cfg["alerts_limit"]["consecutive_trigger"]

        if result.status == "POLLUTED" and st["consec"] >= threshold:
            return [{
                "type": self.type,
                "level": self.level,
                "msg": (
                    f"**⚠️ DNS 污染告警**\n\n"
                    f"- **域名**: `{domain}`\n"
                    f"- **Score**: {result.score}\n"
                    f"- **连续次数**: {st['consec']}\n"
                )
            }]
        return []
