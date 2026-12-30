"""Unit tests for SSRF-safe HTTPS URL allowlist validation."""

import unittest

from backend.app.core.exceptions import ValidationError
from backend.app.core.url_validator import UrlValidator, _is_private_ip


class TestUrlValidator(unittest.TestCase):
    """Verify SSRF defenses on external stream and artwork URLs."""

    def setUp(self) -> None:
        """Instantiate default UrlValidator."""
        self.validator = UrlValidator()

    def test_accepts_allowlisted_https_urls(self) -> None:
        """Allowlisted Audius, Jamendo, and Supabase HTTPS URLs pass."""
        valid_urls = [
            "https://api.audius.co/v1/tracks/abc/stream?app_name=demo",
            "https://creatornode.audius.co/content/art.jpg",
            "https://media.audius.org/img/cover.png",
            "https://node1.audius-content.org/track.mp3",
            "https://api.jamendo.com/v3.0/tracks/?client_id=test",
            "https://mp3d.jamendo.com/download/track/123/mp32",
            "https://hruhlfujutrzrbjenhbu.supabase.co/storage/v1/a.png",
        ]
        for url in valid_urls:
            self.assertEqual(self.validator.validate_https_url(url), url)

    def test_rejects_non_https_and_malformed_urls(self) -> None:
        """HTTP, file, javascript, empty, userinfo, and custom ports fail."""
        bad_urls = [
            "",
            "   ",
            "http://api.audius.co/v1/tracks/1/stream",
            "file:///etc/passwd",
            "javascript:alert(1)",
            "https://user:pass@api.audius.co/v1/tracks",
            "https://api.audius.co:8443/v1/tracks",
            "https://evil.example.com/track.mp3",
            "https://not-audius.co/track.mp3",
            "https://api.audius.co/v1/tracks/1\r\nx",
        ]
        for url in bad_urls:
            with self.assertRaises(ValidationError):
                self.validator.validate_https_url(url)

    def test_rejects_private_loopback_and_metadata_ips(self) -> None:
        """Private, loopback, link-local, and localhost hosts are blocked."""
        blocked_hosts = [
            "localhost",
            "evil.localhost",
            "127.0.0.1",
            "10.0.0.1",
            "172.16.0.5",
            "192.168.1.10",
            "169.254.169.254",
            "::1",
        ]
        for host in blocked_hosts:
            self.assertTrue(_is_private_ip(host))
            formatted = f"[{host}]" if ":" in host else host
            with self.assertRaises(ValidationError):
                self.validator.validate_https_url(f"https://{formatted}/x")


if __name__ == "__main__":
    unittest.main()
