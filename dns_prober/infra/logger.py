import json
import os
import time
from datetime import datetime
import inspect

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "prober.jsonl")

# 全局日志级别配置
# DEBUG < INFO < WARNING < ERROR < CRITICAL
LEVELS = {"DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40, "CRITICAL": 50}
GLOBAL_LEVEL = LEVELS.get(os.environ.get("LOG_LEVEL", "ERROR").upper(), 10)


def ensure():
    os.makedirs(LOG_DIR, exist_ok=True)


def log_event(obj, level="INFO"):
    """
    日志输出
    - obj: dict 或 str
    - level: 日志级别，默认 INFO
    - 自动获取调用模块名
    - 控制台只输出 >= GLOBAL_LEVEL 的日志
    """
    ensure()
    log_obj = {}

    # 判断类型
    if isinstance(obj, dict):
        log_obj = obj.copy()
    elif isinstance(obj, str):
        log_obj["msg"] = obj
    else:
        log_obj["msg"] = str(obj)

    # 时间戳和格式化时间
    ts = int(time.time())
    log_obj["@ts"] = ts
    log_obj["@time"] = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")

    # 日志级别
    log_obj["level"] = level.upper()

    # 自动获取调用模块名
    frame = inspect.stack()[1]
    module_name = os.path.splitext(os.path.basename(frame.filename))[0]
    log_obj["module"] = module_name

    # 写入文件（JSONL）总是写入
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(log_obj, ensure_ascii=False) + "\n")

    # 控制台只打印 >= 全局日志级别
    if LEVELS.get(level.upper(), 20) >= GLOBAL_LEVEL:
        prefix = f"[{log_obj['@time']}][{log_obj['module']}][{log_obj['level']}]"
        msg = log_obj.get("msg", "")
        print(f"{prefix} {msg}")


# ================== 测试 ==================
if __name__ == "__main__":
    log_event("这是DEBUG日志", level="DEBUG")
    log_event("这是INFO日志")
    log_event("这是WARNING日志", level="WARNING")
    log_event("这是ERROR日志", level="ERROR")
    log_event("这是CRITICAL日志", level="CRITICAL")
    print("日志已写入", LOG_FILE)
