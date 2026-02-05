# core/dns_detector/__init__.py
from .detector import DNSProbe
from .models import DNSProbeResult

__all__ = ["DNSProbe", "DNSProbeResult"]
