"""Jamendo API v3.0 fallback MusicProvider with graceful unset-key mode."""

import logging
from typing import Any

import httpx

from backend.app.core.provider_exceptions import (
    ExternalProviderError, ProviderTimeoutError,
)
from backend.app.core.url_validator import UrlValidator
from backend.app.domain.music_provider import MusicProvider
from backend.app.domain.provider_mapper import map_jamendo_track
from backend.app.domain.track_entity import TrackEntity

JAMENDO_URL: str = "https://api.jamendo.com/v3.0/tracks/"
_LOGGER = logging.getLogger("spotify_clone")


class JamendoProvider(MusicProvider):
    """Fallback MusicProvider backed by Jamendo Creative Commons API v3."""

    def __init__(
        self, client_id: str = "", validator: UrlValidator | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        """Initialize JamendoProvider; empty client_id disables safely."""
        self._client_id, self._warned = client_id.strip(), False
        self._validator = validator or UrlValidator()
        self._client = http_client or httpx.Client(
            timeout=8.0, follow_redirects=False)

    @property
    def provider_name(self) -> str:
        """Return 'jamendo' provider identifier."""
        return "jamendo"

    @property
    def is_configured(self) -> bool:
        """Return True when JAMENDO_CLIENT_ID is non-empty."""
        return bool(self._client_id)

    def _disabled(self) -> bool:
        """Log one-time warning and return True if client_id is missing."""
        if not self._client_id and not self._warned:
            _LOGGER.warning("JAMENDO_CLIENT_ID is unset; Jamendo disabled.")
            self._warned = True
        return not self._client_id

    def _fetch(self, extra: dict[str, Any]) -> list[TrackEntity]:
        """Execute SSRF-validated GET on Jamendo and map TrackEntity items."""
        url = self._validator.validate_https_url(JAMENDO_URL)
        params = {"client_id": self._client_id, "format": "json",
                  "audioformat": "mp32", "include": "musicinfo", **extra}
        try:
            resp = self._client.get(url, params=params, follow_redirects=False)
            if 300 <= resp.status_code < 400:
                raise ExternalProviderError("Jamendo returned 3xx redirect.")
            resp.raise_for_status()
            payload = resp.json()
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("Jamendo request timed out.") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise ExternalProviderError("Jamendo API request failed.") from exc
        hdr = payload.get("headers") if isinstance(payload, dict) else {}
        if not isinstance(hdr, dict) or hdr.get("status") != "success":
            raise ExternalProviderError("Jamendo returned non-success status.")
        rows = payload.get("results") if isinstance(payload, dict) else []
        return [
            t for r in (rows if isinstance(rows, list) else [])
            if isinstance(r, dict)
            and (t := map_jamendo_track(r, self._validator)) is not None]

    def search_tracks(self, query: str, limit: int = 20) -> list[TrackEntity]:
        """Search Jamendo catalog or return [] cleanly if unconfigured."""
        if self._disabled() or not query.strip():
            return []
        return self._fetch(
            {"search": query.strip(), "limit": max(1, min(limit, 50))})

    def fetch_trending(self, genre: str, limit: int = 20) -> list[TrackEntity]:
        """Fetch popular Jamendo tracks by tag or return [] if unset."""
        if self._disabled():
            return []
        g = genre.strip().lower()
        params: dict[str, Any] = {
            "order": "popularity_week", "limit": max(1, min(limit, 50))}
        if g and g != "all":
            params["tags"] = g.replace("/", "+")
        return self._fetch(params)

    def resolve_stream_url(self, provider_track_id: str) -> str:
        """Resolve validated HTTPS stream URL for a Jamendo track ID."""
        if self._disabled():
            raise ExternalProviderError("Jamendo client ID not configured.")
        tracks = self._fetch({"id": provider_track_id.strip()})
        if not tracks:
            raise ExternalProviderError("Jamendo track stream URL not found.")
        return tracks[0].stream_url
