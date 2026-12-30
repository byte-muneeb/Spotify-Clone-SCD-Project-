"""Unit tests for TrackRepository RLS read isolation and admin upserts."""

import unittest
from unittest.mock import MagicMock

from backend.app.core.exceptions import ValidationError
from backend.app.domain.track_entity import TrackEntity, TrackMeta
from backend.app.repositories.supabase_client import SupabaseClientFactory
from backend.app.repositories.track_repository import TrackRepository


class TestTrackRepository(unittest.TestCase):
    """Verify catalog upsert isolation, deduplication, and read access."""

    def setUp(self) -> None:
        """Build TrackRepository backed by mocked SupabaseClientFactory."""
        self.factory = MagicMock(spec=SupabaseClientFactory)
        self.admin_client = MagicMock()
        self.user_client = MagicMock()
        self.anon_client = MagicMock()
        self.factory.for_catalog_admin.return_value = self.admin_client
        self.factory.for_user.return_value = self.user_client
        self.factory.for_anon.return_value = self.anon_client
        self.repo = TrackRepository(factory=self.factory)
        self.track = TrackEntity(
            provider="audius",
            provider_track_id="tr10",
            title="Neon Night",
            artist_name="Synth",
            duration_ms=185000,
            stream_url="https://api.audius.co/v1/tracks/tr10/stream",
            meta=TrackMeta(genre="Electronic", play_count=900),
        )

    def test_upsert_uses_admin_client_dedups_and_uses_on_conflict(
        self,
    ) -> None:
        """Batch upsert deduplicates tracks and isolates for_catalog_admin."""
        self.assertEqual(self.repo.upsert_catalog_tracks([]), [])
        self.factory.for_catalog_admin.assert_not_called()

        track_02 = TrackEntity(
            provider="audius",
            provider_track_id="tr02",
            title="Aurora",
            artist_name="Synth",
            duration_ms=170000,
            stream_url="https://api.audius.co/v1/tracks/tr02/stream",
        )
        returned = [track_02.to_record(), self.track.to_record()]
        (
            self.admin_client.table.return_value.upsert.return_value
            .execute.return_value
        ) = MagicMock(data=returned)

        saved = self.repo.upsert_catalog_tracks(
            [self.track, self.track, track_02]
        )
        self.assertEqual(len(saved), 2)
        self.factory.for_catalog_admin.assert_called_once()
        self.factory.for_user.assert_not_called()
        upsert_call = self.admin_client.table.return_value.upsert.call_args
        self.assertEqual(
            [r["provider_track_id"] for r in upsert_call.args[0]],
            ["tr02", "tr10"],
        )
        self.assertEqual(
            upsert_call.kwargs["on_conflict"], "provider,provider_track_id"
        )

    def test_upsert_rejects_unallowlisted_stream_url(self) -> None:
        """SSRF validation rejects non-allowlisted stream URLs before write."""
        bad_track = TrackEntity(
            provider="audius",
            provider_track_id="bad1",
            title="Bad",
            artist_name="Evil",
            duration_ms=120000,
            stream_url="https://evil.example.com/track.mp3",
        )
        with self.assertRaises(ValidationError):
            self.repo.upsert_catalog_tracks([bad_track])
        self.factory.for_catalog_admin.assert_not_called()

    def test_read_queries_use_user_or_anon_never_service_role(self) -> None:
        """list_trending and search_cached forward user JWT or anon client."""
        row = self.track.to_record()
        (
            self.user_client.table.return_value.select.return_value
            .order.return_value.limit.return_value.execute.return_value
        ) = MagicMock(data=[row])
        (
            self.anon_client.table.return_value.select.return_value
            .or_.return_value.order.return_value.limit.return_value
            .execute.return_value
        ) = MagicMock(data=[row])

        trending = self.repo.list_trending(limit=5, raw_jwt="caller.jwt")
        searched = self.repo.search_cached(query="Neon,();", limit=5)
        self.assertEqual(len(trending), 1)
        self.assertEqual(len(searched), 1)
        self.factory.for_user.assert_called_once_with("caller.jwt")
        self.factory.for_anon.assert_called_once()
        self.factory.for_catalog_admin.assert_not_called()


if __name__ == "__main__":
    unittest.main()
