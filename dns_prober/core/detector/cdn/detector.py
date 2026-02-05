import socket
import ssl
import time
from typing import Optional

from dns_prober.infra import log_event
from .models import CDNProbeResult

class CDNProbe:
    """
    CDN / HTTP 探测器
    职责：
        DNS → TCP → TLS → HTTP → timing
    """

    def __init__(self, cfg: dict):
        self.cfg = cfg
        # self.port = cfg.get("port", 443)
        self.timeout = cfg["alerts_limit"]["timeout_sec"]
        # self.timeout = cfg.get("timeout_sec", 5)

    # ========= public =========
    def probe(self, domain_cfg: dict) -> CDNProbeResult:
        domain = domain_cfg["name"]
        port = domain_cfg.get("port", 443)
        path = domain_cfg.get("path", "/")

        try:
            return self._probe_once(domain, port, path)
        except Exception as e:
            return CDNProbeResult(
                domain=domain,
                ok=False,
                connect_ok=False,
                time_namelookup=0,
                time_connect=0,
                time_starttransfer=0,
                time_total=0,
                status_code=0,
                error=str(e),
            )

    # ========= internal =========
    def _probe_once(self, domain: str, port: int, path: str) -> CDNProbeResult:
        start = time.time()

        # ---------- DNS ----------
        dns_start = time.time()
        addr = socket.getaddrinfo(domain, port)[0][4][0]
        time_namelookup = time.time() - dns_start

        # ---------- TCP + TLS ----------
        connect_ok = True
        conn_start = time.time()

        sock = socket.create_connection((addr, port), timeout=self.timeout)

        context = ssl.create_default_context()
        sock = context.wrap_socket(sock, server_hostname=domain)

        time_connect = time.time() - conn_start

        # ---------- HTTP request ----------
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {domain}\r\n"
            f"Connection: close\r\n\r\n"
        )

        first_start = time.time()
        sock.send(req.encode())

        first_byte = sock.recv(1)
        time_starttransfer = time.time() - first_start

        if not first_byte:
            raise RuntimeError("no response")

        # ---------- read header ----------
        data = first_byte
        while b"\r\n\r\n" not in data:
            chunk = sock.recv(4096)
            if not chunk:
                break
            data += chunk

        header = data.split(b"\r\n\r\n", 1)[0]

        # 解析状态码
        status_code = None
        try:
            first_line = header.split(b"\r\n", 1)[0].decode()
            # HTTP/1.1 200 OK
            status_code = int(first_line.split()[1])
        except Exception:
            status_code = None

        time_total = time.time() - start
        sock.close()

        return CDNProbeResult(
            domain=domain,
            ok=True,
            connect_ok=connect_ok,
            time_namelookup=time_namelookup,
            time_connect=time_connect,
            time_starttransfer=time_starttransfer,
            time_total=time_total,
            status_code=status_code,
            error=None,
        )

