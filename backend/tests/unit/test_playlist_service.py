"""Unit tests for PlaylistService CRUD, contiguous reorder, and undo/redo."""

import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from backend.app.core.exceptions import AuthorizationError, ValidationError
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.repositories.playlist_repository import PlaylistRepository
from backend.app.services.playlist_service import PlaylistService


class TestPlaylistService(unittest.TestCase):
    """Verify playlist ownership, contiguous reordering, and two-stack undo."""

    def setUp(self) -> None:
        """Wire PlaylistService to a mocked PlaylistRepository."""
        self.repo = MagicMock(spec=PlaylistRepository)
        self.service = PlaylistService(self.repo)
        self.owner = AuthenticatedUser(
            user_id=uuid4(), email="owner@ex.com", raw_jwt="owner.jwt"
        )
        self.other = AuthenticatedUser(
            user_id=uuid4(), email="other@ex.com", raw_jwt="other.jwt"
        )
        self.pid = uuid4()
        self.t1, self.t2, self.t3 = uuid4(), uuid4(), uuid4()

    def _playlist_row(self, track_ids: list[str], name: str = "Mix") -> dict:
        """Build a repository playlist dict with ordered tracks."""
        return {
            "id": str(self.pid),
            "owner_id": str(self.owner.user_id),
            "name": name,
            "description": "",
            "is_public": False,
            "cover_url": None,
            "tracks": [
                {"track_id": tid, "position": idx}
                for idx, tid in enumerate(track_ids)
            ],
        }

    def test_reorder_undo_and_redo_persist_contiguous_order(self) -> None:
        """Reorder moves track cleanly; undo restores and redo reapplies."""
        initial = [str(self.t1), str(self.t2), str(self.t3)]
        reordered = [str(self.t2), str(self.t3), str(self.t1)]
        self.repo.get_with_tracks.side_effect = [
            self._playlist_row(initial),
            self._playlist_row(reordered),
            self._playlist_row(reordered),
            self._playlist_row(initial),
            self._playlist_row(initial),
            self._playlist_row(reordered),
        ]

        res = self.service.reorder(self.owner, self.pid, 0, 2)
        self.repo.replace_track_order.assert_called_with(
            "owner.jwt", self.pid, [self.t2, self.t3, self.t1]
        )
        self.assertEqual([t["track_id"] for t in res["tracks"]], reordered)

        undone = self.service.undo(self.owner, self.pid)
        self.repo.replace_track_order.assert_called_with(
            "owner.jwt", self.pid, [self.t1, self.t2, self.t3]
        )
        self.assertEqual([t["track_id"] for t in undone["tracks"]], initial)

        redone = self.service.redo(self.owner, self.pid)
        self.repo.replace_track_order.assert_called_with(
            "owner.jwt", self.pid, [self.t2, self.t3, self.t1]
        )
        self.assertEqual([t["track_id"] for t in redone["tracks"]], reordered)

    def test_non_owner_mutation_raises_authorization_error(self) -> None:
        """A caller who does not own the playlist cannot mutate it."""
        self.repo.get_with_tracks.return_value = self._playlist_row(
            [str(self.t1)]
        )
        with self.assertRaises(AuthorizationError):
            self.service.add_track(self.other, self.pid, self.t2)
        self.repo.replace_track_order.assert_not_called()

    def test_invalid_reorder_bounds_raise_validation_error(self) -> None:
        """Out-of-range reorder indices fail before touching DB."""
        self.repo.get_with_tracks.return_value = self._playlist_row(
            [str(self.t1), str(self.t2)]
        )
        with self.assertRaises(ValidationError):
            self.service.reorder(self.owner, self.pid, 0, 5)
        self.repo.replace_track_order.assert_not_called()

    def test_playlist_dto_accepts_supabase_timestamps(self) -> None:
        """PlaylistDTO accepts RETURNING * rows with created_at/updated_at."""
        from backend.app.schemas.library import PlaylistDTO

        row = {
            **self._playlist_row([]),
            "created_at": "2026-12-20T00:00:00+00:00",
            "updated_at": "2026-12-20T00:00:00+00:00",
        }
        dto = PlaylistDTO(**row)
        self.assertEqual(dto.id, self.pid)


if __name__ == "__main__":
    unittest.main()
