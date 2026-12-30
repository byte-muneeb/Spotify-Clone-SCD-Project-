"""Shared PostgREST query helpers: filter sanitizer and row parsing."""

import re
from typing import Any

from backend.app.core.exceptions import ValidationError
from backend.app.domain.track_entity import TrackEntity

TRACK_COLUMNS: str = (
    "id,provider,provider_track_id,title,artist_name,artist_id,album_title,"
    "album_id,genre,mood,duration_ms,stream_url,artwork_url,play_count"
)
_UNSAFE_RE = re.compile(r"[^\w '/\-]|_")


def sanitize_filter(text: str, max_len: int = 80) -> str:
    """Strip PostgREST filter metacharacters from user-supplied text.

    Removes ``, ( ) % * \\ . : " _`` and every other character except
    letters, digits, spaces, apostrophes, hyphens, and slashes, so input
    can neither inject filter clauses nor add ``ilike`` wildcards.

    Args:
        text (str): Raw user input.
        max_len (int): Maximum characters kept after sanitizing.

    Returns:
        str: Safe, stripped text (possibly empty).
    """
    return _UNSAFE_RE.sub("", text.strip())[:max_len].strip()


def _entity(row: dict[str, Any]) -> TrackEntity | None:
    """Convert one row to TrackEntity, returning None if it is corrupt."""
    try:
        return TrackEntity.from_record(row)
    except (KeyError, ValueError, TypeError, ValidationError):
        return None


def parse_tracks(data: Any) -> list[TrackEntity]:
    """Convert a PostgREST list payload into valid TrackEntity instances."""
    rows = data if isinstance(data, list) else []
    parsed = (_entity(r) for r in rows if isinstance(r, dict))
    return [track for track in parsed if track is not None]
