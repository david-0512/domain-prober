from ..base import BaseRule

class CDNTimeoutRule(BaseRule):
    category = "cdn"
    type = "CDN_TIMEOUT"
    level = "CRITICAL"

    def check(self, result, state):
        if not result.ok:
            domain = result.domain
            st = state.get(result.domain, {
                "connect_fail_consecutive": 0,
                "slow_consecutive": 0,
                "timeout_consecutive": 0,
                "http5xx_consecutive": False,
            })
            st['timeout_consecutive'] = True

            return [{
                "type": self.type,
                "level": self.level,
                "msg": (
                    f"**⚠️ CDN 请求失败**\n\n"
                    f"- 域名: `{result.domain}`\n"
                )
            }]
        return []
