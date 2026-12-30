"""Integration tests for Jam Room FastAPI routes, validation, and RBAC."""

import unittest

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.core.dependencies import (
    get_current_user,
    get_rate_limiter,
)
from backend.app.core.service_providers import (
    get_jam_queue_service,
    get_jam_room_service,
)
from backend.app.core.rate_limiter import RateLimiter
from backend.app.main import create_app
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.services.jam_queue_service import JamQueueService
from backend.app.services.jam_room_service import JamRoomService
from backend.tests.unit.test_jam_queue_service import FakeJamQueueRepo
from backend.tests.unit.test_jam_room_service import FakeJamRoomRepo


class TestJamApi(unittest.TestCase):
    """Verify Jam Room HTTP contracts, RBAC 403, and code validation."""

    def setUp(self) -> None:
        settings = Settings(
            supabase_url="https://example.supabase.co",
            supabase_anon_key="anon-key",
            supabase_service_role_key="service-key",
            supabase_jwt_secret="s" * 32,
        )
        self.app = create_app(settings)
        self.user_id = "u-host"
        self.room_repo = FakeJamRoomRepo()
        self.queue_repo = FakeJamQueueRepo()
        room_svc = JamRoomService(self.room_repo)  # type: ignore[arg-type]
        queue_svc = JamQueueService(
            self.queue_repo,  # type: ignore[arg-type]
            self.room_repo,  # type: ignore[arg-type]
        )
        limiter = RateLimiter()
        self.app.dependency_overrides[get_current_user] = (
            lambda: AuthenticatedUser(
                user_id=self.user_id, email="u@test.com", raw_jwt="tok"
            )
        )
        self.app.dependency_overrides[get_jam_room_service] = lambda: room_svc
        self.app.dependency_overrides[get_jam_queue_service] = (
            lambda: queue_svc
        )
        self.app.dependency_overrides[get_rate_limiter] = lambda: limiter
        self.client = TestClient(self.app)

    def test_create_join_playback_queue_and_reaction_flow(self) -> None:
        """Full Jam Room lifecycle returns 201/200 and blocks listener play."""
        res = self.client.post(
            "/api/v1/jam/rooms", json={"name": "Late Night Jam"}
        )
        self.assertEqual(res.status_code, 201)
        code = res.json()["room_code"]

        self.user_id = "u-guest"
        join_res = self.client.post(f"/api/v1/jam/rooms/{code}/join")
        self.assertEqual(join_res.status_code, 200)

        denied = self.client.post(
            f"/api/v1/jam/rooms/{code}/playback",
            json={"is_playing": True, "position_sec": 3.0},
        )
        self.assertEqual(denied.status_code, 403)

        rx = self.client.post(
            f"/api/v1/jam/rooms/{code}/reactions", json={"emoji": "🔥"}
        )
        self.assertEqual(rx.status_code, 201)

    def test_invalid_room_code_rejected(self) -> None:
        """Room codes not matching ^[A-Z2-9]{8}$ return 422."""
        res = self.client.post("/api/v1/jam/rooms/bad!/join")
        self.assertEqual(res.status_code, 422)


if __name__ == "__main__":
    unittest.main()
