"""Windows-safe multiprocessing recommendation ranking service (Lab 7)."""

from collections.abc import Sequence
import math
import multiprocessing as mp
import os
from typing import Any

from backend.app.domain.fp_models import ScoredTrack
from backend.app.domain.fp_pipelines import iter_track_chunks
from backend.app.domain.similarity_worker import score_candidate_batch
from backend.app.domain.track_entity import TrackEntity


def _key(track: TrackEntity) -> str:
    """Return the canonical '<provider>:<provider_track_id>' row key."""
    return f"{track.provider}:{track.provider_track_id}"


def _row(track: TrackEntity) -> dict[str, str]:
    """Flatten a track into picklable primitives for the worker."""
    return {
        "id": _key(track), "genre": track.meta.genre,
        "artist": track.artist_name,
    }


class RecommendationService:
    """Ranks candidates by taste similarity, using spawn workers if large."""

    def __init__(
        self, parallel_threshold: int = 256, max_workers: int | None = None
    ) -> None:
        """Configure the inline/parallel cutoff and bounded worker count."""
        self._threshold = max(1, parallel_threshold)
        self._workers = max(1, max_workers or min(2, os.cpu_count() or 1))

    def score_rows(
        self, genres: tuple[str, ...], artists: tuple[str, ...],
        rows: tuple[dict[str, Any], ...],
    ) -> list[ScoredTrack]:
        """Score rows inline or across a spawn-context process pool."""
        if not rows:
            return []
        if len(rows) < self._threshold:
            pairs = score_candidate_batch(genres, artists, rows)
        else:
            size = math.ceil(len(rows) / self._workers)
            jobs = [
                (genres, artists, chunk)
                for chunk in iter_track_chunks(rows, size)
            ]
            ctx = mp.get_context("spawn")
            with ctx.Pool(processes=min(self._workers, len(jobs))) as pool:
                parts = pool.starmap(score_candidate_batch, jobs)
            pairs = [pair for part in parts for pair in part]
        return [ScoredTrack(track_id, score) for track_id, score in pairs]

    def rank_for_user(
        self, seed_genres: Sequence[str], seed_artists: Sequence[str],
        candidates: Sequence[TrackEntity], limit: int = 20,
    ) -> list[TrackEntity]:
        """Return up to limit candidates with score > 0, best match first."""
        by_key = {_key(t): t for t in candidates}
        rows = tuple(_row(t) for t in by_key.values())
        scored = [
            s for s in self.score_rows(
                tuple(seed_genres), tuple(seed_artists), rows
            ) if s.score > 0
        ]
        scored.sort(key=lambda s: (-s.score, s.track_id))
        return [by_key[s.track_id] for s in scored[:max(1, min(limit, 100))]]
