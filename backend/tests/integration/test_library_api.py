"""Integration tests for Sprint 4 playlists, library, history, and stats."""

import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.core.dependencies import (
    get_current_user,
    get_library_service,
    get_play_event_buffer,
    get_playlist_service,
)
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.domain.fp_models import TrackMetrics
from backend.app.main import create_app

API = "/api/v1"


class TestLibraryAndPlaylistsApi(unittest.TestCase):
    """Verify Sprint 4 endpoints enforce JWT auth and strict DTOs."""

    def setUp(self) -> None:
        """Build TestClient with mocked Sprint 4 services."""
        self.user = AuthenticatedUser(
            user_id=uuid4(), email="u@ex.com", raw_jwt="caller.jwt"
        )
        self.playlists = MagicMock()
        self.library = MagicMock()
        self.buffer = MagicMock()
        self.app = create_app(settings=Settings(
            supabase_url="https://demo.supabase.co", supabase_anon_key="k"
        ))
        over = self.app.dependency_overrides
        over[get_playlist_service] = lambda: self.playlists
        over[get_library_service] = lambda: self.library
        over[get_play_event_buffer] = lambda: self.buffer
        self.client = TestClient(self.app)

    def _login(self) -> None:
        """Authenticate caller for subsequent requests."""
        self.app.dependency_overrides[get_current_user] = lambda: self.user

    def test_sprint4_routes_require_verified_jwt(self) -> None:
        """Unauthenticated requests to playlists/library/stats return 401."""
        for path in ("/playlists", "/library/likes", "/library/follows",
                     "/history/recent", "/stats"):
            self.assertEqual(self.client.get(API + path).status_code, 401)
        self.assertEqual(
            self.client.post(
                f"{API}/playlists", json={"name": "Chill"}
            ).status_code,
            401,
        )

    def test_playlist_crud_and_undo_redo_endpoints(self) -> None:
        """Create, reorder, undo, and redo return typed playlist payloads."""
        self._login()
        pid, tid = uuid4(), uuid4()
        row = {
            "id": str(pid), "owner_id": str(self.user.user_id),
            "name": "Focus", "description": "Study", "is_public": False,
            "cover_url": None, "tracks": [],
        }
        self.playlists.create.return_value = row
        self.playlists.reorder.return_value = row
        self.playlists.undo.return_value = row
        self.playlists.redo.return_value = row

        created = self.client.post(
            f"{API}/playlists", json={"name": "Focus", "description": "Study"}
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["name"], "Focus")

        bad = self.client.post(
            f"{API}/playlists", json={"name": "X", "owner_id": str(uuid4())}
        )
        self.assertEqual(bad.status_code, 422)

        reord = self.client.put(
            f"{API}/playlists/{pid}/reorder",
            json={"from_index": 0, "to_index": 1},
        )
        self.assertEqual(reord.status_code, 200)
        self.assertEqual(
            self.client.post(f"{API}/playlists/{pid}/undo").status_code, 200
        )
        self.assertEqual(
            self.client.post(f"{API}/playlists/{pid}/redo").status_code, 200
        )
        self.playlists.add_track.return_value = row
        added = self.client.post(
            f"{API}/playlists/{pid}/tracks", json={"track_id": str(tid)}
        )
        self.assertEqual(added.status_code, 200)

    def test_likes_follows_play_event_and_stats_endpoints(self) -> None:
        """Library likes, follows, play buffering, and stats respond 200."""
        self._login()
        tid = uuid4()
        self.library.toggle_like.return_value = True
        like = self.client.post(
            f"{API}/library/likes", json={"track_id": str(tid)}
        )
        self.assertEqual(like.status_code, 200)
        self.assertTrue(like.json()["liked"])

        self.library.toggle_follow.return_value = True
        fol = self.client.post(
            f"{API}/library/follows",
            json={"artist_name": "Deadmau5", "provider": "audius"},
        )
        self.assertEqual(fol.status_code, 200)
        self.assertTrue(fol.json()["following"])

        play = self.client.post(
            f"{API}/history/play",
            json={"track_id": str(tid), "duration_played_ms": 95000},
        )
        self.assertEqual(play.status_code, 202)
        self.buffer.enqueue.assert_called_once()

        self.library.get_stats.return_value = TrackMetrics(
            total_plays=4, total_minutes=12.5,
            top_genres=(("Rock", 3),), top_artists=(("Band", 2),),
        )
        stats = self.client.get(f"{API}/stats")
        self.assertEqual(stats.status_code, 200)
        self.assertEqual(stats.json()["total_plays"], 4)


if __name__ == "__main__":
    unittest.main()
