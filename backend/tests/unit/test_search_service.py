"""Unit tests for SearchService cache-first merge and lazy caching."""

import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from backend.app.core.exceptions import ValidationError
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.core.provider_exceptions import DatabaseError
from backend.app.domain.fp_models import FilterSpec
from backend.app.repositories.query_utils import sanitize_filter
from backend.app.repositories.supabase_client import SupabaseClientFactory
from backend.app.repositories.track_repository import TrackRepository
from backend.app.services.resilient_provider import ResilientMusicProvider
from backend.app.services.search_service import SearchService
from backend.tests.unit.factories import make_track


class TestSearchService(unittest.TestCase):
    """Verify cache-first search, failover merge, and lazy caching."""

    def setUp(self) -> None:
        """Wire SearchService to fully mocked collaborators."""
        self.provider = MagicMock(spec=ResilientMusicProvider)
        self.repo = MagicMock(spec=TrackRepository)
        self.history = MagicMock()
        self.service = SearchService(
            self.provider, self.repo, self.history, app_name="test-app"
        )
        self.user = AuthenticatedUser(
            user_id=uuid4(), email="a@b.co", raw_jwt="caller.jwt"
        )
        self.cached = make_track("c1", "Rock", plays=10)
        self.live = make_track("l1", "Rock", plays=99)

    def test_cache_hit_skips_live_provider(self) -> None:
        """Enough cached rows avoid any external provider call."""
        self.repo.search_cached.return_value = [self.cached]
        tracks, used, degraded = self.service.search(
            self.user, FilterSpec(query="rock"), limit=1
        )
        self.assertEqual(
            (tracks, used, degraded), ([self.cached], "cache", False)
        )
        self.provider.search_with_failover.assert_not_called()
        self.repo.search_cached.assert_called_once_with(
            "rock", 1, raw_jwt="caller.jwt"
        )
        self.history.record_query.assert_called_once_with(
            "caller.jwt", self.user.user_id, "rock"
        )

    def test_live_merge_dedups_ranks_and_filters(self) -> None:
        """Live results merge with cache, dedup, filter, and rank."""
        dup = make_track("c1", "Rock", plays=1)
        pop = make_track("p1", "Pop", plays=500)
        self.repo.search_cached.return_value = [self.cached]
        self.provider.search_with_failover.return_value = (
            [dup, self.live, pop], "audius",
        )
        tracks, used, degraded = self.service.search(
            self.user, FilterSpec(query="rock", genre="Rock"), limit=5
        )
        self.assertEqual(tracks, [self.live, self.cached])
        self.assertEqual((used, degraded), ("audius", False))

    def test_all_providers_down_degrades_to_cache(self) -> None:
        """Provider outage returns cached rows flagged as degraded."""
        self.repo.search_cached.return_value = [self.cached]
        self.provider.search_with_failover.return_value = ([], "degraded")
        tracks, used, degraded = self.service.search(
            self.user, FilterSpec(query="rock"), limit=5
        )
        self.assertEqual(
            (tracks, used, degraded), ([self.cached], "cache", True)
        )

    def test_validation_and_history_failure_isolation(self) -> None:
        """Blank queries fail; history outages never break search."""
        with self.assertRaises(ValidationError):
            self.service.search(self.user, FilterSpec(query="   "))
        self.repo.search_cached.return_value = [self.cached]
        self.history.record_query.side_effect = DatabaseError("down")
        tracks, _, _ = self.service.search(
            self.user, FilterSpec(query="rock"), limit=1
        )
        self.assertEqual(tracks, [self.cached])

    def test_lazy_cache_canonicalizes_and_never_overwrites(self) -> None:
        """Audius stream URLs are rebuilt; upsert ignores duplicates."""
        tampered = make_track("x9")
        object.__setattr__(
            tampered, "stream_url", "https://creatornode.audius.co/evil.mp3"
        )
        self.repo.upsert_catalog_tracks.return_value = []
        saved = self.service.lazy_cache_track(tampered)
        self.assertEqual(
            saved.stream_url,
            "https://api.audius.co/v1/tracks/x9/stream?app_name=test-app",
        )
        (batch,), kwargs = self.repo.upsert_catalog_tracks.call_args
        self.assertEqual(batch, [saved])
        self.assertTrue(kwargs["ignore_duplicates"])

    def test_lazy_cache_rejects_non_entities(self) -> None:
        """Only validated TrackEntity objects may reach the admin upsert."""
        with self.assertRaises(ValidationError):
            self.service.lazy_cache_track({"title": "x"})  # type: ignore
        self.repo.upsert_catalog_tracks.assert_not_called()

    def test_lazy_cache_uses_admin_only_inside_repository(self) -> None:
        """Real repository forwards ignore_duplicates via admin client."""
        factory = MagicMock(spec=SupabaseClientFactory)
        admin = MagicMock()
        factory.for_catalog_admin.return_value = admin
        admin.table.return_value.upsert.return_value.execute.return_value = (
            MagicMock(data=[])
        )
        service = SearchService(
            self.provider, TrackRepository(factory), self.history
        )
        service.lazy_cache_track(make_track("z1"))
        kwargs = admin.table.return_value.upsert.call_args.kwargs
        self.assertIs(kwargs["ignore_duplicates"], True)
        factory.for_user.assert_not_called()

    def test_sanitize_filter_strips_postgrest_metacharacters(self) -> None:
        """Filter-injection characters never survive sanitization."""
        dirty = 'a,b(c)d%e*f\\g.h:i"j_k'
        self.assertEqual(sanitize_filter(dirty), "abcdefghijk")
        self.assertEqual(sanitize_filter("Hip-Hop/Rap"), "Hip-Hop/Rap")
        self.assertEqual(sanitize_filter("x" * 300, 80), "x" * 80)
        self.assertEqual(sanitize_filter(",()*%"), "")


if __name__ == "__main__":
    unittest.main()
