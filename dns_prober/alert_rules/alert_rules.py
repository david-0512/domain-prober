"""
告警规则模块：负责判断是否满足告警条件，生成告警消息（Markdown 格式）
"""

def check_rules(cfg, result, state):
    """
    根据探测结果和状态判断是否触发告警规则
    返回列表，每个元素是 dict:
    {
        "type": "DNS_DOWN" | "POLLUTED" | "TTL_LOW" | "TTL_HIGH",
        "level": "CRITICAL" | "WARNING",
        "msg": "Markdown格式的告警内容"
    }

    参数:
    - cfg: 配置字典
    - result: ProbeResult 对象
    - state: 域名状态字典，用于连续计数
    """
    alerts = []
    domain = result.domain
    st = state.get(domain, {"consec": 0})
    ttl = result.ttl

    # ---------- DNS_DOWN ----------
    if result.status == "DNS_DOWN":
        alerts.append({
            "type": "DNS_DOWN",
            "level": "CRITICAL",
            "msg": (
                f"**⚠️ DNS 服务异常**\n\n"
                f"- **域名**: `{domain}`\n"
                f"- **状态**: DNS_DOWN\n"
            )
        })

    # ---------- POLLUTED ----------
    if result.status == "POLLUTED" and st["consec"] >= cfg["defaults"]["consecutive_trigger"]:
        alerts.append({
            "type": "POLLUTED",
            "level": "WARNING",
            "msg": (
                f"**⚠️ DNS 污染告警**\n\n"
                f"- **域名**: `{domain}`\n"
                f"- **状态**: POLLUTED\n"
                f"- **Score**: {result.score}\n"
                f"- **连续次数**: {st['consec']}\n"
            )
        })

    # ---------- TTL 过低 ----------
    if ttl is not None and ttl < cfg["defaults"]["ttl_min"]:
        alerts.append({
            "type": "TTL_LOW",
            "level": "WARNING",
            "msg": (
                f"**⚠️ TTL 过低告警**\n\n"
                f"- **域名**: `{domain}`\n"
                f"- **TTL**: {ttl} (最小允许: {cfg['defaults']['ttl_min']})\n"
            )
        })

    # ---------- TTL 过高 ----------
    if ttl is not None and ttl > cfg["defaults"]["ttl_max"]:
        alerts.append({
            "type": "TTL_HIGH",
            "level": "WARNING",
            "msg": (
                f"**⚠️ TTL 过高告警**\n\n"
                f"- **域名**: `{domain}`\n"
                f"- **TTL**: {ttl} (最大允许: {cfg['defaults']['ttl_max']})\n"
            )
        })

    return alerts
