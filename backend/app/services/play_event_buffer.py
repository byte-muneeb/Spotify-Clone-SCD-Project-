"""Thread-safe play event buffer with named ThreadPoolExecutor (Lab 7)."""

from collections import defaultdict
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
import logging
import threading
from typing import Any
from uuid import UUID

from backend.app.core.exceptions import SpotifyAppError
from backend.app.repositories.history_repository import HistoryRepository

_LOGGER = logging.getLogger("spotify_clone")


@dataclass(frozen=True)
class PlayEventRecord:
    """Immutable buffered play event scoped to a verified caller JWT."""

    raw_jwt: str
    user_id: UUID
    track_id: UUID
    duration_played_ms: int


class PlayEventBuffer:
    """Buffers play events under threading.Lock and flushes asynchronously."""

    def __init__(
        self, history_repo: HistoryRepository,
        flush_threshold: int = 25, max_workers: int = 2,
    ) -> None:
        """Initialize lock, buffer, and named background flusher pool."""
        self._repo = history_repo
        self._threshold = max(1, flush_threshold)
        self._lock = threading.Lock()
        self._buffer: list[PlayEventRecord] = []
        self._futures: list[Future[int]] = []
        self._executor = ThreadPoolExecutor(
            max_workers=max(1, max_workers),
            thread_name_prefix="PlayEventFlusher",
        )

    def _persist_batch(self, batch: list[PlayEventRecord]) -> int:
        """Persist a drained batch grouped by caller JWT to preserve RLS."""
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for ev in batch:
            grouped[ev.raw_jwt].append({
                "user_id": str(ev.user_id),
                "track_id": str(ev.track_id),
                "duration_played_ms": max(0, ev.duration_played_ms),
            })
        inserted = 0
        for raw_jwt, rows in grouped.items():
            try:
                inserted += self._repo.insert_batch(raw_jwt, rows)
            except SpotifyAppError as exc:
                _LOGGER.warning("PlayEventBuffer flush err: %s", exc.message)
        return inserted

    def enqueue(self, event: PlayEventRecord) -> None:
        """Append one event under lock and submit a flush at threshold."""
        batch: list[PlayEventRecord] = []
        with self._lock:
            self._buffer.append(event)
            if len(self._buffer) >= self._threshold:
                batch = self._buffer[:]
                self._buffer.clear()
        if batch:
            fut = self._executor.submit(self._persist_batch, batch)
            with self._lock:
                self._futures = [f for f in self._futures if not f.done()]
                self._futures.append(fut)

    def pending_count(self) -> int:
        """Return number of buffered events not yet drained."""
        with self._lock:
            return len(self._buffer)

    def flush_now(self) -> int:
        """Drain remaining buffer, wait for flushes, return total count."""
        with self._lock:
            batch = self._buffer[:]
            self._buffer.clear()
            pending = self._futures[:]
            self._futures.clear()
        total = 0
        if batch:
            pending.append(self._executor.submit(self._persist_batch, batch))
        for fut in pending:
            total += fut.result()
        return total

    def shutdown(self) -> None:
        """Flush all buffered events cleanly and shut down worker threads."""
        self.flush_now()
        self._executor.shutdown(wait=True)
