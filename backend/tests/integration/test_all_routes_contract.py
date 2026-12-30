"""Integration contract test verifying all 45 OpenAPI backend routes."""

import unittest

from fastapi.testclient import TestClient

from backend.app.main import create_app


_PUBLIC_ROUTES: set[tuple[str, str]] = {
    ("GET", "/api/v1/health"),
    ("POST", "/api/v1/auth/precheck"),
    ("POST", "/api/v1/auth/login-failure"),
}

_SAMPLE_PARAMS: dict[str, str] = {
    "{album_id}": "alb-1",
    "{artist_name}": "Daft",
    "{provider}": "audius",
    "{provider_track_id}": "trk-1",
    "{code}": "ABCDEF23",
    "{target_id}": "11111111-1111-1111-1111-111111111111",
    "{item_id}": "22222222-2222-2222-2222-222222222222",
    "{pid}": "33333333-3333-3333-3333-333333333333",
    "{track_id}": "44444444-4444-4444-4444-444444444444",
    "{entry_id}": "55555555-5555-5555-5555-555555555555",
}


def _fill_path(template: str) -> str:
    """Substitute valid sample path params into an OpenAPI path template."""
    result = template
    for key, val in _SAMPLE_PARAMS.items():
        result = result.replace(key, val)
    return result


class TestAllRoutesContract(unittest.TestCase):
    """Ensure every mounted /api/v1 route is registered and auth-guarded."""

    def setUp(self) -> None:
        self.app = create_app()
        self.client = TestClient(self.app)

    def test_all_45_openapi_routes_mounted_and_protected(self) -> None:
        """All 45 OpenAPI routes exist and never return unhandled 500s."""
        paths = self.app.openapi()["paths"]
        endpoints = [
            (method.upper(), path)
            for path, ops in paths.items()
            for method in ops
        ]
        self.assertEqual(len(endpoints), 45)
        for method, path in endpoints:
            if (method, path) in _PUBLIC_ROUTES:
                continue
            url = _fill_path(path)
            resp = self.client.request(method, url)
            self.assertEqual(
                resp.status_code,
                401,
                f"Expected 401 without JWT on {method} {path}, "
                f"got {resp.status_code}",
            )

    def test_public_health_and_auth_routes_succeed(self) -> None:
        """Public health and auth precheck routes respond 200 cleanly."""
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/health").status_code, 200)
        pre = self.client.post(
            "/api/v1/auth/precheck",
            json={"email": "contract-check@example.com"},
        )
        self.assertEqual(pre.status_code, 200)
        self.assertTrue(pre.json()["allowed"])
