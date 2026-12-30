"""Unit tests for configuration, strict schemas, and /health headers."""

import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError as PydanticValidationError

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.schemas.common import HealthResponse, StrictSchema


class _SamplePayload(StrictSchema):
    """Test payload inheriting StrictSchema extra-forbid behavior."""

    name: str


class TestHealthAndConfig(unittest.TestCase):
    """Verify Settings parsing, StrictSchema, and /health middleware."""

    def setUp(self) -> None:
        """Create isolated Settings and FastAPI TestClient."""
        self.settings = Settings(
            app_name="Test Spotify API",
            supabase_url="https://demo.supabase.co/",
            supabase_anon_key="anon-key",
            cors_allowed_origins="http://localhost:5173, *, https://app.io",
            rate_limit_per_minute=60,
        )
        self.app = create_app(settings=self.settings)
        self.client = TestClient(self.app)

    def test_settings_filters_wildcard_origin_and_builds_urls(self) -> None:
        """Wildcard origins are dropped and issuer/JWKS URLs normalize."""
        self.assertEqual(
            self.settings.allowed_origins_list,
            ["http://localhost:5173", "https://app.io"],
        )
        self.assertEqual(
            self.settings.supabase_issuer,
            "https://demo.supabase.co/auth/v1",
        )
        self.assertEqual(
            self.settings.supabase_jwks_url,
            "https://demo.supabase.co/auth/v1/.well-known/jwks.json",
        )
        pasted = Settings(supabase_url="https://demo.supabase.co/rest/v1/")
        self.assertEqual(pasted.supabase_url, "https://demo.supabase.co")
        self.assertEqual(
            pasted.supabase_issuer, "https://demo.supabase.co/auth/v1"
        )
        aliased = Settings.model_validate(
            {"ALLOWED_ORIGINS": "https://spot.app, *"}
        )
        self.assertEqual(aliased.allowed_origins_list, ["https://spot.app"])

    def test_strict_schema_forbids_extra_fields(self) -> None:
        """StrictSchema rejects unknown keys and strips whitespace."""
        valid = _SamplePayload(name="  Lofi Beats  ")
        self.assertEqual(valid.name, "Lofi Beats")
        with self.assertRaises(PydanticValidationError):
            _SamplePayload(name="ok", extra_field="forbidden")  # type: ignore

    def test_health_endpoints_return_200_and_security_headers(self) -> None:
        """Both /health and /api/v1/health return 200 with security headers."""
        for path in ("/health", "/api/v1/health"):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            body = HealthResponse(**resp.json())
            self.assertEqual(body.status, "ok")
            self.assertEqual(body.service, "Test Spotify API")
            self.assertEqual(
                resp.headers.get("x-content-type-options"), "nosniff"
            )
            self.assertEqual(resp.headers.get("x-frame-options"), "DENY")
            self.assertEqual(
                resp.headers.get("referrer-policy"),
                "strict-origin-when-cross-origin",
            )
            self.assertIn(
                "camera=()",
                resp.headers.get("permissions-policy", ""),
            )
            self.assertIn(
                "frame-ancestors 'none'",
                resp.headers.get("content-security-policy", ""),
            )


if __name__ == "__main__":
    unittest.main()
