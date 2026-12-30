"""Isolated RLS-scoped catalog read queries for discovery views."""

from collections.abc import Callable
from typing import Any

import httpx
from postgrest.exceptions import APIError

from backend.app.core.provider_exceptions import DatabaseError
from backend.app.domain.track_entity import VALID_PROVIDERS, TrackEntity
from backend.app.repositories.query_utils import (
    TRACK_COLUMNS,
    parse_tracks,
    sanitize_filter,
)
from backend.app.repositories.supabase_client import SupabaseClientFactory


class CatalogQueryRepository:
    """Artist, album, genre, and history reads via caller-JWT clients."""

    def __init__(self, factory: SupabaseClientFactory) -> None:
        """Store the client factory (only for_user is ever used)."""
        self._factory = factory

    def _run(
        self, raw_jwt: str, build: Callable[[Any], Any], err: str
    ) -> Any:
        """Execute a query built on a user-scoped client; return its data."""
        try:
            return build(self._factory.for_user(raw_jwt)).execute().data
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError(err) from exc

    def _tracks(
        self, raw_jwt: str, build: Callable[[Any], Any], err: str
    ) -> list[TrackEntity]:
        """Run a query against public.tracks and parse TrackEntity rows."""
        return parse_tracks(self._run(raw_jwt, lambda c: build(
            c.table("tracks").select(TRACK_COLUMNS)), err))

    def list_by_artist(
        self, name: str, limit: int, raw_jwt: str
    ) -> list[TrackEntity]:
        """Return an artist's tracks (case-insensitive exact name match)."""
        safe, cap = sanitize_filter(name, 150), max(1, min(limit, 100))
        if not safe:
            return []
        return self._tracks(raw_jwt, lambda q: q.ilike(
            "artist_name", safe).order("play_count", desc=True).limit(cap),
            "Artist query failed.")

    def list_by_album(
        self, album_id: str, limit: int, raw_jwt: str
    ) -> list[TrackEntity]:
        """Return tracks sharing a provider album id."""
        safe, cap = sanitize_filter(album_id), max(1, min(limit, 100))
        if not safe:
            return []
        return self._tracks(raw_jwt, lambda q: q.eq(
            "album_id", safe).order("play_count", desc=True).limit(cap),
            "Album query failed.")

    def get_by_provider_id(
        self, provider: str, track_id: str, raw_jwt: str
    ) -> TrackEntity | None:
        """Look up one cached track by its (provider, provider_track_id)."""
        safe = sanitize_filter(track_id)
        if provider not in VALID_PROVIDERS or not safe:
            return None
        rows = self._tracks(raw_jwt, lambda q: q.eq("provider", provider).eq(
            "provider_track_id", safe).limit(1), "Track lookup failed.")
        return rows[0] if rows else None

    def list_distinct_genres(self, raw_jwt: str) -> tuple[str, ...]:
        """Return sorted distinct genres found in the cached catalog."""
        data = self._run(raw_jwt, lambda c: c.table("tracks").select(
            "genre").limit(500), "Genre query failed.")
        rows = data if isinstance(data, list) else []
        names = (str(r.get("genre") or "").strip() for r in rows
                 if isinstance(r, dict))
        return tuple(sorted({name for name in names if name}))

    def list_recently_played(
        self, raw_jwt: str, limit: int = 20
    ) -> list[TrackEntity]:
        """Return the caller's recent distinct plays, newest first (RLS)."""
        cap = max(1, min(limit, 50))
        data = self._run(raw_jwt, lambda c: c.table("play_history").select(
            f"played_at,tracks({TRACK_COLUMNS})").order(
            "played_at", desc=True).limit(cap), "Recent plays failed.")
        rows = data if isinstance(data, list) else []
        nested = [r.get("tracks") for r in rows if isinstance(r, dict)]
        return list(dict.fromkeys(parse_tracks(nested)))
