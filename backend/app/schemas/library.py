"""Strict Pydantic v2 DTOs for playlists, likes, follows, and stats."""

from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from backend.app.domain.track_entity import MAX_DURATION_MS
from backend.app.schemas.common import StrictSchema
from backend.app.schemas.discovery import TrackMetricsDTO


class PlaylistCreateDTO(StrictSchema):
    """Input payload for POST /api/v1/playlists."""

    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    is_public: bool = False


class PlaylistUpdateDTO(StrictSchema):
    """Input payload for PATCH /api/v1/playlists/{playlist_id}."""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_public: bool | None = None


class PlaylistTrackAddDTO(StrictSchema):
    """Input payload for POST /api/v1/playlists/{playlist_id}/tracks."""

    track_id: UUID


class PlaylistReorderDTO(StrictSchema):
    """Input payload for PUT /api/v1/playlists/{playlist_id}/reorder."""

    from_index: int = Field(ge=0)
    to_index: int = Field(ge=0)


class PlaylistDTO(StrictSchema):
    """Serialized playlist with optional ordered tracks list."""

    id: UUID
    owner_id: UUID
    name: str
    description: str = ""
    is_public: bool = False
    cover_url: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    tracks: list[dict[str, Any]] = []


class LikeToggleDTO(StrictSchema):
    """Input payload for POST /api/v1/library/likes."""

    track_id: UUID


class FollowToggleDTO(StrictSchema):
    """Input payload for POST /api/v1/library/follows."""

    artist_name: str = Field(min_length=1, max_length=150)
    provider: Literal["audius", "jamendo"] = "audius"
    artist_id: str = Field(default="", max_length=120)


class PlayEventDTO(StrictSchema):
    """Input payload for POST /api/v1/history/play."""

    track_id: UUID
    duration_played_ms: int = Field(ge=0, le=MAX_DURATION_MS)


class ListeningStatsDTO(TrackMetricsDTO):
    """Serialized listening stats reduced from play_history."""
