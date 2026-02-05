# Domain Prober

## 概述

Domain Prober 是一个用于检测域名可用性和 DNS 健康的工具，主要功能：

1. 检测 DNS 污染（污染差异、权威偏离）  
2. TTL 异常告警（过低 / 过高）  
3. 支持 Prometheus 指标采集  
4. 支持 Telegram 告警  

监控结果可通过 **Prometheus** 采集，并通过 Telegram 发送告警。

## 使用方法
1. 构建镜像：
```bash
docker build .
```

2. 启动服务：
```bash
docker compose up -d
```

3. 查看日志：
```bash
docker compose logs -f dns_prober
```

4. 停止服务：
```bash
docker compose down
```

5. 通过 Prometheus 采集指标：
```bash
http://localhost:9223/metrics
```

. Prometheus 默认端口：9223
. 日志目录：./logs
. 状态文件：state.json

## 配置文件

配置文件为 config.yaml，用于定义探测参数和域名列表。

```yaml
interval_sec: 30           # 探测间隔（秒）
timeout_sec: 2.0           # DNS 查询超时（秒）
max_workers: 20            # 并发线程数

dns_groups:                # DNS 服务器分组
  china_isp:               # 国内 ISP DNS
    - 114.114.114.114
    - 223.5.5.5
    - 119.29.29.29
  public:                  # 公共 DNS
    - 1.1.1.1
    - 8.8.8.8

defaults:                  # 默认规则
  polluted_score_threshold: 2     # score 达到此值判定为污染
  consecutive_trigger: 3          # 连续几次污染才告警
  ttl_min: 5                      # TTL 下限
  ttl_max: 3600                   # TTL 上限

domains:                   # 要监控的域名
  - name: google.com
    mode: authoritative_compare  # 探测模式，可选 authoritative_compare / cname_track
    record_types: ["A"]         # 查询记录类型
    expected:
      a_allow_any: true          # 是否允许多 IP（多 CDN / Anycast）
```

字段说明

. interval_sec：探测周期（秒）
. timeout_sec：每次 DNS 查询的超时时间
. max_workers：线程池最大并发数
. dns_groups：DNS 服务器分组，可区分国内 ISP 和公共 DNS
. defaults.polluted_score_threshold：污染分数阈值
. defaults.consecutive_trigger：连续污染次数阈值
. defaults.ttl_min / ttl_max：TTL 异常阈值
    . domains：监控域名列表
    . name：域名
    . mode：探测模式
    . record_types：DNS 查询类型
    . expected：预期规则，可指定 CNAME 后缀或 IP 数量

## 告警规则

1. DNS_DOWN

    * 所有 DNS 服务器都无法解析该域名或超时
    * 触发 Telegram 告警

2. POLLUTED
    * 国内 ISP 与公共 DNS 解析结果不同
    * 与权威 DNS 偏离
    * score ≥ polluted_score_threshold

3. TTL 异常
    * TTL < ttl_min → TTL 过低告警
    * TTL > ttl_max → TTL 过高告警
    * 告警统一由 alert_rules 模块生成，notifier 模块负责发送。

告警统一由 alert_rules 模块生成，notifier 模块负责发送。

## 日志说明

* 目录：./logs
* 文件：prober.jsonl
* 格式：JSONL，每行 JSON
* 字段：
    * @ts：时间戳
    * @time：可读时间
    * module：日志来源模块
    * level：日志级别（INFO/WARN/ERROR）
    * msg：日志消息
    * 其他：domain、status、score、ttl 等

## 代码结构

```
config.yaml
state.json
dns-prober/
├── __init__.py
├── __main__.py
├── requirements.txt
│
├── core/
│   ├── detector.py
│   ├── models.py
│
├── metrics/
│   ├── dns_probe.py
│
├── notifier/
│   ├── telegram.py
│
├── exporter/
│   ├── prometheus.py
│
├── alert_rules/
│   ├── alert_rules.py
│
├── infra/
│   ├── logger.py
│   ├── state.py
│   ├── config.py

```

## 开发/测试模式
inject_test_alerts() 可随机修改探测结果触发告警。可用于开发环境打桩测试，确保告警逻辑正确