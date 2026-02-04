# core/__init__.py
from .detector import detect
from .models import ProbeResult

__all__ = ["detect", "ProbeResult"]
