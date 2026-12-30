"""SSRF-safe HTTPS URL allowlist validator for external media and avatars."""

import ipaddress
from urllib.parse import urlsplit

from backend.app.core.exceptions import ValidationError


DEFAULT_ALLOWED_HOSTS: tuple[str, ...] = (
    "api.audius.co", ".audius.co", ".audius.org", ".audius-content.org",
    "api.jamendo.com", ".jamendo.com", ".supabase.co",
)
_LOCAL_SUFFIXES: tuple[str, ...] = (
    ".localhost", ".local", ".localdomain", ".internal", ".home.arpa",
)


def _parse_ip(
    host: str,
) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """Parse host as an IPv4/IPv6 literal, returning None for domain names."""
    try:
        return ipaddress.ip_address(host.strip().lower().rstrip("."))
    except ValueError:
        return None


def _is_private_ip(host: str) -> bool:
    """Return True if host is localhost or a non-public IP literal."""
    norm = host.strip().lower().rstrip(".")
    if norm == "localhost" or norm.endswith(_LOCAL_SUFFIXES):
        return True
    addr = _parse_ip(norm)
    if addr is None:
        return False
    return bool(
        addr.is_private or addr.is_loopback or addr.is_link_local
        or addr.is_reserved or addr.is_multicast or addr.is_unspecified
    )


class UrlValidator:
    """Validates HTTPS URLs against strict allowlists and SSRF IP blocks."""

    def __init__(
        self, allowed_hosts: tuple[str, ...] = DEFAULT_ALLOWED_HOSTS
    ) -> None:
        """Initialize validator with exact or '.domain' allowlist hosts."""
        self._allowed_hosts = tuple(h.lower() for h in allowed_hosts)

    def is_allowed_host(self, host: str) -> bool:
        """Return True when host matches an exact or subdomain allowlist."""
        for entry in self._allowed_hosts:
            if entry.startswith("."):
                if host.endswith(entry) and len(host) > len(entry):
                    return True
            elif host == entry:
                return True
        return False

    def validate_https_url(self, url: str) -> str:
        """Validate HTTPS scheme, standard port 443, and allowlisted host."""
        cleaned = url.strip()
        parsed = urlsplit(cleaned)
        if (not cleaned or parsed.scheme.lower() != "https"
                or any(c.isspace() or ord(c) < 32 for c in cleaned)):
            raise ValidationError("URL must use a clean https:// scheme.")
        if parsed.username or parsed.password:
            raise ValidationError("URL must not contain embedded credentials.")
        if parsed.port not in (None, 443) or not parsed.hostname:
            raise ValidationError("URL must use standard HTTPS port 443.")
        host = parsed.hostname.lower().rstrip(".")
        if _is_private_ip(host) or not self.is_allowed_host(host):
            raise ValidationError("URL host is not in the allowed media list.")
        return cleaned

    def validate_artwork_url(self, url: str | None) -> str | None:
        """Coerce unsafe or non-HTTPS content-node artwork URLs to None."""
        if not url or not url.strip():
            return None
        cleaned = url.strip()
        parsed = urlsplit(cleaned)
        if (parsed.scheme.lower() != "https" or not parsed.hostname
                or any(c.isspace() or ord(c) < 32 for c in cleaned)):
            return None
        if parsed.username or parsed.password:
            return None
        if parsed.port not in (None, 443):
            return None
        host = parsed.hostname.lower().rstrip(".")
        if "." not in host or _is_private_ip(host) or _parse_ip(host):
            return None
        return cleaned


SSRFUrlValidator = UrlValidator
