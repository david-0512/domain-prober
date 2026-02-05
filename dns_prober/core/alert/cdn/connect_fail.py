from ..base import BaseRule


class CDNConnectFailRule(BaseRule):
    """
    CDN 连接失败规则

    触发条件：
    - connect_ok=False
    - 连续失败 >= threshold

    告警级别：
    - 全部失败 -> CRITICAL
    - 部分连续失败 -> WARNING
    """

    category = "cdn"
    type = "CDN_CONNECT_FAIL"

    def check(self, result, state):
        if getattr(result, "connect_ok", True):
            return []

        domain = result.domain
        st = state.get(result.domain, {
            "connect_fail_consecutive": 0,
            "slow_consecutive": 0,
            "timeout_consecutive": 0,
            "http5xx_consecutive": False,
        })

        threshold = self.cfg["alerts_limit"]["connect_fail_consecutive"]

        # 未达到连续次数，不报警（防抖）
        connect_fail_consecutive = st.get("connect_fail_consecutive", 0)
        if connect_fail_consecutive < threshold:
            return []

        level = "WARNING"

        # 如果已经连续很多次，升级为 critical
        if connect_fail_consecutive >= threshold * 3:
            level = "CRITICAL"

        return [{
            "type": self.type,
            "level": level,
            "msg": (
                f"**⚠️ CDN 连接失败告警**\n\n"
                f"- **域名**: `{domain}`\n"
                f"- **连续失败**: {st['connect_fail_consecutive']} 次\n"
                f"- **错误类型**: {getattr(result, 'error', 'connect_fail')}\n"
            )
        }]
