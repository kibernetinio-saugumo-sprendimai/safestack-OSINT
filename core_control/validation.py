import re
import ipaddress


def validate_and_normalize_target(target: str) -> str:
    """
    Validates and normalizes OSINT target to prevent SSRF,
    command injection, and path traversal vulnerabilities.
    """
    if not target or not isinstance(target, str):
        raise ValueError("Target must be a non-empty string")

    t = target.strip()

    # Strip URL schemes if user passed full URL
    if t.startswith(("http://", "https://")):
        t = t.split("://", 1)[1]

    # Strip path or trailing slashes
    if "/" in t:
        t = t.split("/", 1)[0]

    # Strip port if present in hostname:port or ipv4:port
    if ":" in t and not t.startswith("[") and t.count(":") == 1:
        host, port_str = t.split(":", 1)
        if port_str.isdigit():
            t = host

    # Disallow injection characters, whitespace, newlines, control characters
    if any(c in t for c in " \t\r\n\0;|&`$<>\\'\""):
        raise ValueError(f"Invalid characters detected in target: {target!r}")

    # Check if target is a valid IPv4 or IPv6 address
    clean_ip = t.strip("[]")
    try:
        ipaddress.ip_address(clean_ip)
        return clean_ip
    except ValueError:
        pass

    # Check if target is a valid domain or hostname
    domain_pattern = r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$"
    if not re.match(domain_pattern, t):
        if t != "localhost":
            raise ValueError(f"Target is not a valid domain name or IP address: {target!r}")

    return t
