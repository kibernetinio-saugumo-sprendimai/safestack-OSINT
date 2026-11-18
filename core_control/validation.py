import re
import ipaddress


def _validate_ip(address: ipaddress._BaseAddress, allow_non_public: bool) -> str:
    if not allow_non_public and not address.is_global:
        raise ValueError(
            "Non-public IP targets require policy allow_non_public_targets=true"
        )
    return str(address)


def validate_and_normalize_target(target: str, allow_non_public: bool = False) -> str:
    """
    Validates and normalizes OSINT target to prevent SSRF,
    command injection, and path traversal vulnerabilities.
    """
    if not target or not isinstance(target, str):
        raise ValueError("Target must be a non-empty string")

    t = target.strip()

    # Reject unsafe input instead of silently discarding a malicious suffix.
    if any(c in t for c in " \t\r\n\0;|&`$<>\\'\""):
        raise ValueError(f"Invalid characters detected in target: {target!r}")

    # Accept a URL only when it contains no credentials, query or fragment.
    if t.startswith(("http://", "https://")):
        from urllib.parse import urlsplit
        parsed = urlsplit(t)
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError(f"Target URL contains unsupported components: {target!r}")
        if parsed.path not in ("", "/"):
            raise ValueError(f"Target URL must not contain a path: {target!r}")
        t = parsed.hostname or ""
        if not t:
            raise ValueError("Target URL must contain a host")
    elif "/" in t:
        raise ValueError(f"Target must not contain a path: {target!r}")

    # Strip port if present in hostname:port or ipv4:port
    if ":" in t and not t.startswith("[") and t.count(":") == 1:
        host, port_str = t.split(":", 1)
        if port_str.isdigit():
            t = host

    # Check if target is a valid IPv4 or IPv6 address
    clean_ip = t.strip("[]")
    try:
        return _validate_ip(ipaddress.ip_address(clean_ip), allow_non_public)
    except ValueError:
        pass

    # Check if target is a valid domain or hostname
    domain_pattern = r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$"
    if not re.fullmatch(domain_pattern, t):
        raise ValueError(f"Target is not a valid domain name or IP address: {target!r}")

    return t.lower()
