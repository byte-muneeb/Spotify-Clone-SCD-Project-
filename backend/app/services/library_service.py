"""User library service for likes, followed artists, history, and stats."""

from typing import Any
from uuid import UUID

from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.domain.fp_models import TrackMetrics
from backend.app.domain.stats_calculator import compute_listening_stats
from backend.app.repositories.history_repository import HistoryRepository
from backend.app.repositories.library_repository import LibraryRepository


class LibraryService:
    """Orchestrates RLS-scoped likes, follows, play history, and FP stats."""

    def __init__(
        self, lib_repo: LibraryRepository, history_repo: HistoryRepository
    ) -> None:
        """Compose LibraryRepository and HistoryRepository."""
        self._lib = lib_repo
        self._history = history_repo

    def list_likes(self, user: AuthenticatedUser) -> list[dict[str, Any]]:
        """Return liked tracks for the authenticated caller."""
        return self._lib.list_liked(user.raw_jwt)

    def toggle_like(self, user: AuthenticatedUser, track_id: UUID) -> bool:
        """Toggle liked state for track_id and return True if now liked."""
        if self._lib.is_liked(user.raw_jwt, user.user_id, track_id):
            self._lib.unlike_track(user.raw_jwt, user.user_id, track_id)
            return False
        self._lib.like_track(user.raw_jwt, user.user_id, track_id)
        return True

    def list_follows(self, user: AuthenticatedUser) -> list[dict[str, Any]]:
        """Return followed artists for the authenticated caller."""
        return self._lib.list_followed(user.raw_jwt)

    def toggle_follow(
        self, user: AuthenticatedUser, artist_name: str,
        provider: str = "audius", artist_id: str = "",
    ) -> bool:
        """Toggle artist follow state and return True if now following."""
        if self._lib.is_followed(user.raw_jwt, user.user_id, artist_name):
            self._lib.unfollow_artist(user.raw_jwt, user.user_id, artist_name)
            return False
        self._lib.follow_artist(
            user.raw_jwt, user.user_id, artist_name, provider, artist_id
        )
        return True

    def list_recent_plays(
        self, user: AuthenticatedUser, limit: int = 20
    ) -> list[dict[str, Any]]:
        """Return recent play history rows for the authenticated caller."""
        return self._history.list_recent(user.raw_jwt, limit)

    def get_stats(self, user: AuthenticatedUser) -> TrackMetrics:
        """Compute pure FP listening stats for the authenticated caller."""
        rows = self._history.fetch_user_stats_rows(user.raw_jwt, user.user_id)
        return compute_listening_stats(rows)
