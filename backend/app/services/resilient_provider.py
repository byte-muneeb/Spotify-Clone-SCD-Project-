"""Fault-tolerant MusicProvider composition with bounded retry & failover."""

from collections.abc import Callable
import logging

from backend.app.core.provider_exceptions import ExternalProviderError
from backend.app.core.retry_helper import execute_with_retry
from backend.app.domain.music_provider import MusicProvider
from backend.app.domain.track_entity import TrackEntity


_LOGGER = logging.getLogger("spotify_clone")


class ResilientMusicProvider:
    """Composes primary and fallback MusicProviders with 3x bounded retry."""

    def __init__(
        self,
        primary: MusicProvider,
        fallback: MusicProvider,
        max_attempts: int = 3,
        backoff_sec: float = 0.5,
    ) -> None:
        """Initialize resilient provider pipeline via composition."""
        self._primary = primary
        self._fallback = fallback
        self._max_attempts = max(1, max_attempts)
        self._backoff_sec = max(0.0, backoff_sec)

    def _run_with_failover(
        self,
        primary_fn: Callable[[], list[TrackEntity]],
        fallback_fn: Callable[[], list[TrackEntity]],
    ) -> tuple[list[TrackEntity], str]:
        """Try primary with retry; fail over to fallback; degrade cleanly."""
        try:
            tracks = execute_with_retry(
                primary_fn,
                attempts=self._max_attempts,
                backoff_sec=self._backoff_sec,
            )
            return tracks, self._primary.provider_name
        except ExternalProviderError as exc:
            _LOGGER.warning(
                "Primary provider %s failed: %s; attempting failover.",
                self._primary.provider_name,
                exc.message,
            )

        if not getattr(self._fallback, "is_configured", True):
            return [], "degraded"

        try:
            tracks = execute_with_retry(
                fallback_fn,
                attempts=self._max_attempts,
                backoff_sec=self._backoff_sec,
            )
            return tracks, self._fallback.provider_name
        except ExternalProviderError as exc:
            _LOGGER.warning(
                "Fallback provider %s failed: %s; returning degraded cache.",
                self._fallback.provider_name,
                exc.message,
            )
            return [], "degraded"

    def search_with_failover(
        self, query: str, limit: int = 20
    ) -> tuple[list[TrackEntity], str]:
        """Search tracks via primary with automatic failover and fallback."""
        return self._run_with_failover(
            lambda: self._primary.search_tracks(query, limit),
            lambda: self._fallback.search_tracks(query, limit),
        )

    def trending_with_failover(
        self, genre: str, limit: int = 20
    ) -> tuple[list[TrackEntity], str]:
        """Fetch trending tracks by genre with retry, failover, & fallback."""
        return self._run_with_failover(
            lambda: self._primary.fetch_trending(genre, limit),
            lambda: self._fallback.fetch_trending(genre, limit),
        )
