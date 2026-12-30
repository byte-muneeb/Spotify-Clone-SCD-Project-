"""RLS-scoped Supabase repository for playlists and playlist_tracks."""

from typing import Any
from uuid import UUID

import httpx
from postgrest.exceptions import APIError

from backend.app.core.exceptions import NotFoundError
from backend.app.core.provider_exceptions import DatabaseError
from backend.app.repositories.supabase_client import SupabaseClientFactory

_COLS = "id,owner_id,name,description,is_public,cover_url"
_ERRS = (APIError, httpx.HTTPError, ValueError)


class PlaylistRepository:
    """CRUD and contiguous track ordering using only caller JWT (RLS)."""

    def __init__(self, factory: SupabaseClientFactory) -> None:
        """Store SupabaseClientFactory (never uses service_role)."""
        self._factory = factory

    def list_mine(self, raw_jwt: str) -> list[dict[str, Any]]:
        """Return playlists visible to the caller ordered by updated_at."""
        try:
            res = (self._factory.for_user(raw_jwt).table("playlists")
                   .select(_COLS).order("updated_at", desc=True).execute())
        except _ERRS as exc:
            raise DatabaseError("Failed to list playlists.") from exc
        return [r for r in (res.data or []) if isinstance(r, dict)]

    def get_with_tracks(self, raw_jwt: str, pid: UUID) -> dict[str, Any]:
        """Load one playlist plus ordered playlist_tracks rows."""
        cli = self._factory.for_user(raw_jwt)
        try:
            p_res = (cli.table("playlists").select(_COLS)
                     .eq("id", str(pid)).execute())
            t_res = (cli.table("playlist_tracks")
                     .select("track_id,position,tracks(*)")
                     .eq("playlist_id", str(pid)).order("position").execute())
        except _ERRS as exc:
            raise DatabaseError("Failed to load playlist.") from exc
        if not p_res.data or not isinstance(p_res.data[0], dict):
            raise NotFoundError("Playlist not found.")
        tracks = [r for r in (t_res.data or []) if isinstance(r, dict)]
        return {**p_res.data[0], "tracks": tracks}

    def create(
        self, raw_jwt: str, owner_id: UUID, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Insert a new playlist owned by the verified caller."""
        try:
            res = (self._factory.for_user(raw_jwt).table("playlists")
                   .insert({**data, "owner_id": str(owner_id)}).execute())
        except _ERRS as exc:
            raise DatabaseError("Failed to create playlist.") from exc
        if not res.data or not isinstance(res.data[0], dict):
            raise DatabaseError("Playlist insert returned empty data.")
        return {**res.data[0], "tracks": []}

    def update_meta(
        self, raw_jwt: str, pid: UUID, updates: dict[str, Any]
    ) -> dict[str, Any]:
        """Update playlist metadata fields for the verified owner."""
        try:
            res = (self._factory.for_user(raw_jwt).table("playlists")
                   .update(updates).eq("id", str(pid)).execute())
        except _ERRS as exc:
            raise DatabaseError("Failed to update playlist.") from exc
        if not res.data:
            raise NotFoundError("Playlist not found.")
        return self.get_with_tracks(raw_jwt, pid)

    def delete(self, raw_jwt: str, pid: UUID) -> None:
        """Delete a playlist owned by the verified caller."""
        try:
            res = (self._factory.for_user(raw_jwt).table("playlists")
                   .delete().eq("id", str(pid)).execute())
        except _ERRS as exc:
            raise DatabaseError("Failed to delete playlist.") from exc
        if not res.data:
            raise NotFoundError("Playlist not found.")

    def replace_track_order(
        self, raw_jwt: str, pid: UUID, track_ids: list[UUID]
    ) -> None:
        """Replace playlist_tracks with contiguous 0..N-1 positions."""
        cli = self._factory.for_user(raw_jwt)
        rows = [
            {"playlist_id": str(pid), "track_id": str(t), "position": i}
            for i, t in enumerate(track_ids)
        ]
        try:
            cli.table("playlist_tracks").delete().eq(
                "playlist_id", str(pid)).execute()
            if rows:
                cli.table("playlist_tracks").insert(rows).execute()
        except _ERRS as exc:
            raise DatabaseError("Failed to reorder playlist tracks.") from exc
