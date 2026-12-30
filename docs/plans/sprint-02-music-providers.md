# Sprint 2 Blueprint — Music Provider Abstraction, Failover, SSRF & Concurrent Seeder

- **Linked Use Cases:** `UC-03`, `UC-04`, `UC-05` (`FR-05`, `FR-08`–`FR-11`, `NFR-03`, `NFR-04`)
- **CSE-301 Labs Satisfied:** Lab 3 (`abc.ABC`, Inheritance, Polymorphism, Dunder Operators, Composition, Synthetic/Seed Generator in `tools/`), Lab 5 (`<= 100` lines, PEP8 `<= 79`), Lab 6 (3x Bounded Retries, Failover, Checkpoint & Recovery), Lab 7 (`ThreadPoolExecutor` + `threading.Lock`), Lab 9 (TDD `unittest`).

---

## 1. Planned Backend & Tools Files (12 App Files + 2 Tools Scripts — All `<= 85` Lines)

| # | File Path | Single Responsibility | Classes / Functions & Signatures | Line Budget | TDD Test First | Labs |
| :-: | :--- | :--- | :--- | :---: | :--- | :--- |
| 1 | `backend/app/domain/__init__.py` | Marks pure domain entities, abstractions, FP, and ADTs package. | Package docstring only. | `5` | `test_track_entity.py` | Lab 3 |
| 2 | `backend/app/domain/track_entity.py` | Encapsulates canonical track domain entity with dunder comparison operators. | `class TrackEntity`: private `_` fields, validated properties, `__eq__`, `__lt__`, `__hash__`, `__str__`, `to_record()` | `85` | `test_track_entity.py` | Lab 3 |
| 3 | `backend/app/domain/music_provider.py` | Defines abstract `MusicProvider` contract for polymorphic audio providers. | `class MusicProvider(ABC)`: `@abstractmethod provider_name`, `search_tracks(...)`, `fetch_trending(...)`, `resolve_stream_url(...)` | `65` | `test_audius_provider.py` | Lab 3 |
| 4 | `backend/app/services/__init__.py` | Marks business orchestration services package. | Package docstring only. | `5` | `test_resilient_provider.py` | Lab 5 |
| 5 | `backend/app/services/audius_provider.py` | Implements `MusicProvider` for Audius REST API v1 with SSRF URL checks. | `class AudiusProvider(MusicProvider)`: `_client`, `_validator`, `search_tracks(...)`, `fetch_trending(...)`, `resolve_stream_url(...)` | `85` | `test_audius_provider.py` | Lab 3, 6 |
| 6 | `backend/app/services/jamendo_provider.py` | Implements `MusicProvider` for Jamendo v3 with graceful unset-key degradation. | `class JamendoProvider(MusicProvider)`: `_client_id`, `_validator`, `search_tracks(...)`, `fetch_trending(...)`, `resolve_stream_url(...)` | `85` | `test_jamendo_provider.py` | Lab 3, 6 |
| 7 | `backend/app/services/resilient_provider.py` | Wraps primary & fallback providers with 3x bounded retry, backoff, and failover. | `class ResilientMusicProvider`: `search_with_failover(query, limit) -> tuple[list[TrackEntity], str]`, `trending_with_failover(...)` | `85` | `test_resilient_provider.py` | Lab 3, 6 |
| 8 | `backend/app/repositories/track_repository.py` | Persists and queries cached tracks in Supabase (`service_role` upsert only). | `class TrackRepository`: `list_trending(limit)`, `list_by_genre(genre, limit, offset)`, `search_cached(query, limit)`, `upsert_catalog_tracks(tracks)` | `85` | `test_track_repository.py` | Lab 3, 6 |
| 9 | `backend/app/schemas/track.py` | Defines strict Pydantic v2 DTOs for Track responses and catalog payloads. | `class TrackDTO(StrictSchema)`, `class TrackListDTO(StrictSchema)` | `65` | `test_track_entity.py` | Lab 5, 6 |
| 10 | `backend/app/services/seed_service.py` | Orchestrates concurrent multi-genre fetching using named `ThreadPoolExecutor`. | `class CatalogSeedService`: `seed_genres(genres: tuple[str, ...], per_genre: int) -> dict[str, int]` | `85` | `test_seed_checkpoint.py` | Lab 7 |
| 11 | `backend/app/core/retry_helper.py` | Reusable bounded-retry helper catching timeout, HTTP, and JSON decode errors. | `def execute_with_retry(fn: Callable[[], T], attempts: int, backoff_sec: float) -> T` | `65` | `test_resilient_provider.py` | Lab 6 |
| 12 | `backend/app/domain/provider_mapper.py` | Maps raw Audius/Jamendo JSON dicts into validated `TrackEntity` instances. | `def map_audius_track(raw: dict, app_name: str, validator: UrlValidator) -> TrackEntity | None`, `map_jamendo_track(...)` | `85` | `test_audius_provider.py` | Lab 3, 6 |
| 13 | `tools/seed_checkpoint.py` | Manages JSON checkpoint file for Lab 6 Checkpoint & Recovery seeding. | `class SeedCheckpointManager`: `load_completed_genres() -> set[str]`, `mark_genre_completed(genre, count) -> None`, `reset() -> None` | `75` | `test_seed_checkpoint.py` | Lab 6 |
| 14 | `tools/seed_catalog.py` | CLI entry point seeding initial Spotify genres idempotently into Supabase. | `def run_seed(resume: bool, per_genre: int) -> None`, `main()` | `80` | `test_seed_checkpoint.py` | Lab 3, 6, 7 |

---

## 2. TDD `unittest` Suites to Author FIRST (Red Phase — 6 Files)

| # | Test File Path | Assertions Covered |
| :-: | :--- | :--- |
| 1 | `backend/tests/unit/test_track_entity.py` | Encapsulation property validation, `__eq__` deduplication by `(provider, provider_track_id)`, `__lt__` deterministic sort, `__str__`. |
| 2 | `backend/tests/unit/test_audius_provider.py` | Maps Audius payload to `TrackEntity`, builds canonical stream URL, drops invalid/non-HTTPS artwork URLs cleanly. |
| 3 | `backend/tests/unit/test_jamendo_provider.py` | Gracefully returns `[]` + logs warning when `JAMENDO_CLIENT_ID` is empty; maps valid Jamendo `mp32` payloads cleanly. |
| 4 | `backend/tests/unit/test_resilient_provider.py` | Retries 3x with backoff on `TimeoutException`/`HTTPStatusError`, fails over to `JamendoProvider`, raises `ExternalProviderError` if both fail. |
| 5 | `backend/tests/unit/test_seed_checkpoint.py` | Interrupted seed resumes skipping already-completed genres without duplicating tracks; thread-safe lock protects checkpoint writes. |
| 6 | `backend/tests/integration/test_track_repository.py` | `TrackRepository.upsert_catalog_tracks` enforces SSRF validation, uses `for_catalog_admin()`, and handles empty batches cleanly. |
