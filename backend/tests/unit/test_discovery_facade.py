"""Unit tests for CatalogFacade composition (Lab 3 + Lab 4)."""

import unittest
from unittest.mock import MagicMock

from backend.app.core.exceptions import NotFoundError
from backend.app.domain.fp_models import FilterSpec
from backend.app.repositories.catalog_queries import CatalogQueryRepository
from backend.app.repositories.track_repository import TrackRepository
from backend.app.services.catalog_facade import CatalogFacade
from backend.app.services.recommendation_service import RecommendationService
from backend.app.services.resilient_provider import ResilientMusicProvider
from backend.tests.unit.factories import make_track


class TestCatalogFacade(unittest.TestCase):
    """Verify home shelves, browse, artist/album pages, and similarity."""

    def setUp(self) -> None:
        """Compose the facade over mocked repositories and provider."""
        self.tracks = MagicMock(spec=TrackRepository)
        self.queries = MagicMock(spec=CatalogQueryRepository)
        self.provider = MagicMock(spec=ResilientMusicProvider)
        self.facade = CatalogFacade(
            self.tracks, self.queries, RecommendationService(), self.provider
        )
        self.rock1 = make_track("r1", "Rock", artist="Band", plays=9,
                                album_id="al1")
        self.rock2 = make_track("r2", "Rock", artist="Other", plays=5,
                                album_id="al1")
        self.pop = make_track("p1", "Pop", artist="Star", plays=50)

    def test_home_shelves_build_all_four_shelves(self) -> None:
        """Trending, genres, recent, and recommended shelves populate."""
        self.tracks.list_trending.return_value = [
            self.pop, self.rock1, self.rock2
        ]
        self.queries.list_recently_played.return_value = [self.rock1]
        self.queries.list_distinct_genres.return_value = ("Pop", "Rock")
        shelves = self.facade.get_home_shelves("jwt")
        self.assertEqual(shelves.trending, (self.pop, self.rock1, self.rock2))
        self.assertEqual(shelves.genres, ("Pop", "Rock"))
        self.assertEqual(shelves.recently_played, (self.rock1,))
        self.assertEqual(shelves.recommended, (self.rock2,))

    def test_home_shelves_handle_empty_history(self) -> None:
        """No listening history yields empty recent and recommended."""
        self.tracks.list_trending.return_value = [self.pop]
        self.queries.list_recently_played.return_value = []
        self.queries.list_distinct_genres.return_value = ()
        shelves = self.facade.get_home_shelves("jwt")
        self.assertEqual(shelves.recently_played, ())
        self.assertEqual(shelves.recommended, ())
        self.assertEqual(shelves.trending, (self.pop,))

    def test_browse_filters_mood_and_falls_back_to_live(self) -> None:
        """Mood filters apply; empty cache falls back to live trending."""
        self.tracks.list_by_genre.return_value = [self.rock1, self.rock2]
        spec = FilterSpec(genre="Rock", mood="Chill")
        got, source = self.facade.browse(spec, 20, 0, "jwt")
        self.assertEqual((got, source), ((self.rock1, self.rock2), "cache"))
        self.tracks.list_by_genre.return_value = []
        self.provider.trending_with_failover.return_value = (
            [self.pop], "jamendo",
        )
        got, source = self.facade.browse(spec, 20, 0, "jwt")
        self.assertEqual(source, "jamendo")
        self.provider.trending_with_failover.return_value = ([], "degraded")
        self.assertEqual(
            self.facade.browse(spec, 20, 0, "jwt"), ((), "degraded")
        )

    def test_artist_and_album_pages_aggregate_metrics(self) -> None:
        """Pages rank tracks and reduce plays/minutes; unknown is 404."""
        self.queries.list_by_artist.return_value = [self.rock2, self.rock1]
        tracks, metrics = self.facade.get_artist_page("Band", "jwt")
        self.assertEqual(tracks, (self.rock1, self.rock2))
        self.assertEqual(metrics.total_plays, 14)
        self.assertEqual(metrics.total_minutes, 6.0)
        self.queries.list_by_album.return_value = [self.rock1]
        album, _ = self.facade.get_album_page("al1", "jwt")
        self.assertEqual(album, (self.rock1,))
        self.queries.list_by_artist.return_value = []
        with self.assertRaises(NotFoundError):
            self.facade.get_artist_page("Nobody", "jwt")
        self.queries.list_by_album.return_value = []
        with self.assertRaises(NotFoundError):
            self.facade.get_album_page("none", "jwt")

    def test_similar_tracks_exclude_seed_and_prefer_genre(self) -> None:
        """Similar tracks share genre/artist and never include the seed."""
        self.queries.get_by_provider_id.return_value = self.rock1
        self.tracks.list_by_genre.return_value = [
            self.rock1, self.rock2, self.pop
        ]
        self.queries.list_by_artist.return_value = [self.rock1]
        got = self.facade.similar_tracks("audius", "r1", 5, "jwt")
        self.assertEqual(got, (self.rock2,))
        self.queries.get_by_provider_id.return_value = None
        with self.assertRaises(NotFoundError):
            self.facade.similar_tracks("audius", "zz", 5, "jwt")


if __name__ == "__main__":
    unittest.main()
