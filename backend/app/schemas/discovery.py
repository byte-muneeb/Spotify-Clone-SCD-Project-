"""Strict Pydantic v2 DTOs for discovery shelves, browse, and detail pages."""

from typing import Self

from pydantic import Field

from backend.app.domain.fp_models import HomeShelves, TrackMetrics
from backend.app.schemas.common import StrictSchema
from backend.app.schemas.track import TrackDTO


class BrowseQueryParams(StrictSchema):
    """Strict query parameter model for GET /api/v1/discovery/browse."""

    genre: str = Field(min_length=1, max_length=60)
    mood: str | None = Field(default=None, max_length=60)
    limit: int = Field(default=20, ge=1, le=50)
    offset: int = Field(default=0, ge=0, le=500)


class TrackMetricsDTO(StrictSchema):
    """Aggregated listening metrics for an artist or album page."""

    total_plays: int = 0
    total_minutes: float = 0.0
    top_genres: list[tuple[str, int]] = []
    top_artists: list[tuple[str, int]] = []

    @classmethod
    def from_entity(cls, m: TrackMetrics) -> Self:
        """Build TrackMetricsDTO from an immutable TrackMetrics object."""
        return cls(
            total_plays=m.total_plays, total_minutes=m.total_minutes,
            top_genres=list(m.top_genres), top_artists=list(m.top_artists),
        )


class HomeShelvesDTO(StrictSchema):
    """Home shelves response DTO (Trending, Genres, Recent, Recommended)."""

    trending: list[TrackDTO]
    genres: list[str]
    recently_played: list[TrackDTO]
    recommended: list[TrackDTO]

    @classmethod
    def from_entity(cls, s: HomeShelves) -> "HomeShelvesDTO":
        """Build HomeShelvesDTO from an immutable HomeShelves object."""
        d = TrackDTO.from_entity
        return cls(
            trending=[d(t) for t in s.trending], genres=list(s.genres),
            recently_played=[d(t) for t in s.recently_played],
            recommended=[d(t) for t in s.recommended],
        )


class ArtistPageDTO(StrictSchema):
    """Artist detail page payload with ranked tracks and metrics."""

    artist_name: str
    tracks: list[TrackDTO]
    metrics: TrackMetricsDTO


class AlbumPageDTO(StrictSchema):
    """Album detail page payload with ranked tracks and metrics."""

    album_id: str
    tracks: list[TrackDTO]
    metrics: TrackMetricsDTO
