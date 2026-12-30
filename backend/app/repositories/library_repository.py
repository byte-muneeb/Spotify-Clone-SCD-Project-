"""RLS-scoped Supabase repository for liked_tracks and followed_artists."""

from collections.abc import Callable
from typing import Any
from uuid import UUID

import httpx
from postgrest.exceptions import APIError

from backend.app.core.provider_exceptions import DatabaseError
from backend.app.repositories.supabase_client import SupabaseClientFactory

_ERRS = (APIError, httpx.HTTPError, ValueError)


class LibraryRepository:
    """Manages user likes and artist follows using only caller JWT (RLS)."""

    def __init__(self, factory: SupabaseClientFactory) -> None:
        """Store SupabaseClientFactory (never uses service_role)."""
        self._factory = factory

    def _exec(
        self, jwt: str, fn: Callable[[Any], Any], err: str
    ) -> list[dict[str, Any]]:
        """Execute a user-JWT PostgREST query and return list of dicts."""
        try:
            res = fn(self._factory.for_user(jwt))
        except _ERRS as exc:
            raise DatabaseError(err) from exc
        return [r for r in (res.data or []) if isinstance(r, dict)]

    def list_liked(self, raw_jwt: str) -> list[dict[str, Any]]:
        """Return liked tracks for the caller newest first."""
        return self._exec(raw_jwt, lambda c: c.table("liked_tracks").select(
            "track_id,created_at,tracks(*)").order("created_at", desc=True)
            .execute(), "Failed to load liked tracks.")

    def is_liked(self, raw_jwt: str, user_id: UUID, track_id: UUID) -> bool:
        """Return True if the caller has already liked track_id."""
        return bool(self._exec(
            raw_jwt, lambda c: c.table("liked_tracks").select("track_id")
            .eq("user_id", str(user_id)).eq("track_id", str(track_id))
            .execute(), "Failed to check liked status."))

    def like_track(self, raw_jwt: str, user_id: UUID, track_id: UUID) -> None:
        """Insert a liked_tracks row for the verified caller."""
        row = {"user_id": str(user_id), "track_id": str(track_id)}
        self._exec(raw_jwt, lambda c: c.table("liked_tracks").insert(row)
                   .execute(), "Failed to like track.")

    def unlike_track(
        self, raw_jwt: str, user_id: UUID, track_id: UUID
    ) -> None:
        """Delete a liked_tracks row for the verified caller."""
        self._exec(
            raw_jwt, lambda c: c.table("liked_tracks").delete()
            .eq("user_id", str(user_id)).eq("track_id", str(track_id))
            .execute(), "Failed to unlike track.")

    def list_followed(self, raw_jwt: str) -> list[dict[str, Any]]:
        """Return followed artists for the caller newest first."""
        cols = "artist_name,artist_id,provider,created_at"
        return self._exec(raw_jwt, lambda c: c.table("followed_artists")
                          .select(cols).order("created_at", desc=True)
                          .execute(), "Failed to load followed artists.")

    def is_followed(
        self, raw_jwt: str, user_id: UUID, artist_name: str
    ) -> bool:
        """Return True if the caller already follows artist_name."""
        return bool(self._exec(
            raw_jwt, lambda c: c.table("followed_artists")
            .select("artist_name").eq("user_id", str(user_id))
            .eq("artist_name", artist_name).execute(),
            "Failed to check follow status."))

    def follow_artist(
        self, raw_jwt: str, user_id: UUID, artist_name: str,
        provider: str = "audius", artist_id: str = "",
    ) -> None:
        """Insert a followed_artists row for the verified caller."""
        row = {"user_id": str(user_id), "artist_name": artist_name,
               "artist_id": artist_id, "provider": provider}
        self._exec(raw_jwt, lambda c: c.table("followed_artists").insert(row)
                   .execute(), "Failed to follow artist.")

    def unfollow_artist(
        self, raw_jwt: str, user_id: UUID, artist_name: str
    ) -> None:
        """Delete a followed_artists row for the verified caller."""
        self._exec(
            raw_jwt, lambda c: c.table("followed_artists").delete()
            .eq("user_id", str(user_id)).eq("artist_name", artist_name)
            .execute(), "Failed to unfollow artist.")
