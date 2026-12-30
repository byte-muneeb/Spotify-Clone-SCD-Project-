"""Integration tests for profile, auth lockout, and JWT forwarding."""

import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.core.dependencies import (
    get_current_user,
    get_lockout_tracker,
    get_rate_limiter,
)
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.core.lockout import LoginLockoutTracker
from backend.app.core.rate_limiter import RateLimiter
from backend.app.main import create_app
from backend.app.repositories.profile_repository import ProfileRepository
from backend.app.repositories.supabase_client import SupabaseClientFactory
from backend.app.routers.health_auth_profile import get_profile_repository


class TestProfileAndAuthApi(unittest.TestCase):
    """Verify /api/v1/profile and /api/v1/auth/* security boundaries."""

    def setUp(self) -> None:
        """Build TestClient with isolated mocks for DB and auth."""
        self.user_id = uuid4()
        self.raw_jwt = "caller.jwt.token"
        self.auth_user = AuthenticatedUser(
            user_id=self.user_id,
            email="muneeb@example.com",
            raw_jwt=self.raw_jwt,
        )
        self.settings = Settings(
            supabase_url="https://demo.supabase.co",
            supabase_anon_key="anon-key",
            supabase_service_role_key="service-role-secret",
        )
        self.mock_factory = MagicMock(spec=SupabaseClientFactory)
        self.mock_client = MagicMock()
        self.mock_factory.for_user.return_value = self.mock_client
        self.repo = ProfileRepository(factory=self.mock_factory)
        self.limiter = RateLimiter()
        self.lockout = LoginLockoutTracker()

        self.app = create_app(settings=self.settings)
        self.app.dependency_overrides[get_profile_repository] = (
            lambda: self.repo
        )
        self.app.dependency_overrides[get_rate_limiter] = (
            lambda: self.limiter
        )
        self.app.dependency_overrides[get_lockout_tracker] = (
            lambda: self.lockout
        )
        self.client = TestClient(self.app)

    def _mock_profile_row(self) -> dict[str, object]:
        """Return sample profiles table row."""
        return {
            "id": str(self.user_id),
            "email": "muneeb@example.com",
            "display_name": "Muneeb",
            "avatar_url": "https://demo.supabase.co/storage/v1/a.png",
            "created_at": "2026-12-16T00:00:00+00:00",
            "updated_at": "2026-12-16T00:00:00+00:00",
        }

    def test_profile_requires_bearer_token(self) -> None:
        """Unauthenticated GET /api/v1/profile returns 401 + sec headers."""
        resp = self.client.get("/api/v1/profile")
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json()["error_code"], "AUTHENTICATION_ERROR")
        self.assertEqual(
            resp.headers.get("x-content-type-options"), "nosniff"
        )
        self.assertEqual(resp.headers.get("x-frame-options"), "DENY")

    def test_get_profile_forwards_caller_jwt_never_service_role(self) -> None:
        """GET /api/v1/profile calls factory.for_user(raw_jwt) only."""
        self.app.dependency_overrides[get_current_user] = (
            lambda: self.auth_user
        )
        exec_res = MagicMock(data=[self._mock_profile_row()])
        (
            self.mock_client.table.return_value.select.return_value
            .eq.return_value.limit.return_value.execute.return_value
        ) = exec_res

        resp = self.client.get("/api/v1/profile")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["display_name"], "Muneeb")
        self.assertEqual(resp.headers.get("cache-control"), "no-store")
        self.mock_factory.for_user.assert_called_once_with(self.raw_jwt)
        self.mock_factory.for_catalog_admin.assert_not_called()

    def test_patch_profile_rejects_extra_user_id_and_bad_avatar_url(
        self,
    ) -> None:
        """Client-supplied user_id or non-allowlisted avatar_url fails 422."""
        self.app.dependency_overrides[get_current_user] = (
            lambda: self.auth_user
        )
        bad_extra = self.client.patch(
            "/api/v1/profile",
            json={"display_name": "New Name", "user_id": str(uuid4())},
        )
        self.assertEqual(bad_extra.status_code, 422)

        bad_url = self.client.patch(
            "/api/v1/profile",
            json={"avatar_url": "http://169.254.169.254/latest/meta-data"},
        )
        self.assertEqual(bad_url.status_code, 422)

    def test_patch_profile_updates_with_allowlisted_avatar(self) -> None:
        """Valid PATCH /api/v1/profile updates via user-scoped RLS client."""
        self.app.dependency_overrides[get_current_user] = (
            lambda: self.auth_user
        )
        updated = self._mock_profile_row()
        updated["display_name"] = "DJ Muneeb"
        exec_res = MagicMock(data=[updated])
        (
            self.mock_client.table.return_value.update.return_value
            .eq.return_value.execute.return_value
        ) = exec_res

        resp = self.client.patch(
            "/api/v1/profile",
            json={
                "display_name": "DJ Muneeb",
                "avatar_url": "https://api.audius.co/img/pic.png",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["display_name"], "DJ Muneeb")
        self.mock_factory.for_user.assert_called_once_with(self.raw_jwt)

    def test_auth_lockout_endpoints_block_after_five_failures(self) -> None:
        """Five failed logins lock subsequent /auth/precheck with 429."""
        payload = {"email": "locked@example.com"}
        for _ in range(4):
            r_fail = self.client.post(
                "/api/v1/auth/login-failure", json=payload
            )
            self.assertEqual(r_fail.status_code, 200)
        fifth = self.client.post("/api/v1/auth/login-failure", json=payload)
        self.assertEqual(fifth.status_code, 429)
        self.assertEqual(
            fifth.headers.get("x-content-type-options"), "nosniff"
        )
        self.assertEqual(fifth.headers.get("x-frame-options"), "DENY")
        precheck = self.client.post("/api/v1/auth/precheck", json=payload)
        self.assertEqual(precheck.status_code, 429)


if __name__ == "__main__":
    unittest.main()
