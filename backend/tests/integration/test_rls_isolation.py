"""Integration tests verifying RLS JWT forwarding across Sprint 4 repos."""

import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from backend.app.repositories.history_repository import HistoryRepository
from backend.app.repositories.library_repository import LibraryRepository
from backend.app.repositories.playlist_repository import PlaylistRepository
from backend.app.repositories.supabase_client import SupabaseClientFactory


class TestRlsIsolation(unittest.TestCase):
    """Ensure every Sprint 4 repo forwards caller JWT and never uses admin."""

    def setUp(self) -> None:
        """Create a mocked SupabaseClientFactory for User A and User B."""
        self.factory = MagicMock(spec=SupabaseClientFactory)
        self.client_a, self.client_b = MagicMock(), MagicMock()
        self.factory.for_user.side_effect = (
            lambda jwt: self.client_a if jwt == "jwt-a" else self.client_b
        )
        self.playlists = PlaylistRepository(self.factory)
        self.library = LibraryRepository(self.factory)
        self.history = HistoryRepository(self.factory)
        self.uid_a, self.uid_b, self.tid = uuid4(), uuid4(), uuid4()

    def tearDown(self) -> None:
        """Admin and anon clients must never be touched by user repos."""
        self.factory.for_catalog_admin.assert_not_called()
        self.factory.for_anon.assert_not_called()

    def test_playlist_repo_isolates_callers_via_for_user(self) -> None:
        """list_mine routes User A and User B to their own JWT clients."""
        tbl_a = self.client_a.table.return_value
        tbl_a.select.return_value.order.return_value.execute.return_value = (
            MagicMock(data=[{"id": "p-a", "name": "A's Mix"}])
        )
        tbl_b = self.client_b.table.return_value
        tbl_b.select.return_value.order.return_value.execute.return_value = (
            MagicMock(data=[{"id": "p-b", "name": "B's Mix"}])
        )
        self.assertEqual(
            self.playlists.list_mine("jwt-a")[0]["name"], "A's Mix"
        )
        self.assertEqual(
            self.playlists.list_mine("jwt-b")[0]["name"], "B's Mix"
        )

    def test_library_and_history_repos_bind_caller_jwt(self) -> None:
        """Likes, follows, and play history always use caller JWT."""
        self.client_a.table.return_value.insert.return_value.execute\
            .return_value = MagicMock(data=[{"track_id": str(self.tid)}])
        self.library.like_track("jwt-a", self.uid_a, self.tid)
        self.library.follow_artist("jwt-a", self.uid_a, "Artist X", "audius")
        self.history.insert_batch(
            "jwt-a",
            [{"user_id": str(self.uid_a), "track_id": str(self.tid),
              "duration_played_ms": 60000}],
        )
        self.factory.for_user.assert_any_call("jwt-a")
        self.client_b.table.assert_not_called()


if __name__ == "__main__":
    unittest.main()
