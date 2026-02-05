# alert_rules/__init__.py
from .detector import CDNProbe
from .models import CDNProbeResult

__all__ = ["CDNProbe", "CDNProbeResult"]