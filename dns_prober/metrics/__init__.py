# metrics/__init__.py
from .dns_probe import query_records, get_authoritative

__all__ = ["query_records", "get_authoritative"]
