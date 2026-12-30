"""Unit tests for concurrent seeding threads and checkpoint recovery."""

from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import MagicMock

from backend.app.core.provider_exceptions import (
    CheckpointError,
    ExternalProviderError,
)
from backend.app.domain.track_entity import TrackEntity, TrackMeta
from backend.app.services.seed_service import CatalogSeedService, SeedOptions
from tools.seed_checkpoint import SeedCheckpointManager


class TestConcurrentCheckpointedSeeder(unittest.TestCase):
    """Verify named SeedWorker threads, dry-run, and failure recovery."""

    def setUp(self) -> None:
        """Create temporary checkpoint path and mocked provider/repo."""
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.cp_path = Path(self.tmp_dir.name) / ".seed_checkpoint.json"
        self.checkpoint = SeedCheckpointManager(checkpoint_path=self.cp_path)
        self.mock_provider = MagicMock()
        self.mock_repo = MagicMock()
        self.seen_threads: set[str] = set()
        self.seen_lock = threading.Lock()

    def tearDown(self) -> None:
        """Clean up temporary checkpoint directory."""
        self.tmp_dir.cleanup()

    def _track_for(self, genre: str) -> TrackEntity:
        """Create deterministic TrackEntity for a genre."""
        return TrackEntity(
            provider="audius",
            provider_track_id=f"id_{genre}",
            title=f"{genre} Track",
            artist_name="Artist",
            duration_ms=180000,
            stream_url=f"https://api.audius.co/v1/tracks/id_{genre}/stream",
            meta=TrackMeta(genre=genre),
        )

    def test_dry_run_uses_named_seed_workers_and_skips_writes(self) -> None:
        """--dry-run runs on SeedWorker threads without DB/checkpoint write."""
        def _fake_trending(
            genre: str, _limit: int
        ) -> tuple[list[TrackEntity], str]:
            with self.seen_lock:
                self.seen_threads.add(threading.current_thread().name)
            return [self._track_for(genre)], "audius"

        self.mock_provider.trending_with_failover.side_effect = _fake_trending
        service = CatalogSeedService(
            provider=self.mock_provider,
            track_repo=self.mock_repo,
            checkpoint=self.checkpoint,
        )
        counts = service.seed_genres(
            genres=("Electronic", "Pop"),
            options=SeedOptions(per_genre=3, max_workers=2, dry_run=True),
        )
        self.assertEqual(counts, {"Electronic": 1, "Pop": 1})
        self.assertTrue(
            all(name.startswith("SeedWorker") for name in self.seen_threads)
        )
        self.mock_repo.upsert_catalog_tracks.assert_not_called()
        self.assertEqual(self.checkpoint.load_completed_genres(), set())

    def test_checkpoint_recovers_after_mid_run_failure_without_dups(
        self,
    ) -> None:
        """Simulated failure saves completed genres; resume finishes rest."""
        fail_rock = {"enabled": True}
        upserted_ids: list[str] = []

        def _flaky_trending(
            genre: str, _limit: int
        ) -> tuple[list[TrackEntity], str]:
            if genre == "Rock" and fail_rock["enabled"]:
                return [], "degraded"
            return [self._track_for(genre)], "audius"

        def _capture_upsert(tracks: list[TrackEntity]) -> list[TrackEntity]:
            for item in tracks:
                upserted_ids.append(item.provider_track_id)
            return tracks

        self.mock_provider.trending_with_failover.side_effect = _flaky_trending
        self.mock_repo.upsert_catalog_tracks.side_effect = _capture_upsert
        service = CatalogSeedService(
            provider=self.mock_provider,
            track_repo=self.mock_repo,
            checkpoint=self.checkpoint,
        )

        with self.assertRaises(ExternalProviderError):
            service.seed_genres(
                genres=("Electronic", "Rock", "Pop"),
                options=SeedOptions(per_genre=2, max_workers=1, resume=True),
            )
        self.assertEqual(
            self.checkpoint.load_completed_genres(), {"Electronic", "Pop"}
        )

        fail_rock["enabled"] = False
        resumed = service.seed_genres(
            genres=("Electronic", "Rock", "Pop"),
            options=SeedOptions(per_genre=2, max_workers=2, resume=True),
        )
        self.assertEqual(resumed, {"Rock": 1})
        self.assertEqual(
            self.checkpoint.load_completed_genres(),
            {"Electronic", "Pop", "Rock"},
        )
        self.assertEqual(
            sorted(upserted_ids), ["id_Electronic", "id_Pop", "id_Rock"]
        )

    def test_corrupted_checkpoint_count_raises_checkpoint_error(self) -> None:
        """Corrupted non-integer count raises CheckpointError cleanly."""
        self.cp_path.write_text(
            '{"completed": {"Rock": "corrupt"}}', encoding="utf-8"
        )
        with self.assertRaises(CheckpointError):
            self.checkpoint.load_completed_genres()


if __name__ == "__main__":
    unittest.main()
