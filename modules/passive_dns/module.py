from typing import Dict, Any


class PassiveDNSModule:
    """
    Real passive DNS resolver with fallback.
    Tries system resolver first, then falls back to public secure resolvers.
    """

    PUBLIC_NAMESERVERS = ["1.1.1.1", "8.8.8.8", "9.9.9.9"]

    def __init__(self, timeout: float = 3.0):
        self.timeout = timeout

    def _get_resolver(self, use_system: bool = True):
        import dns.resolver

        if use_system:
            r = dns.resolver.Resolver()
        else:
            r = dns.resolver.Resolver(configure=False)
            r.nameservers = list(self.PUBLIC_NAMESERVERS)

        r.timeout = self.timeout
        r.lifetime = self.timeout
        return r

    def run(self, target: str) -> Dict[str, Any]:
        try:
            import dns.resolver
            import dns.exception
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "Missing dependency: dnspython. Install with `pip install dnspython`"
            ) from exc

        records = []
        last_error = None

        # 1. Bandome per sistemos vardų serverius, po to per viešuosius
        for use_system in [True, False]:
            try:
                resolver = self._get_resolver(use_system=use_system)

                # Query IPv4 A records
                try:
                    answers_a = resolver.resolve(target, "A")
                    for rdata in answers_a:
                        records.append({
                            "type": "A",
                            "value": rdata.to_text()
                        })
                except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
                    pass

                # Query IPv6 AAAA records
                try:
                    answers_aaaa = resolver.resolve(target, "AAAA")
                    for rdata in answers_aaaa:
                        records.append({
                            "type": "AAAA",
                            "value": rdata.to_text()
                        })
                except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
                    pass

                if records:
                    return {
                        "target": target,
                        "records": records,
                        "source": "local_dns" if use_system else "public_dns"
                    }

            except dns.resolver.NXDOMAIN:
                return {
                    "target": target,
                    "records": [],
                    "error": "NXDOMAIN",
                    "source": "local_dns"
                }

            except (dns.exception.Timeout, dns.resolver.LifetimeTimeout) as exc:
                last_error = "timeout"
                continue

            except dns.exception.DNSException as exc:
                last_error = str(exc)
                continue

        if records:
            return {
                "target": target,
                "records": records,
                "source": "local_dns"
            }

        return self._fallback(target, reason=last_error or "resolver unavailable")

    def _fallback(self, target: str, reason: str) -> Dict[str, Any]:
        return {
            "target": target,
            "records": [],
            "error": "DNS_UNAVAILABLE",
            "note": f"DNS lookup unavailable ({reason}); no records returned",
            "source": "stub"
        }
