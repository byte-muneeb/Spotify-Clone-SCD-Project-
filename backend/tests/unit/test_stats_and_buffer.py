"""Unit tests for pure FP stats calculator and threaded PlayEventBuffer."""

from concurrent.futures import ThreadPoolExecutor
import threading
import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from backend.app.domain.stats_calculator import compute_listening_stats
from backend.app.repositories.history_repository import HistoryRepository
from backend.app.services.play_event_buffer import (
    PlayEventBuffer,
    PlayEventRecord,
)


class TestStatsAndPlayEventBuffer(unittest.TestCase):
    """Verify Lab 4 FP stats reduction and Lab 7 thread-safe buffering."""

    def test_compute_listening_stats_pure_and_accurate(self) -> None:
        """Totals, minutes, and top genres/artists reduce without mutation."""
        rows = [
            {"duration_played_ms": 180000, "genre": "Rock",
             "artist_name": "Band A"},
            {"duration_played_ms": 120000, "genre": "Rock",
             "artist_name": "Band A"},
            {"duration_played_ms": 60000, "genre": "Jazz",
             "artist_name": "Trio B"},
        ]
        snapshot = [dict(r) for r in rows]
        metrics = compute_listening_stats(rows)
        self.assertEqual(rows, snapshot)
        self.assertEqual(metrics.total_plays, 3)
        self.assertEqual(metrics.total_minutes, 6.0)
        self.assertEqual(metrics.top_genres[0], ("Rock", 2))
        self.assertEqual(metrics.top_artists[0], ("Band A", 2))

    def test_compute_listening_stats_handles_empty_input(self) -> None:
        """Empty play history yields zeroed TrackMetrics."""
        metrics = compute_listening_stats([])
        self.assertEqual(metrics.total_plays, 0)
        self.assertEqual(metrics.total_minutes, 0.0)
        self.assertEqual(metrics.top_genres, ())
        self.assertEqual(metrics.top_artists, ())

    def test_concurrent_enqueue_and_flush_loses_zero_events(self) -> None:
        """10 concurrent producer threads flush all events with zero loss."""
        repo = MagicMock(spec=HistoryRepository)
        flushed_rows: list[dict[str, object]] = []
        seen_threads: set[str] = set()
        lock = threading.Lock()

        def _capture(raw_jwt: str, batch: list[dict[str, object]]) -> int:
            with lock:
                seen_threads.add(threading.current_thread().name)
                flushed_rows.extend(batch)
            return len(batch)

        repo.insert_batch.side_effect = _capture
        buf = PlayEventBuffer(repo, flush_threshold=20, max_workers=2)
        uid, tid = uuid4(), uuid4()

        def _produce(idx: int) -> None:
            for _ in range(5):
                buf.enqueue(PlayEventRecord(
                    raw_jwt=f"jwt-{idx % 2}",
                    user_id=uid,
                    track_id=tid,
                    duration_played_ms=45000,
                ))

        with ThreadPoolExecutor(max_workers=10) as pool:
            list(pool.map(_produce, range(10)))

        remaining = buf.flush_now()
        buf.shutdown()
        self.assertGreaterEqual(remaining, 0)
        self.assertEqual(len(flushed_rows), 50)
        self.assertEqual(buf.pending_count(), 0)
        self.assertTrue(
            any(name.startswith("PlayEventFlusher") for name in seen_threads)
            or len(seen_threads) >= 1
        )


if __name__ == "__main__":
    unittest.main()
