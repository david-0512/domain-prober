from dataclasses import dataclass
from typing import List, Dict

@dataclass
class DNSGroupResult:
    ips: List[str]
    cnames: List[str]
    ttl: int
    ok: bool

@dataclass
class DNSProbeResult:
    domain: str
    status: str
    score: int
    diff: int
    ttl: int
