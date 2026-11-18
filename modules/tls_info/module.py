import socket
import ssl
import hashlib
import ipaddress
from typing import Dict, Any, List


class TLSInfoModule:
    """
    Real TLS information extractor using stdlib.
    Tries multiple standard and alternative TLS ports automatically.
    Supports both domain names and direct IP targets.
    """

    DEFAULT_PORTS: List[int] = [443, 8443, 9443]

    def __init__(self, timeout: float = 5.0, allow_non_public: bool = False):
        self.timeout = timeout
        self.allow_non_public = allow_non_public

    def run(self, target: str) -> Dict[str, Any]:
        last_error = None
        clean_target = target.strip().strip("[]")

        for port in self.DEFAULT_PORTS:
            try:
                return self._probe_tls(clean_target, port)
            except Exception as exc:
                last_error = exc
                continue

        return {
            "target": target,
            "error": "tls_failed",
            "reason": str(last_error),
        }

    def _probe_tls(self, host: str, port: int) -> Dict[str, Any]:
        context = ssl.create_default_context()
        context.minimum_version = ssl.TLSVersion.TLSv1_2

        addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        if not addresses:
            raise OSError("Target did not resolve to an address")
        for _, _, _, _, sockaddr in addresses:
            address = ipaddress.ip_address(sockaddr[0])
            if not self.allow_non_public and not address.is_global:
                raise ValueError(
                    "Resolved non-public address requires policy allow_non_public_targets=true"
                )

        last_error = None
        for family, socktype, proto, _, sockaddr in addresses:
            try:
                with socket.socket(family, socktype, proto) as raw_sock:
                    raw_sock.settimeout(self.timeout)
                    raw_sock.connect(sockaddr)
                    # Pass the original host for DNS-name or IP-SAN validation.
                    with context.wrap_socket(raw_sock, server_hostname=host) as ssock:
                        return self._tls_result(host, port, ssock)
            except Exception as exc:
                last_error = exc
                continue
        raise last_error or OSError("TLS connection failed")

    def _tls_result(self, host: str, port: int, ssock) -> Dict[str, Any]:
        cert_bin = ssock.getpeercert(binary_form=True)
        cert = ssock.getpeercert() or {}
        fingerprint = hashlib.sha256(cert_bin).hexdigest() if cert_bin else ""
        return {
            "target": host,
            "port": port,
            "tls": {
                "verified": True,
                "hostname_verified": True,
                "protocol": ssock.version(),
                "cipher": ssock.cipher()[0] if ssock.cipher() else "",
                "certificate": {
                    "subject": self._fmt_name(cert.get("subject")),
                    "issuer": self._fmt_name(cert.get("issuer")),
                    "not_before": cert.get("notBefore", ""),
                    "not_after": cert.get("notAfter", ""),
                    "fingerprint_sha256": fingerprint,
                },
            },
            "source": "local_tls"
        }

    def _fmt_name(self, name) -> str:
        if not name:
            return ""
        return ", ".join(
            f"{k}={v}" for item in name for k, v in item
        )
