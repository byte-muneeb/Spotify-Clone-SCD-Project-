"""Isolated Supabase repository for public.tracks reads and admin upserts."""

from collections.abc import Callable, Sequence
from typing import Any

import httpx
from postgrest.exceptions import APIError

from backend.app.core.provider_exceptions import DatabaseError
from backend.app.core.url_validator import UrlValidator
from backend.app.domain.track_entity import TrackEntity
from backend.app.repositories.query_utils import (
    TRACK_COLUMNS,
    parse_tracks,
    sanitize_filter,
)
from backend.app.repositories.supabase_client import SupabaseClientFactory


class TrackRepository:
    """Manages catalog track queries (anon/user) and upserts (admin)."""

    def __init__(
        self, factory: SupabaseClientFactory,
        validator: UrlValidator | None = None,
    ) -> None:
        """Initialize TrackRepository with client factory and validator."""
        self._factory, self._validator = factory, validator or UrlValidator()

    def _read(
        self, tok: str | None, fn: Callable[[Any], Any], err: str
    ) -> list[TrackEntity]:
        """Run read query on user-JWT or anon client and parse entities."""
        cli = (self._factory.for_user(tok) if tok and tok.strip()
               else self._factory.for_anon())
        try:
            q = cli.table("tracks").select(TRACK_COLUMNS)
            return parse_tracks(fn(q).data)
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError(err) from exc

    def list_trending(
        self, limit: int = 20, raw_jwt: str | None = None
    ) -> list[TrackEntity]:
        """Return top cached tracks ordered by play_count descending."""
        cap = max(1, min(limit, 100))
        return self._read(raw_jwt, lambda q: q.order(
            "play_count", desc=True).limit(cap).execute(), "Trending failed.")

    def list_by_genre(
        self, genre: str, limit: int = 20, offset: int = 0,
        raw_jwt: str | None = None,
    ) -> list[TrackEntity]:
        """Return paginated tracks matching genre ordered by popularity."""
        s, end = max(0, offset), max(0, offset) + max(1, min(limit, 100)) - 1
        safe = sanitize_filter(genre)
        if not safe:
            return []
        return self._read(raw_jwt, lambda q: q.ilike(
            "genre", safe).order("play_count", desc=True)
            .range(s, end).execute(), "Genre query failed.")

    def search_cached(
        self, query: str, limit: int = 20, raw_jwt: str | None = None
    ) -> list[TrackEntity]:
        """Search cached tracks by sanitized title or artist substring."""
        safe = sanitize_filter(query)
        if not safe:
            return []
        ex = f"title.ilike.%{safe}%,artist_name.ilike.%{safe}%"
        cap = max(1, min(limit, 100))
        return self._read(raw_jwt, lambda q: q.or_(ex).order(
            "play_count", desc=True).limit(cap).execute(), "Search failed.")

    def upsert_catalog_tracks(
        self, tracks: Sequence[TrackEntity], ignore_duplicates: bool = False
    ) -> list[TrackEntity]:
        """Validate, dedup, and upsert tracks; optional insert-only mode."""
        if not tracks:
            return []
        v = self._validator
        uniq = sorted(dict.fromkeys(tracks),
                      key=lambda t: (t.provider, t.provider_track_id))
        rows = [
            {**t.to_record(), "stream_url": v.validate_https_url(t.stream_url),
             "artwork_url": v.validate_artwork_url(t.meta.artwork_url)}
            for t in uniq]
        try:
            tbl = self._factory.for_catalog_admin().table("tracks")
            res = tbl.upsert(
                rows, on_conflict="provider,provider_track_id",
                ignore_duplicates=ignore_duplicates).execute()
            out = parse_tracks(res.data)
            if not out and ignore_duplicates and len(uniq) == 1:
                q = (tbl.select(TRACK_COLUMNS).eq("provider", uniq[0].provider)
                     .eq("provider_track_id", uniq[0].provider_track_id))
                out = parse_tracks(q.limit(1).execute().data)
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Catalog track upsert failed.") from exc
        return out or uniq
