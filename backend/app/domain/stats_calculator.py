"""Pure functional listening stats aggregation via reduce (Lab 4)."""

from collections.abc import Iterable
from functools import reduce
from typing import Any

from backend.app.domain.fp_models import TrackMetrics

_Acc = tuple[int, int, dict[str, int], dict[str, int]]


def _step(acc: _Acc, row: dict[str, Any]) -> _Acc:
    """Fold one play_history row into immutable-style counts."""
    plays, total_ms, genres, artists = acc
    dur = max(0, int(row.get("duration_played_ms") or 0))
    nested = row.get("tracks")
    track: dict[str, Any] = nested if isinstance(nested, dict) else row
    genre = str(track.get("genre") or "").strip()
    artist = str(track.get("artist_name") or "").strip()
    next_genres = (
        {**genres, genre: genres.get(genre, 0) + 1} if genre else genres
    )
    next_artists = (
        {**artists, artist: artists.get(artist, 0) + 1} if artist else artists
    )
    return (plays + 1, total_ms + dur, next_genres, next_artists)


def _top_five(counts: dict[str, int]) -> tuple[tuple[str, int], ...]:
    """Return top 5 (name, count) pairs sorted descending by count, name."""
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return tuple(ranked[:5])


def compute_listening_stats(rows: Iterable[dict[str, Any]]) -> TrackMetrics:
    """Aggregate play_history rows into immutable TrackMetrics via reduce."""
    init: _Acc = (0, 0, {}, {})
    plays, total_ms, genres, artists = reduce(_step, rows, init)
    return TrackMetrics(
        total_plays=plays,
        total_minutes=round(total_ms / 60_000.0, 2),
        top_genres=_top_five(genres),
        top_artists=_top_five(artists),
    )
