"""Immutable value objects for pure functional filtering and scoring."""

from dataclasses import dataclass

from backend.app.domain.track_entity import TrackEntity


@dataclass(frozen=True)
class FilterSpec:
    """Immutable filter criteria where None means "no constraint".

    Attributes:
        query (str): Free-text search keywords (used by services only).
        genre (str | None): Case-insensitive exact genre.
        mood (str | None): Case-insensitive exact mood.
        provider (str | None): 'audius' or 'jamendo'.
        max_duration_ms (int | None): Inclusive maximum track length.
    """

    query: str = ""
    genre: str | None = None
    mood: str | None = None
    provider: str | None = None
    max_duration_ms: int | None = None


@dataclass(frozen=True)
class ScoredTrack:
    """Similarity score (0.0-1.0) for a '<provider>:<track_id>' key."""

    track_id: str
    score: float


@dataclass(frozen=True)
class TrackMetrics:
    """Aggregated listening metrics reduced from a track collection."""

    total_plays: int = 0
    total_minutes: float = 0.0
    top_genres: tuple[tuple[str, int], ...] = ()
    top_artists: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class HomeShelves:
    """Immutable Home page shelves returned by CatalogFacade."""

    trending: tuple[TrackEntity, ...] = ()
    genres: tuple[str, ...] = ()
    recently_played: tuple[TrackEntity, ...] = ()
    recommended: tuple[TrackEntity, ...] = ()
