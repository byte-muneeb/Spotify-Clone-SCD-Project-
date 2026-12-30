"""RLS-scoped Supabase repository for public.play_history records."""

from typing import Any
from uuid import UUID

import httpx
from postgrest.exceptions import APIError

from backend.app.core.provider_exceptions import DatabaseError
from backend.app.repositories.supabase_client import SupabaseClientFactory

_PLAY_SELECT = "id,track_id,duration_played_ms,played_at,tracks(*)"


class HistoryRepository:
    """Persists and queries caller play_history rows via RLS JWT."""

    def __init__(self, factory: SupabaseClientFactory) -> None:
        """Store SupabaseClientFactory (never uses service_role)."""
        self._factory = factory

    def insert_batch(
        self, raw_jwt: str, rows: list[dict[str, Any]]
    ) -> int:
        """Insert a batch of play_history rows for one caller JWT."""
        if not rows:
            return 0
        try:
            self._factory.for_user(raw_jwt).table("play_history").insert(
                rows
            ).execute()
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Failed to persist play history.") from exc
        return len(rows)

    def list_recent(
        self, raw_jwt: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        """Return newest play_history rows joined with track metadata."""
        cap = max(1, min(limit, 50))
        try:
            res = (
                self._factory.for_user(raw_jwt).table("play_history")
                .select(_PLAY_SELECT)
                .order("played_at", desc=True).limit(cap).execute()
            )
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Failed to load recent history.") from exc
        return [r for r in (res.data or []) if isinstance(r, dict)]

    def fetch_user_stats_rows(
        self, raw_jwt: str, user_id: UUID
    ) -> list[dict[str, Any]]:
        """Fetch play_history rows with genre and artist for stats reduce."""
        try:
            res = (
                self._factory.for_user(raw_jwt).table("play_history")
                .select("duration_played_ms,tracks(genre,artist_name)")
                .eq("user_id", str(user_id)).execute()
            )
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Failed to load listening stats.") from exc
        return [r for r in (res.data or []) if isinstance(r, dict)]
