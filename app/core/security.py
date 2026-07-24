import ipaddress
import socket
from urllib.parse import urlparse
from app.config import settings


class SSRFValidationError(ValueError):
    """Raised when a URL targets a restricted/private network address."""
    pass


BLOCKED_HOSTNAMES = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "metadata.google.internal"}


def is_ip_private(ip_str: str) -> bool:
    """Check if an IP address string is private, loopback, link-local, or reserved."""
    try:
        ip = ipaddress.ip_address(ip_str)
        return (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        )
    except ValueError:
        return False


def validate_url_security(url: str) -> str:
    """
    Validates that a URL:
    1. Has valid http/https scheme.
    2. Has a valid netloc (domain/host).
    3. Does not resolve to private/loopback/reserved IP addresses (SSRF prevention).
    Returns normalized URL string or raises SSRFValidationError.
    """
    if not url or not isinstance(url, str):
        raise SSRFValidationError("URL must be a non-empty string.")

    url = url.strip()

    # If scheme is explicitly present, validate it first
    if "://" in url:
        scheme = url.split("://")[0].lower()
        if scheme not in ("http", "https"):
            raise SSRFValidationError(f"Unsupported protocol scheme '{scheme}'. Only http and https are allowed.")

    # Prepend https:// if missing scheme
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise SSRFValidationError(f"Unsupported protocol scheme '{parsed.scheme}'. Only http and https are allowed.")

    hostname = parsed.hostname
    if not hostname:
        raise SSRFValidationError("Invalid URL: missing domain or hostname.")

    hostname_lower = hostname.lower()

    if not settings.ALLOW_PRIVATE_IPS:
        # Check blocked hostname list
        if hostname_lower in BLOCKED_HOSTNAMES or hostname_lower.endswith(".local") or hostname_lower.endswith(".internal"):
            raise SSRFValidationError(f"Access to private/local hostname '{hostname}' is forbidden for security (SSRF Protection).")

        # Resolve IP addresses to prevent DNS rebinding / private IP targeting
        try:
            addr_info = socket.getaddrinfo(hostname, None)
            for item in addr_info:
                ip_addr = item[4][0]
                if is_ip_private(ip_addr):
                    raise SSRFValidationError(f"Domain '{hostname}' resolves to restricted IP address '{ip_addr}' (SSRF Protection).")
        except socket.gaierror:
            # If domain resolution fails here, let HTTP client handle connection failure gracefully
            pass

    return url
