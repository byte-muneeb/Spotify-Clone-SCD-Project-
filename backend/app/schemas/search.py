"""Strict Pydantic v2 DTOs for search, lazy-cache, and search history."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator

from backend.app.core.url_validator import UrlValidator
from backend.app.domain.track_entity import MAX_DURATION_MS, TrackEntity
from backend.app.schemas.common import StrictSchema
from backend.app.schemas.track import TrackDTO


class SearchQueryParams(StrictSchema):
    """Strict query parameter model for GET /api/v1/search."""

    q: str = Field(min_length=1, max_length=120)
    genre: str | None = Field(default=None, max_length=60)
    mood: str | None = Field(default=None, max_length=60)
    provider: Literal["audius", "jamendo"] | None = None
    max_duration_ms: int | None = Field(default=None, gt=0, le=MAX_DURATION_MS)
    limit: int = Field(default=20, ge=1, le=50)


class LazyCacheTrackDTO(TrackDTO):
    """Strict input payload for POST /api/v1/tracks/lazy-cache."""

    @field_validator("stream_url")
    @classmethod
    def require_https(cls, value: str) -> str:
        """Enforce SSRF allowlist and HTTPS scheme on stream_url."""
        return UrlValidator().validate_https_url(value)

    @field_validator("artwork_url")
    @classmethod
    def sanitize_artwork(cls, value: str | None) -> str | None:
        """Coerce unsafe or non-HTTPS artwork URLs to None."""
        return UrlValidator().validate_artwork_url(value)

    def to_entity(self) -> TrackEntity:
        """Convert validated DTO into a canonical TrackEntity."""
        return TrackEntity.from_record(self.model_dump())


class SearchHistoryItemDTO(StrictSchema):
    """Serialized search_history row returned to the authenticated caller."""

    id: UUID
    query: str
    created_at: datetime
