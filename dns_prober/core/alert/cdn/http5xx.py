from ..base import BaseRule

class CDN5xxRule(BaseRule):
    category = "cdn"
    type = "CDN_5XX"

    def check(self, result, state):
        if 500 <= result.status_code < 600:
            domain = result.domain
            st = state.get(result.domain, {
                "connect_fail_consecutive": 0,
                "slow_consecutive": 0,
                "timeout_consecutive": 0,
                "http5xx_consecutive": False,
            })
            st['http5xx_consecutive'] = True
            return [{
                "type": self.type,
                "level": "CRITICAL",
                "msg": (
                    f"**⚠️ CDN 服务器错误**\n\n"
                    f"- 域名: `{result.domain}`\n"
                    f"- HTTP: {result.status_code}\n"
                )
            }]
        return []
