"""Strict Pydantic v2 DTOs for Track catalog API responses."""

from typing import Literal

from pydantic import Field

from backend.app.domain.track_entity import MAX_DURATION_MS, TrackEntity
from backend.app.schemas.common import StrictSchema


class TrackDTO(StrictSchema):
    """Serialized track metadata returned by discovery and search APIs."""

    id: str | None = None
    provider: Literal["audius", "jamendo"]
    provider_track_id: str
    title: str = Field(min_length=1, max_length=200)
    artist_name: str = Field(min_length=1, max_length=150)
    artist_id: str = ""
    album_title: str = "Single"
    album_id: str = ""
    genre: str = "Electronic"
    mood: str = "Chill"
    duration_ms: int = Field(gt=0, le=MAX_DURATION_MS)
    stream_url: str
    artwork_url: str | None = None
    play_count: int = Field(default=0, ge=0)

    @classmethod
    def from_entity(cls, entity: TrackEntity) -> "TrackDTO":
        """Build TrackDTO from a canonical TrackEntity instance."""
        return cls(id=entity.record_id, **entity.to_record())


class TrackListDTO(StrictSchema):
    """Paginated or search track list envelope with provider status."""

    tracks: list[TrackDTO]
    provider_used: str = "cache"
    degraded: bool = False
