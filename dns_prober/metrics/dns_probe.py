import dns.resolver
import dns.message
import dns.query
import dns.rdatatype

def dig(name, rtype, server, timeout):
    q = dns.message.make_query(name, getattr(dns.rdatatype, rtype))
    return dns.query.udp(q, server, timeout=timeout)

def query_records(name, server, rtypes, timeout):
    ips, cnames, ttl = [], [], 0
    for rt in rtypes:
        try:
            resp = dig(name, rt, server, timeout)
            for rrset in resp.answer:
                ttl = ttl or rrset.ttl
                if rrset.rdtype == dns.rdatatype.CNAME:
                    for r in rrset:
                        cnames.append(str(r.target).rstrip("."))
                elif rrset.rdtype in (dns.rdatatype.A, dns.rdatatype.AAAA):
                    for r in rrset:
                        ips.append(r.address)
        except Exception:
            pass
    return list(set(ips)), list(set(cnames)), ttl

def get_authoritative(domain):
    ns = dns.resolver.resolve(domain, "NS")
    ns_host = str(ns[0].target).rstrip(".")
    return ns_host
