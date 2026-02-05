from dataclasses import dataclass
from typing import Optional


@dataclass
class CDNProbeResult:
    domain: str

    ok: bool
    connect_ok: bool

    time_namelookup: float
    time_connect: float
    time_starttransfer: float
    time_total: float

    status_code: Optional[int] = None
    error: Optional[str] = None
