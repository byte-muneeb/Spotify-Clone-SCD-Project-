"""Concurrent multi-genre catalog seeder with checkpoint recovery (Lab 7)."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import threading
from typing import Protocol

from backend.app.core.exceptions import SpotifyAppError
from backend.app.core.provider_exceptions import ExternalProviderError
from backend.app.repositories.track_repository import TrackRepository
from backend.app.services.resilient_provider import ResilientMusicProvider

DEFAULT_SEED_GENRES: tuple[str, ...] = (
    "Electronic", "Hip-Hop/Rap", "Rock", "Pop", "Lo-Fi", "Jazz"
)


@dataclass(frozen=True)
class SeedOptions:
    """Immutable runtime parameters controlling concurrent seeding."""

    per_genre: int = 12
    max_workers: int = 4
    dry_run: bool = False
    resume: bool = True


class SeedCheckpointProtocol(Protocol):
    """Protocol decoupling backend seeding service from tools checkpoint."""

    def load_completed_genres(self) -> set[str]:
        """Return set of genres already seeded in prior runs."""

    def mark_genre_completed(self, genre: str, count: int) -> None:
        """Persist genre completion atomically after successful upsert."""

    def reset(self) -> None:
        """Clear saved checkpoint state."""


class CatalogSeedService:
    """Fetches and upserts genre catalogs concurrently on named threads."""

    def __init__(
        self, provider: ResilientMusicProvider,
        track_repo: TrackRepository | None, checkpoint: SeedCheckpointProtocol,
    ) -> None:
        """Initialize service via composition of provider, repo, checkpoint."""
        self._provider = provider
        self._track_repo = track_repo
        self._checkpoint = checkpoint
        self._lock = threading.Lock()

    def seed_one_genre(self, genre: str, opts: SeedOptions) -> tuple[str, int]:
        """Fetch, deduplicate, upsert, and checkpoint a single genre."""
        tracks, src = self._provider.trending_with_failover(
            genre, opts.per_genre
        )
        if src == "degraded":
            raise ExternalProviderError(
                f"All music providers failed while seeding genre '{genre}'."
            )
        deduped = list(dict.fromkeys(tracks))
        if not opts.dry_run and self._track_repo is not None:
            self._track_repo.upsert_catalog_tracks(deduped)
            with self._lock:
                self._checkpoint.mark_genre_completed(genre, len(deduped))
        return genre, len(deduped)

    def seed_genres(
        self, genres: tuple[str, ...] = DEFAULT_SEED_GENRES,
        options: SeedOptions | None = None,
    ) -> dict[str, int]:
        """Seed pending genres concurrently using named SeedWorker threads."""
        opts = options or SeedOptions()
        if not opts.resume and not opts.dry_run:
            self._checkpoint.reset()
        done = (
            set() if opts.dry_run else self._checkpoint.load_completed_genres()
        )
        pending = [g for g in genres if g not in done]
        if not pending:
            return {}
        counts: dict[str, int] = {}
        first_err: SpotifyAppError | None = None
        workers = max(1, min(opts.max_workers, len(pending)))
        with ThreadPoolExecutor(
            max_workers=workers, thread_name_prefix="SeedWorker"
        ) as pool:
            futs = [pool.submit(self.seed_one_genre, g, opts) for g in pending]
            for fut in futs:
                try:
                    name, count = fut.result()
                    with self._lock:
                        counts[name] = count
                except SpotifyAppError as exc:
                    first_err = first_err or exc
        if first_err is not None:
            raise first_err
        return counts
