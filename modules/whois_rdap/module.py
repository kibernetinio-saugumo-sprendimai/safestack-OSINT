import urllib.parse
import ipaddress
import socket
import http.client
import json
import ssl
from typing import Dict, Any, Optional


class WhoisRDAPModule:
    """
    Real RDAP lookup using rdap.org with IANA bootstrap fallback.
    Enforces HTTPS and proper URL escaping to prevent injection.
    """

    RDAP_PRIMARY = "https://rdap.org/domain/{}"
    IANA_BOOTSTRAP = "https://data.iana.org/rdap/dns.json"
    MAX_RESPONSE_BYTES = 4 * 1024 * 1024

    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout

    def run(self, target: str) -> Dict[str, Any]:
        clean_target = urllib.parse.quote(target.strip().lower(), safe="")

        # 1) Try rdap.org
        try:
            data = self._fetch(self.RDAP_PRIMARY.format(clean_target))
            return self._normalize(target, data, source="rdap.org")
        except Exception:
            pass

        # 2) Bootstrap fallback
        try:
            base = self._bootstrap_base(clean_target)
            if not base or not base.startswith("https://"):
                raise RuntimeError("No secure HTTPS RDAP base found via bootstrap")

            data = self._fetch(f"{base}/domain/{clean_target}")
            return self._normalize(target, data, source="bootstrap")
        except Exception as exc:
            return {
                "target": target,
                "error": "rdap_failed",
                "reason": str(exc),
            }

    def _fetch(self, url: str) -> Dict[str, Any]:
        return self._get_https_json(url, {"Accept": "application/rdap+json"})

    def _get_https_json(self, url: str, extra_headers=None) -> Dict[str, Any]:
        headers = {"User-Agent": "SafeStack-OSINT/1.5", **(extra_headers or {})}
        current = url
        for _ in range(6):
            parsed, sockaddr = self._validate_public_https_url(current)
            status, response_headers, body = self._request_pinned_https(
                parsed, sockaddr, headers
            )
            if status in (301, 302, 303, 307, 308):
                location = response_headers.get("location")
                if not location:
                    raise RuntimeError("RDAP redirect is missing Location")
                current = urllib.parse.urljoin(current, location)
                continue
            if status >= 400:
                raise RuntimeError(f"RDAP endpoint returned HTTP {status}")
            return json.loads(body.decode("utf-8"))
        raise RuntimeError("Too many RDAP redirects")

    def _validate_public_https_url(self, url: str):
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme.lower() != "https" or not parsed.hostname:
            raise ValueError("Insecure RDAP URL scheme rejected")
        if parsed.username or parsed.password:
            raise ValueError("RDAP URL credentials were rejected")
        port = parsed.port or 443
        addresses = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
        if not addresses:
            raise ValueError("RDAP endpoint did not resolve")
        for _, _, _, _, sockaddr in addresses:
            if not ipaddress.ip_address(sockaddr[0]).is_global:
                raise ValueError("RDAP endpoint resolved to a non-public address")
        return parsed, addresses[0][4]

    def _request_pinned_https(self, parsed, sockaddr, headers):
        """Connect to the validated IP while retaining hostname SNI verification."""
        port = parsed.port or 443
        connection = http.client.HTTPSConnection(
            parsed.hostname,
            port,
            timeout=self.timeout,
            context=ssl.create_default_context(),
        )

        def create_connection(_address, timeout=None, source_address=None):
            return socket.create_connection(
                (sockaddr[0], port),
                timeout=timeout,
                source_address=source_address,
            )

        connection._create_connection = create_connection
        path = urllib.parse.urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
        try:
            connection.request("GET", path, headers=headers)
            response = connection.getresponse()
            body = self._read_response_body(response)
            return response.status, {k.lower(): v for k, v in response.getheaders()}, body
        finally:
            connection.close()

    def _read_response_body(self, response) -> bytes:
        """Read a bounded response body before decoding or JSON parsing."""
        body = response.read(self.MAX_RESPONSE_BYTES + 1)
        if len(body) > self.MAX_RESPONSE_BYTES:
            raise RuntimeError(
                f"RDAP response exceeds maximum size of {self.MAX_RESPONSE_BYTES} bytes"
            )
        return body

    def _bootstrap_base(self, domain: str) -> Optional[str]:
        tld = domain.rsplit(".", 1)[-1].lower()
        data = self._get_https_json(self.IANA_BOOTSTRAP)

        for entry in data.get("services", []):
            tlds, bases = entry
            if tld in tlds and bases:
                chosen = bases[0].rstrip("/")
                if chosen.startswith("http://"):
                    chosen = "https://" + chosen[7:]
                return chosen
        return None

    def _normalize(self, target: str, data: Dict[str, Any], source: str) -> Dict[str, Any]:
        registrar = {}
        for ent in data.get("entities", []):
            roles = ent.get("roles", [])
            if "registrar" in roles:
                vcard = ent.get("vcardArray", [])
                registrar = self._vcard_to_dict(vcard)
                break

        return {
            "target": target,
            "handle": data.get("handle"),
            "status": data.get("status", []),
            "registrar": {
                "name": registrar.get("fn") or registrar.get("org"),
                "iana_id": registrar.get("ianaId"),
            },
            "registration": {
                "created": self._event_date(data, "registration"),
                "expires": self._event_date(data, "expiration"),
            },
            "source": source,
        }

    def _event_date(self, data: Dict[str, Any], event_action: str) -> Optional[str]:
        for ev in data.get("events", []):
            if ev.get("eventAction") == event_action:
                return ev.get("eventDate")
        return None

    def _vcard_to_dict(self, vcard) -> Dict[str, Any]:
        result = {}
        if not isinstance(vcard, list) or len(vcard) != 2:
            return result
        for item in vcard[1]:
            if isinstance(item, list) and len(item) == 4:
                key, _, _, value = item
                result[key] = value
        return result
