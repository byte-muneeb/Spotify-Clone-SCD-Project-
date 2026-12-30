"""Picklable CPU-bound similarity scoring worker for multiprocessing."""

from collections import Counter
from collections.abc import Sequence
from math import sqrt
from typing import Any


def _vector(genres: Sequence[str], artists: Sequence[str]) -> Counter[str]:
    """Build a bag-of-features vector from genre and artist labels."""
    feats = [f"g:{g.strip().lower()}" for g in genres if g.strip()]
    feats += [f"a:{a.strip().lower()}" for a in artists if a.strip()]
    return Counter(feats)


def _cosine(left: Counter[str], right: Counter[str]) -> float:
    """Return cosine similarity in [0, 1] between two feature vectors."""
    dot = sum(count * right.get(key, 0) for key, count in left.items())
    norms = sqrt(sum(v * v for v in left.values())) * sqrt(
        sum(v * v for v in right.values())
    )
    return dot / norms if norms else 0.0


def score_candidate_batch(
    target_genres: tuple[str, ...],
    target_artists: tuple[str, ...],
    candidates: tuple[dict[str, Any], ...],
) -> list[tuple[str, float]]:
    """Score candidate rows against the listener taste vector.

    Top-level and built from primitives only, so it pickles under the
    Windows ``spawn`` start method.

    Args:
        target_genres (tuple[str, ...]): Genres from listening history.
        target_artists (tuple[str, ...]): Artists from listening history.
        candidates (tuple[dict[str, Any], ...]): Rows with 'id', 'genre',
            and 'artist' string keys.

    Returns:
        list[tuple[str, float]]: (row id, cosine score) in input order.
    """
    target = _vector(target_genres, target_artists)
    return [
        (
            str(row["id"]),
            round(_cosine(target, _vector(
                (str(row.get("genre", "")),),
                (str(row.get("artist", "")),),
            )), 6),
        )
        for row in candidates
    ]
