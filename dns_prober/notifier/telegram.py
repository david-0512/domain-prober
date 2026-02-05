import os
import requests

from ..infra import log_event

def send(cfg, msg, domain=None):
    """
    发送 Telegram 消息
    - cfg: 配置字典
    - msg: 消息内容 Markdown
    - domain: 可选，触发告警的域名
    """
    log_event({"msg": "TG send start", "context": msg, "domain": domain}, level="INFO")
    
    tg = cfg.get("telegram", {})
    if not tg.get("enabled"):
        log_event({"msg": "TG告警未启用", "domain": domain}, level="INFO")
        return

    token = tg.get("token")
    chat_id = tg.get("chat_id")
    if not token or not chat_id:
        log_event({"msg": "TG 配置缺失 token/chat_id", "domain": domain}, level="ERROR")
        return

    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": msg,
                "parse_mode": "Markdown"
            },
            timeout=5
        )
        log_event({"msg": "TG send success", "domain": domain}, level="INFO")
    except Exception as e:
        # 用 str(e) 代替 Exception 对象
        log_event({"msg": "TG send failed", "domain": domain, "error": str(e)}, level="ERROR")

