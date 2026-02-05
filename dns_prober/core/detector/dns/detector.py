from typing import Dict, List
from dns_prober.metrics import query_records, get_authoritative
from .models import DNSProbeResult

STATUS_OK = "OK"
STATUS_DNS_DOWN = "DNS_DOWN"
STATUS_POLLUTED = "POLLUTED"

class DNSProbe:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.timeout = cfg["alerts_limit"]["timeout_sec"]
        self.groups_cfg = cfg["dns_groups"]
        self.threshold = cfg["alerts_limit"]["polluted_score_threshold"]

    # ========= public API =========
    def probe(self, domain_cfg: dict) -> DNSProbeResult:
        """
        对单个域名进行完整探测
        """
        name = domain_cfg["name"]
        rtypes = domain_cfg.get("record_types", ["A", "AAAA", "CNAME"])

        auth = self._probe_authoritative(name, rtypes)
        groups = self._probe_groups(name, rtypes)

        return self._detect(name, groups, auth)

    # ========= internal steps =========
    def _probe_authoritative(self, name: str, rtypes: List[str]) -> dict:
        """
        查询权威 DNS
        """
        try:
            ns = get_authoritative(name)
            ips, cnames, ttl = query_records(name, ns, rtypes, self.timeout)
            return {
                "ok": bool(ips or cnames),
                "ips": ips,
                "cnames": cnames,
                "ttl": ttl,
            }
        except Exception:
            return {"ok": False, "ips": [], "cnames": [], "ttl": 0}

    def _probe_groups(self, name: str, rtypes: List[str]) -> Dict[str, dict]:
        """
        查询所有 DNS 组（china_isp / public 等）
        """
        groups = {}

        for group_name, servers in self.groups_cfg.items():
            ips, cnames, ttl = [], [], 0

            for server in servers:
                i, c, t = query_records(name, server, rtypes, self.timeout)
                ips += i
                cnames += c
                ttl = ttl or t

            groups[group_name] = {
                "ips": list(set(ips)),
                "cnames": list(set(cnames)),
                "ttl": ttl,
                "ok": bool(ips or cnames),
            }

        return groups

    def _detect(self, domain: str, groups: dict, auth: dict) -> DNSProbeResult:
        """
        核心污染判定逻辑
        """
        score = 0
        diff = 0

        # 所有 DNS 都挂了
        if not any(g["ok"] for g in groups.values()):
            return DNSProbeResult(domain, STATUS_DNS_DOWN, 0, 0, 0)

        # ISP vs public 不一致
        if (
            groups["china_isp"]["ips"] != groups["public"]["ips"]
            or groups["china_isp"]["cnames"] != groups["public"]["cnames"]
        ):
            diff = 1
            score += 1

        # 与权威对比
        if auth["ok"]:
            for g in groups.values():
                if g["ok"] and (
                    set(g["ips"]) != set(auth["ips"])
                    or set(g["cnames"]) != set(auth["cnames"])
                ):
                    score += 1
                    break

        status = STATUS_POLLUTED if score >= self.threshold else STATUS_OK
        ttl = groups["public"]["ttl"] or groups["china_isp"]["ttl"]

        return DNSProbeResult(domain, status, score, diff, ttl)