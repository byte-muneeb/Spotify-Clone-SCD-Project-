"""CatalogFacade: thin composition root for discovery use cases (Lab 3)."""

from backend.app.core.exceptions import NotFoundError
from backend.app.domain.fp_models import FilterSpec, HomeShelves, TrackMetrics
from backend.app.domain.fp_pipelines import (
    apply_filters,
    compute_metrics,
    dedup_tracks,
    rank_tracks,
)
from backend.app.domain.track_entity import TrackEntity
from backend.app.repositories.catalog_queries import CatalogQueryRepository
from backend.app.repositories.track_repository import TrackRepository
from backend.app.services.recommendation_service import RecommendationService
from backend.app.services.resilient_provider import ResilientMusicProvider

Tracks = tuple[TrackEntity, ...]
PageResult = tuple[Tracks, TrackMetrics]


class CatalogFacade:
    """Composes repositories, FP pipelines, and the recommender."""

    def __init__(
        self, track_repo: TrackRepository, query_repo: CatalogQueryRepository,
        recommender: RecommendationService,
        provider: ResilientMusicProvider | None = None,
    ) -> None:
        """Wire collaborators by composition (provider is optional)."""
        self._tracks, self._queries = track_repo, query_repo
        self._rec, self._provider = recommender, provider

    def _recommend(self, seeds: Tracks, pool: Tracks, limit: int) -> Tracks:
        """Rank unseen pool tracks by similarity to the seed tracks."""
        seen = set(seeds)
        fresh = tuple(t for t in pool if t not in seen)
        genres = tuple(t.meta.genre for t in seeds)
        artists = tuple(t.artist_name for t in seeds)
        return tuple(self._rec.rank_for_user(genres, artists, fresh, limit))

    def get_home_shelves(self, raw_jwt: str) -> HomeShelves:
        """Build Trending, Genres, Recently Played, and Recommended."""
        pool = dedup_tracks(self._tracks.list_trending(100, raw_jwt=raw_jwt))
        recent = dedup_tracks(self._queries.list_recently_played(raw_jwt))
        rec = self._recommend(recent, pool, 20) if recent else ()
        return HomeShelves(
            trending=pool[:20],
            genres=self._queries.list_distinct_genres(raw_jwt),
            recently_played=recent, recommended=rec,
        )

    def browse(
        self, spec: FilterSpec, limit: int, offset: int, raw_jwt: str
    ) -> tuple[Tracks, str]:
        """Browse a genre (optional mood); live fallback if cache is empty."""
        genre = spec.genre or ""
        cached = self._tracks.list_by_genre(
            genre, limit, offset, raw_jwt=raw_jwt
        )
        if cached or offset or self._provider is None:
            return apply_filters(cached, spec), "cache"
        live, source = self._provider.trending_with_failover(
            genre or "all", limit
        )
        return apply_filters(live, spec), source

    def _page(self, found: list[TrackEntity], what: str) -> PageResult:
        """Rank tracks, aggregate metrics, or raise NotFoundError."""
        tracks = rank_tracks(dedup_tracks(found))
        if not tracks:
            raise NotFoundError(f"{what} not found.")
        return tracks, compute_metrics(tracks)

    def get_artist_page(self, name: str, raw_jwt: str) -> PageResult:
        """Return an artist's ranked tracks plus aggregated metrics."""
        found = self._queries.list_by_artist(name, 100, raw_jwt)
        return self._page(found, "Artist")

    def get_album_page(self, album_id: str, raw_jwt: str) -> PageResult:
        """Return an album's ranked tracks plus aggregated metrics."""
        found = self._queries.list_by_album(album_id, 100, raw_jwt)
        return self._page(found, "Album")

    def similar_tracks(
        self, provider: str, provider_track_id: str, limit: int, raw_jwt: str
    ) -> Tracks:
        """Return tracks similar (genre/artist) to a cached seed track."""
        seed = self._queries.get_by_provider_id(
            provider, provider_track_id, raw_jwt
        )
        if seed is None:
            raise NotFoundError("Track not found.")
        by_genre = self._tracks.list_by_genre(
            seed.meta.genre, 100, 0, raw_jwt=raw_jwt
        )
        by_artist = self._queries.list_by_artist(seed.artist_name, 50, raw_jwt)
        return self._recommend(
            (seed,), dedup_tracks([*by_genre, *by_artist]), limit
        )
