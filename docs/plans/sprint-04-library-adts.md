# Sprint 4 Blueprint — Domain ADTs, Playlists, Library, Threaded Play Buffer & Stats

- **Linked Use Cases:** `UC-07`, `UC-08`, `UC-09`, `UC-10`, `UC-11`, `UC-12` (`FR-16`–`FR-22`, `NFR-04`)
- **CSE-301 Labs Satisfied:** Lab 3 (Repository Isolation), Lab 4 (Pure FP Stats via `functools.reduce`), Lab 5 (`<= 100` lines, PEP8), Lab 6 (Validation), Lab 7 (`threading.Lock` + named `ThreadPoolExecutor`), Lab 8 (Explicit ADTs with Creator/Producer/Observer/Mutator docstrings), Lab 9 (TDD `unittest`).

---

## 1. Planned Backend Application Files (14 Files — All `<= 85` Lines)

| # | File Path | Single Responsibility | Classes / Functions & Signatures | Line Budget | TDD Test First | Labs |
| :-: | :--- | :--- | :--- | :---: | :--- | :--- |
| 1 | `backend/app/domain/playback_queue_adt.py` | Implements FIFO `PlaybackQueueADT` hiding internal list representation. | `class PlaybackQueueADT`: Creator (`__init__`), Producers (`snapshot`), Observers (`__len__`, `__iter__`, `peek_next`), Mutators (`enqueue`, `enqueue_next`, `dequeue`, `remove_at`, `clear`) | `85` | `test_playback_queue_adt.py` | Lab 8 |
| 2 | `backend/app/domain/undo_redo_adt.py` | Implements Two-Stack `PlaylistUndoRedoADT` with `PlaylistCommand` snapshots. | `@dataclass(frozen=True) class PlaylistCommand`, `class PlaylistUndoRedoADT`: `record(cmd)`, `can_undo()`, `can_redo()`, `undo()`, `redo()` | `85` | `test_undo_redo_adt.py` | Lab 4, 8 |
| 3 | `backend/app/domain/stats_calculator.py` | Computes `TrackMetrics` from play history via pure FP `reduce`/comprehensions. | `def compute_listening_stats(rows: Iterable[dict]) -> TrackMetrics` | `75` | `test_stats_and_buffer.py` | Lab 4 |
| 4 | `backend/app/repositories/playlist_repository.py` | Executes RLS-scoped CRUD and contiguous track ordering for `playlists`/`playlist_tracks`. | `class PlaylistRepository`: `list_mine`, `get_with_tracks`, `create`, `update_meta`, `delete`, `replace_track_order` | `85` | `test_playlist_service.py` | Lab 3 |
| 5 | `backend/app/repositories/library_repository.py` | Manages RLS-scoped `liked_tracks` and `followed_artists` persistence. | `class LibraryRepository`: `list_liked`, `like_track`, `unlike_track`, `list_followed`, `follow_artist`, `unfollow_artist` | `85` | `test_library_api.py` | Lab 3 |
| 6 | `backend/app/repositories/history_repository.py` | Persists and queries RLS-scoped `play_history` and track play counts. | `class HistoryRepository`: `insert_batch(raw_jwt, rows)`, `list_recent(raw_jwt, limit)`, `fetch_user_stats_rows(raw_jwt, user_id)` | `80` | `test_stats_and_buffer.py` | Lab 3 |
| 7 | `backend/app/services/playlist_service.py` | Orchestrates playlist CRUD, reordering, and per-playlist `PlaylistUndoRedoADT` stacks. | `class PlaylistService`: `create`, `update`, `delete`, `add_track`, `remove_track`, `reorder`, `undo`, `redo` | `85` | `test_playlist_service.py` | Lab 3, 8 |
| 8 | `backend/app/services/library_service.py` | Orchestrates track likes, artist follows, and lazy-caching external tracks on save. | `class LibraryService`: `toggle_like(...)`, `list_likes(...)`, `toggle_follow(...)`, `list_follows(...)` | `80` | `test_library_api.py` | Lab 3, 6 |
| 9 | `backend/app/services/play_event_buffer.py` | Buffers play events with `threading.Lock` and flushes via named `ThreadPoolExecutor`. | `class PlayEventBuffer`: `enqueue(event)`, `flush_now() -> int`, `shutdown()` | `85` | `test_stats_and_buffer.py` | Lab 7 |
| 10 | `backend/app/schemas/library.py` | Validates playlists, track reorder, likes, follows, play events, and stats DTOs. | `PlaylistCreateDTO`, `PlaylistUpdateDTO`, `PlaylistReorderDTO`, `PlayEventDTO`, `ListeningStatsDTO` | `85` | `test_playlist_service.py` | Lab 5, 6 |
| 11 | `backend/app/routers/playlists.py` | Exposes `/playlists` CRUD, track add/remove/reorder, and `/undo` / `/redo` endpoints. | `router = APIRouter(prefix="/playlists")`, 8 thin handlers | `85` | `test_library_api.py` | Lab 5, 8 |
| 12 | `backend/app/routers/library.py` | Exposes `/library/likes`, `/library/follows`, `/history/play`, `/history/recent`, `/stats`. | `router = APIRouter()`, 6 thin handlers | `85` | `test_library_api.py` | Lab 5, 7 |
| 13 | `backend/app/core/dependencies.py` | Adds singleton/shared providers for `PlayEventBuffer` and `PlaylistService` (`edit`). | `get_play_event_buffer()`, `get_playlist_service()`, `get_library_service()` | `85` | `test_library_api.py` | Lab 3 |
| 14 | `backend/app/main.py` | Registers `playlists.router`, `library.router`, and shutdown hook for `PlayEventBuffer` (`edit`). | `create_app()` + `lifespan` flushing buffer on shutdown | `85` | `test_library_api.py` | Lab 5, 7 |

---

## 2. TDD `unittest` Suites to Author FIRST (Red Phase — 6 Files)

| # | Test File Path | Assertions Covered |
| :-: | :--- | :--- |
| 1 | `backend/tests/unit/test_playback_queue_adt.py` | FIFO `enqueue`/`dequeue`, `enqueue_next` head insertion, `remove_at` bounds, `clear`, empty `dequeue` raises `ValidationError`, `__len__`/`__iter__`. |
| 2 | `backend/tests/unit/test_undo_redo_adt.py` | Two-stack `record` clears redo, `undo` restores prior order/name, `redo` reapplies, empty `undo`/`redo` raises `ValidationError`, depth bound. |
| 3 | `backend/tests/unit/test_stats_and_buffer.py` | Pure FP `compute_listening_stats` totals & top genres/artists; concurrent `PlayEventBuffer` enqueue + flush loses 0 events under 10 threads. |
| 4 | `backend/tests/unit/test_playlist_service.py` | Reordering maintains contiguous `0..N-1` indices; `undo`/`redo` calls `replace_track_order`; non-owner mutation rejected. |
| 5 | `backend/tests/integration/test_library_api.py` | `/playlists`, `/playlists/{id}/undo`, `/library/likes`, `/history/play`, and `/stats` enforce JWT and return strict DTOs. |
| 6 | `backend/tests/integration/test_rls_isolation.py` | Verifies user-JWT forwarding isolates private playlists, likes, follows, and play history between User A and User B. |
