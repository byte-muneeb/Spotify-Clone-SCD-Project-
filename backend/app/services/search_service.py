"""Search orchestration: cache-first, live failover merge, lazy caching."""

from dataclasses import replace
import logging

from backend.app.core.exceptions import SpotifyAppError, ValidationError
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.core.url_validator import UrlValidator
from backend.app.domain.fp_models import FilterSpec
from backend.app.domain.fp_pipelines import (
    apply_filters,
    dedup_tracks,
    rank_tracks,
)
from backend.app.domain.provider_mapper import build_audius_stream_url
from backend.app.domain.track_entity import TrackEntity
from backend.app.repositories.search_history_repo import (
    SearchHistoryRepository,
)
from backend.app.repositories.track_repository import TrackRepository
from backend.app.services.resilient_provider import ResilientMusicProvider

_LOGGER = logging.getLogger("spotify_clone")


class SearchService:
    """Merges the Supabase cache with live providers and lazy-caches."""

    def __init__(
        self, provider: ResilientMusicProvider, track_repo: TrackRepository,
        history_repo: SearchHistoryRepository,
        app_name: str = "cse301-spotify-clone",
    ) -> None:
        """Compose provider, track repository, history, and app name."""
        self._provider, self._track_repo = provider, track_repo
        self._history, self._app_name = history_repo, app_name
        self._validator = UrlValidator()

    def _remember(self, user: AuthenticatedUser, query: str) -> None:
        """Record history best-effort; outages never break search."""
        try:
            self._history.record_query(user.raw_jwt, user.user_id, query)
        except SpotifyAppError as exc:
            _LOGGER.warning("Search history skipped: %s", exc.message)

    def search(
        self, user: AuthenticatedUser, spec: FilterSpec, limit: int = 20
    ) -> tuple[list[TrackEntity], str, bool]:
        """Search cache first, then live providers only if cache is short.

        Args:
            user (AuthenticatedUser): Verified caller (JWT forwarded).
            spec (FilterSpec): Query text plus optional filters.
            limit (int): Maximum results (1..50).

        Returns:
            tuple[list[TrackEntity], str, bool]: Ranked tracks, source
            ('cache' or provider name), and whether providers were down.

        Raises:
            ValidationError: If the query is blank.
        """
        query, cap = spec.query.strip(), max(1, min(limit, 50))
        if not query:
            raise ValidationError("Search query must not be empty.")
        cached = self._track_repo.search_cached(
            query, cap, raw_jwt=user.raw_jwt
        )
        self._remember(user, query)
        live: list[TrackEntity] = []
        used, degraded = "cache", False
        if len(apply_filters(cached, spec)) < cap:
            live, source = self._provider.search_with_failover(query, cap)
            degraded = source == "degraded"
            used = "cache" if degraded else source
        merged = apply_filters(dedup_tracks([*cached, *live]), spec)
        return list(rank_tracks(merged)[:cap]), used, degraded

    def lazy_cache_track(self, track: TrackEntity) -> TrackEntity:
        """Insert-only cache of one validated track (never overwrites).

        Audius stream URLs are rebuilt canonically so clients cannot pin
        arbitrary URLs; the repository re-validates every URL.

        Raises:
            ValidationError: If track is not a TrackEntity.
        """
        if not isinstance(track, TrackEntity):
            raise ValidationError("Only validated tracks can be cached.")
        safe = track
        if track.provider == "audius":
            url = build_audius_stream_url(
                track.provider_track_id, self._app_name, self._validator
            )
            safe = replace(track, stream_url=url)
        saved = self._track_repo.upsert_catalog_tracks(
            [safe], ignore_duplicates=True
        )
        return saved[0] if saved else safe
