# Sprint 3 Blueprint — Pure FP Pipelines, Multiprocessing Scorer, Search & Discovery

- **Linked Use Cases:** `UC-03`, `UC-04`, `UC-05`, `UC-06` (`FR-06`, `FR-07`, `FR-12`, `FR-13`, `FR-23`, `NFR-01`, `NFR-04`)
- **CSE-301 Labs Satisfied:** Lab 3 (Facade Composition), Lab 4 (Frozen Dataclasses, HOFs, Function Composition, Lazy Generators, `map`/`filter`/`reduce`), Lab 5 (`<= 100` lines, PEP8), Lab 7 (`multiprocessing` IPC), Lab 9 (TDD `unittest`).

---

## 1. Planned Backend Application Files (12 Files — All `<= 85` Lines)

| # | File Path | Single Responsibility | Classes / Functions & Signatures | Line Budget | TDD Test First | Labs |
| :-: | :--- | :--- | :--- | :---: | :--- | :--- |
| 1 | `backend/app/domain/fp_models.py` | Defines frozen immutable FP value objects for filters and track scoring. | `@dataclass(frozen=True) class FilterSpec`, `@dataclass(frozen=True) class ScoredTrack`, `@dataclass(frozen=True) class TrackMetrics` | `70` | `test_fp_pipelines.py` | Lab 4 |
| 2 | `backend/app/domain/fp_pipelines.py` | Provides pure side-effect-free filter, composition, deduplication, and lazy chunking functions. | `compose_predicates(...)`, `apply_filters(tracks, spec) -> tuple[TrackEntity, ...]`, `dedup_tracks(...)`, `iter_track_chunks(tracks, size)` | `85` | `test_fp_pipelines.py` | Lab 4 |
| 3 | `backend/app/domain/similarity_worker.py` | Implements picklable CPU-bound similarity scoring function for `multiprocessing`. | `score_candidate_batch(target_genres: tuple[str, ...], target_artists: tuple[str, ...], candidates: tuple[dict, ...]) -> list[tuple[str, float]]` | `75` | `test_similarity_mp.py` | Lab 4, 7 |
| 4 | `backend/app/services/recommendation_service.py` | Runs `multiprocessing.Pool` scoring to build Recommended For You shelf cleanly. | `class RecommendationService`: `rank_for_user(seed_genres, seed_artists, candidates, limit) -> list[TrackEntity]` | `80` | `test_similarity_mp.py` | Lab 7 |
| 5 | `backend/app/repositories/search_history_repo.py` | Manages RLS-scoped `search_history` queries, inserts, and deletions. | `class SearchHistoryRepository`: `list_recent(raw_jwt, limit)`, `record_query(raw_jwt, user_id, query)`, `delete_entry(...)`, `clear_all(...)` | `85` | `test_search_and_history.py` | Lab 3 |
| 6 | `backend/app/services/search_service.py` | Merges Supabase cache + live failover search, applies FP filters, and lazy-caches tracks. | `class SearchService`: `search(user, spec) -> tuple[list[TrackEntity], str, bool]`, `lazy_cache_track(track) -> TrackEntity` | `85` | `test_search_and_history.py` | Lab 3, 4, 6 |
| 7 | `backend/app/services/catalog_facade.py` | Composes repositories and `RecommendationService` for Home, Browse, Artist, and Album views. | `class CatalogFacade`: `get_home_shelves(user)`, `browse(genre, mood, limit, offset)`, `get_artist_page(name)`, `get_album_page(album_id)` | `85` | `test_discovery_facade.py` | Lab 3 |
| 8 | `backend/app/schemas/discovery.py` | Validates Search filters, Home shelves, Artist/Album responses, and Search History DTOs. | `class HomeShelvesDTO(StrictSchema)`, `class SearchResponseDTO(StrictSchema)`, `class SearchHistoryDTO(StrictSchema)`, `class ArtistPageDTO(StrictSchema)` | `80` | `test_discovery_facade.py` | Lab 5, 6 |
| 9 | `backend/app/routers/discovery.py` | Exposes `/discovery/home`, `/discovery/browse`, `/discovery/artists/{name}`, `/discovery/albums/{id}`. | `router = APIRouter(prefix="/discovery")`, 4 thin async route handlers | `85` | `test_discovery_router.py` | Lab 5 |
| 10 | `backend/app/routers/search.py` | Exposes `/search`, `/tracks/lazy-cache`, and `/search/history` CRUD endpoints. | `router = APIRouter()`, `search_tracks(...)`, `lazy_cache(...)`, `get_history()`, `delete_history_item()`, `clear_history()` | `85` | `test_discovery_router.py` | Lab 5, 6 |
| 11 | `backend/app/repositories/catalog_queries.py` | Isolates genre, mood, artist, and album read queries for `TrackRepository` parity. | `class CatalogQueryRepository`: `list_by_artist(...)`, `list_by_album(...)`, `list_distinct_genres(...)` | `80` | `test_discovery_facade.py` | Lab 3 |
| 12 | `backend/app/main.py` | Registers Sprint 3 discovery and search routers onto FastAPI app (`edit` existing). | `create_app()` updated with `discovery.router` & `search.router` | `75` | `test_discovery_router.py` | Lab 5 |

*(Note: 11 new files + 1 update to `main.py` = 12 files in Sprint 3, all `<= 85` lines.)*

---

## 2. TDD `unittest` Suites to Author FIRST (Red Phase — 6 Files)

| # | Test File Path | Assertions Covered |
| :-: | :--- | :--- |
| 1 | `backend/tests/unit/test_fp_pipelines.py` | Pure FP filters (genre/mood/provider/duration) never mutate inputs, `dedup_tracks` preserves order, `iter_track_chunks` yields lazily. |
| 2 | `backend/tests/unit/test_similarity_mp.py` | `score_candidate_batch` is picklable under Windows `spawn`, `RecommendationService` ranks matching genres/artists higher via `multiprocessing.Pool`. |
| 3 | `backend/tests/unit/test_search_and_history.py` | `SearchService` merges cached + live results, falls back to cache-only when both providers fail, validates URLs on `lazy_cache_track`. |
| 4 | `backend/tests/unit/test_discovery_facade.py` | `CatalogFacade` builds Home shelves (`Trending`, `Genres`, `Recently Played`, `Recommended`) and handles empty history cleanly. |
| 5 | `backend/tests/integration/test_discovery_router.py` | `/discovery/*` and `/search/*` validate query bounds (`extra="forbid"`), enforce rate limit on live search, and require verified JWT. |
| 6 | `backend/tests/integration/test_search_history_api.py` | Search history records query on search, deletes single item by ID, and clears all entries scoped to `AuthenticatedUser`. |
