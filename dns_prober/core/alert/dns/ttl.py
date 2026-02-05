from ..base import BaseRule

class TTLLowRule(BaseRule):
    type = "TTL_LOW"

    def check(self, result, state):
        ttl = result.ttl
        if ttl is None:
            return []

        limit = self.cfg["alerts_limit"]["ttl_min"]

        if ttl < limit:
            return [{
                "type": self.type,
                "level": "WARNING",
                "msg": (
                    f"**⚠️ TTL 过低告警**\n\n"
                    f"- **域名**: `{result.domain}`\n"
                    f"- **TTL**: {ttl} (最小允许: {limit})\n"
                )
            }]
        return []


class TTLHighRule(BaseRule):
    type = "TTL_HIGH"

    def check(self, result, state):
        ttl = result.ttl
        if ttl is None:
            return []

        limit = self.cfg["alerts_limit"]["ttl_max"]

        if ttl > limit:
            return [{
                "type": self.type,
                "level": "WARNING",
                "msg": (
                    f"**⚠️ TTL 过高告警**\n\n"
                    f"- **域名**: `{result.domain}`\n"
                    f"- **TTL**: {ttl} (最大允许: {limit})\n"
                )
            }]
        return []
