from ..detector import DNSProbeResult, CDNProbeResult

from .dns import DNSDownRule, DNSPollutedRule, TTLLowRule, TTLHighRule
from .cdn import CDNTimeoutRule, CDNSlowRule, CDN5xxRule, CDNConnectFailRule


class AlertEngine:
    def __init__(self, cfg):
        self.dns_rules = []
        self.cdn_rules = []

        # DNS
        self.dns_rules += [
            DNSDownRule(cfg["dns_detection"]),
            DNSPollutedRule(cfg["dns_detection"]),
            TTLLowRule(cfg["dns_detection"]),
            TTLHighRule(cfg["dns_detection"]),
        ]

        # CDN
        self.cdn_rules += [
            CDNTimeoutRule(cfg["cdn_detection"]),
            CDNSlowRule(cfg["cdn_detection"]),
            CDN5xxRule(cfg["cdn_detection"]),
            CDNConnectFailRule(cfg["cdn_detection"]),
        ]

    def check(self, result, state):
        alerts = []

        if isinstance(result, DNSProbeResult):
            for rule in self.dns_rules:
                alerts.extend(rule.check(result, state))

        elif isinstance(result, CDNProbeResult):
            for rule in self.cdn_rules:
                alerts.extend(rule.check(result, state))

        return alerts

