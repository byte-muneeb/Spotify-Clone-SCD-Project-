"""Pure side-effect-free filter, composition, and chunking pipelines."""

from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Sequence
from functools import reduce
from typing import Any, TypeVar

from backend.app.core.exceptions import ValidationError
from backend.app.domain.fp_models import FilterSpec, TrackMetrics
from backend.app.domain.track_entity import TrackEntity

T = TypeVar("T")
Predicate = Callable[[TrackEntity], bool]


def compose(*funcs: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Compose unary functions left-to-right: compose(f, g)(x) == g(f(x))."""
    return lambda value: reduce(lambda acc, fn: fn(acc), funcs, value)


def compose_predicates(*preds: Predicate) -> Predicate:
    """AND-combine predicates into one; an empty composition accepts all."""
    return lambda track: all(pred(track) for pred in preds)


def _same(get: Callable[[TrackEntity], str], want: str) -> Predicate:
    """Build a case-insensitive equality predicate on one track field."""
    target = want.strip().lower()
    return lambda track: get(track).strip().lower() == target


def _within(max_ms: int) -> Predicate:
    """Build a predicate accepting tracks no longer than max_ms."""
    return lambda track: track.duration_ms <= max_ms


def build_predicates(spec: FilterSpec) -> tuple[Predicate, ...]:
    """Build one higher-order predicate per active FilterSpec constraint."""
    rules: tuple[tuple[str | None, Callable[[TrackEntity], str]], ...] = (
        (spec.genre, lambda t: t.meta.genre),
        (spec.mood, lambda t: t.meta.mood),
        (spec.provider, lambda t: t.provider),
    )
    equals = tuple(_same(get, want) for want, get in rules if want)
    if spec.max_duration_ms is None:
        return equals
    return (*equals, _within(spec.max_duration_ms))


def apply_filters(
    tracks: Iterable[TrackEntity], spec: FilterSpec
) -> tuple[TrackEntity, ...]:
    """Return tracks matching every active constraint (query is ignored)."""
    return tuple(filter(compose_predicates(*build_predicates(spec)), tracks))


def dedup_tracks(tracks: Iterable[TrackEntity]) -> tuple[TrackEntity, ...]:
    """Drop duplicate (provider, track_id) keys, keeping first-seen order."""
    return tuple(dict.fromkeys(tracks))


def rank_tracks(tracks: Iterable[TrackEntity]) -> tuple[TrackEntity, ...]:
    """Return tracks ordered by popularity (TrackEntity.__lt__) descending."""
    return tuple(sorted(tracks, reverse=True))


def iter_track_chunks(
    items: Sequence[T], size: int
) -> Iterator[tuple[T, ...]]:
    """Lazily yield immutable chunks of at most size items.

    Raises:
        ValidationError: On first iteration if size < 1.
    """
    if size < 1:
        raise ValidationError("Chunk size must be >= 1.")
    for start in range(0, len(items), size):
        yield tuple(items[start:start + size])


def _top(values: Iterable[str]) -> tuple[tuple[str, int], ...]:
    """Return the three most common values with counts, in stable order."""
    return tuple(Counter(values).most_common(3))


def compute_metrics(tracks: Sequence[TrackEntity]) -> TrackMetrics:
    """Reduce tracks into immutable TrackMetrics (plays, minutes, tops)."""
    plays = reduce(lambda acc, t: acc + t.meta.play_count, tracks, 0)
    millis = reduce(lambda acc, t: acc + t.duration_ms, tracks, 0)
    return TrackMetrics(
        total_plays=plays,
        total_minutes=round(millis / 60000, 2),
        top_genres=_top(filter(None, map(lambda t: t.meta.genre, tracks))),
        top_artists=_top(filter(None, map(lambda t: t.artist_name, tracks))),
    )
