"""Audius REST API v1 concrete MusicProvider implementation."""

from typing import Any

import httpx

from backend.app.core.provider_exceptions import (
    ExternalProviderError,
    ProviderTimeoutError,
)
from backend.app.core.url_validator import UrlValidator
from backend.app.domain.music_provider import MusicProvider
from backend.app.domain.provider_mapper import (
    build_audius_stream_url,
    map_audius_track,
)
from backend.app.domain.track_entity import TrackEntity


AUDIUS_BASE_URL: str = "https://api.audius.co/v1"


class AudiusProvider(MusicProvider):
    """Primary MusicProvider backed by Audius REST API v1."""

    def __init__(
        self,
        app_name: str = "cse301-spotify-clone",
        validator: UrlValidator | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        """Initialize AudiusProvider with SSRF validator and httpx client."""
        self._app_name = app_name.strip() or "cse301-spotify-clone"
        self._validator = validator or UrlValidator()
        self._client = http_client or httpx.Client(
            timeout=8.0, follow_redirects=False
        )

    @property
    def provider_name(self) -> str:
        """Return 'audius' provider identifier."""
        return "audius"

    def _fetch_items(
        self, path: str, params: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Execute SSRF-checked GET without redirects and return data list."""
        url = self._validator.validate_https_url(f"{AUDIUS_BASE_URL}{path}")
        try:
            resp = self._client.get(url, params=params, follow_redirects=False)
            if 300 <= resp.status_code < 400:
                raise ExternalProviderError("Audius returned a 3xx redirect.")
            resp.raise_for_status()
            payload = resp.json()
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("Audius request timed out.") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise ExternalProviderError("Audius API request failed.") from exc
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            raise ExternalProviderError("Malformed Audius response envelope.")
        return [item for item in data if isinstance(item, dict)]

    def _map_rows(self, rows: list[dict[str, Any]]) -> list[TrackEntity]:
        """Map raw Audius track dicts into validated TrackEntity instances."""
        mapped = (
            map_audius_track(row, self._app_name, self._validator)
            for row in rows
        )
        return [track for track in mapped if track is not None]

    def search_tracks(self, query: str, limit: int = 20) -> list[TrackEntity]:
        """Search Audius catalog and return SSRF-validated tracks."""
        cleaned = query.strip()
        if not cleaned:
            return []
        params = {
            "query": cleaned,
            "limit": max(1, min(limit, 50)),
            "app_name": self._app_name,
        }
        return self._map_rows(self._fetch_items("/tracks/search", params))

    def fetch_trending(self, genre: str, limit: int = 20) -> list[TrackEntity]:
        """Fetch Audius trending tracks optionally filtered by genre."""
        params: dict[str, Any] = {
            "limit": max(1, min(limit, 50)), "app_name": self._app_name
        }
        if genre.strip() and genre.strip().lower() != "all":
            params["genre"] = genre.strip()
        return self._map_rows(self._fetch_items("/tracks/trending", params))

    def resolve_stream_url(self, provider_track_id: str) -> str:
        """Build canonical validated Audius streaming endpoint URL."""
        return build_audius_stream_url(
            provider_track_id, self._app_name, self._validator
        )
