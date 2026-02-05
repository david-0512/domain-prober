from ..base import BaseRule

class DNSDownRule(BaseRule):
    type = "DNS_DOWN"
    level = "CRITICAL"

    def check(self, result, state):
        if result.status != "DNS_DOWN":
            return []

        return [{
            "type": self.type,
            "level": self.level,
            "msg": (
                f"**⚠️ DNS 服务异常**\n\n"
                f"- **域名**: `{result.domain}`\n"
                f"- **状态**: DNS_DOWN\n"
            )
        }]
