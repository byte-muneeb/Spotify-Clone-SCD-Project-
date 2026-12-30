# UML Class Diagrams & Method Specifications (CSE-301 Lab 3)

## 1. Application Services, Facades & Repository Boundary

```mermaid
classDiagram
    class CatalogFacade {
        -_tracks: TrackRepository
        -_queries: CatalogQueryRepository
        -_rec: RecommendationService
        -_provider: ResilientMusicProvider | None
        +get_home_shelves(raw_jwt: str) HomeShelves
        +browse(spec: FilterSpec, limit: int, offset: int, raw_jwt: str) tuple
        +get_artist_page(name: str, raw_jwt: str) PageResult
        +get_album_page(album_id: str, raw_jwt: str) PageResult
        +similar_tracks(provider: str, provider_track_id: str, limit: int, raw_jwt: str) Tracks
    }

    class SearchService {
        -_provider: ResilientMusicProvider
        -_track_repo: TrackRepository
        -_history: SearchHistoryRepository
        +search(user: AuthenticatedUser, spec: FilterSpec, limit: int) tuple
        +lazy_cache_track(track: TrackEntity) TrackEntity
    }

    class PlaylistService {
        -_playlist_repo: PlaylistRepository
        -_undo_managers: dict~UUID, PlaylistUndoRedoADT~
        +create_playlist(user: AuthenticatedUser, data: PlaylistCreateDTO) PlaylistDTO
        +add_track(user: AuthenticatedUser, playlist_id: UUID, track_id: UUID) PlaylistDTO
        +reorder_tracks(user: AuthenticatedUser, playlist_id: UUID, from_idx: int, to_idx: int) PlaylistDTO
        +undo(user: AuthenticatedUser, playlist_id: UUID) PlaylistDTO
        +redo(user: AuthenticatedUser, playlist_id: UUID) PlaylistDTO
    }

    class PlayEventBuffer {
        -_lock: threading.Lock
        -_buffer: list~PlayEventRecord~
        -_executor: ThreadPoolExecutor
        -_history_repo: HistoryRepository
        +enqueue(event: PlayEventRecord) None
        +flush_now() int
        +shutdown() None
    }

    class SupabaseClientFactory {
        -_settings: Settings
        +for_anon() Client
        +for_user(raw_jwt: str) Client
        +for_catalog_admin() Client
    }

    class TrackRepository {
        -_factory: SupabaseClientFactory
        +list_trending(limit: int) list~TrackEntity~
        +search_cached(query: str, limit: int) list~TrackEntity~
        +upsert_catalog_tracks(tracks: list~TrackEntity~) list~TrackEntity~
    }

    class PlaylistRepository {
        -_factory: SupabaseClientFactory
        +create(raw_jwt: str, owner_id: UUID, data: PlaylistCreateDTO) PlaylistDTO
        +replace_track_order(raw_jwt: str, playlist_id: UUID, track_ids: list~UUID~) None
    }

    CatalogFacade *-- TrackRepository
    CatalogFacade *-- HistoryRepository
    CatalogFacade *-- RecommendationService
    SearchService *-- ResilientMusicProvider
    SearchService *-- TrackRepository
    SearchService *-- SearchHistoryRepository
    PlaylistService *-- PlaylistRepository
    PlaylistService *-- PlaylistUndoRedoADT
    PlayEventBuffer *-- HistoryRepository
    TrackRepository ..> SupabaseClientFactory
    PlaylistRepository ..> SupabaseClientFactory
```

---

## 2. Music Provider Abstraction & Fault-Tolerant Pipeline

```mermaid
classDiagram
    class MusicProvider {
        <<abstract>>
        +provider_name()* str
        +search_tracks(query: str, limit: int)* list~TrackEntity~
        +fetch_trending(genre: str, limit: int)* list~TrackEntity~
        +resolve_stream_url(provider_track_id: str)* str
    }

    class AudiusProvider {
        -_base_url: str
        -_app_name: str
        -_validator: UrlValidator
        +provider_name() str
        +search_tracks(query: str, limit: int) list~TrackEntity~
        +fetch_trending(genre: str, limit: int) list~TrackEntity~
        +resolve_stream_url(provider_track_id: str) str
    }

    class JamendoProvider {
        -_base_url: str
        -_client_id: str
        -_validator: UrlValidator
        +provider_name() str
        +search_tracks(query: str, limit: int) list~TrackEntity~
        +fetch_trending(genre: str, limit: int) list~TrackEntity~
        +resolve_stream_url(provider_track_id: str) str
    }

    class ResilientMusicProvider {
        -_primary: MusicProvider
        -_fallback: MusicProvider
        -_max_attempts: int
        -_backoff_sec: float
        +search_with_failover(query: str, limit: int) tuple~list~TrackEntity~, str~
        +trending_with_failover(genre: str, limit: int) tuple~list~TrackEntity~, str~
    }

    class TrackMeta {
        <<frozen dataclass>>
        +genre: str
        +mood: str
        +album_title: str
        +artist_id: str
        +album_id: str
        +artwork_url: str | None
        +play_count: int
    }

    class TrackEntity {
        <<frozen dataclass>>
        +provider: str
        +provider_track_id: str
        +title: str
        +artist_name: str
        +duration_ms: int
        +stream_url: str
        +meta: TrackMeta
        +__eq__(other: object) bool
        +__hash__() int
        +__lt__(other: object) bool
        +__str__() str
        +to_record() dict
        +from_record(row: dict) TrackEntity
    }

    class UrlValidator {
        -_allowed_hosts: tuple~str, ...~
        +validate_https_url(url: str) str
        +validate_artwork_url(url: str | None) str | None
    }

    class CatalogSeedService {
        -_provider: ResilientMusicProvider
        -_track_repo: TrackRepository | None
        -_checkpoint: SeedCheckpointProtocol
        -_lock: threading.Lock
        +seed_one_genre(genre: str, opts: SeedOptions) tuple~str, int~
        +seed_genres(genres: tuple~str, ...~, options: SeedOptions) dict~str, int~
    }

    class SeedCheckpointManager {
        -_path: Path
        -_lock: threading.Lock
        +load_completed_genres() set~str~
        +mark_genre_completed(genre: str, count: int) None
        +reset() None
    }

    MusicProvider <|-- AudiusProvider
    MusicProvider <|-- JamendoProvider
    ResilientMusicProvider *-- MusicProvider
    TrackEntity *-- TrackMeta
    CatalogSeedService *-- ResilientMusicProvider
    CatalogSeedService *-- SeedCheckpointManager
    AudiusProvider ..> UrlValidator
    JamendoProvider ..> UrlValidator
    AudiusProvider ..> TrackEntity
    JamendoProvider ..> TrackEntity
```

---

## 3. Domain ADTs & Pure Functional Pipeline

```mermaid
classDiagram
    class PlaybackQueueADT {
        -_items: list~TrackEntity~
        +__len__() int
        +__iter__() Iterator~TrackEntity~
        +enqueue(track: TrackEntity) None
        +enqueue_next(track: TrackEntity) None
        +dequeue() TrackEntity
        +remove_at(index: int) TrackEntity
        +peek_next() TrackEntity | None
        +clear() None
    }

    class PlaylistCommand {
        <<frozen dataclass>>
        +action: str
        +before_track_ids: tuple~UUID, ...~
        +after_track_ids: tuple~UUID, ...~
        +before_name: str
        +after_name: str
    }

    class PlaylistUndoRedoADT {
        -_undo_stack: list~PlaylistCommand~
        -_redo_stack: list~PlaylistCommand~
        -_max_depth: int
        +record(cmd: PlaylistCommand) None
        +can_undo() bool
        +can_redo() bool
        +undo() PlaylistCommand
        +redo() PlaylistCommand
    }

    class FilterSpec {
        <<frozen dataclass>>
        +query: str
        +genre: str | None
        +mood: str | None
        +provider: str | None
        +max_duration_ms: int | None
    }

    class TrackMetrics {
        <<frozen dataclass>>
        +total_plays: int
        +total_minutes: float
        +top_genres: tuple~tuple~str, int~, ...~
        +top_artists: tuple~tuple~str, int~, ...~
    }

    class SimilarityWorker {
        +score_batch(target_genres: tuple~str, ...~, candidates: tuple~dict, ...~) list~tuple~str, float~~
    }

    PlaylistUndoRedoADT *-- PlaylistCommand
    PlaybackQueueADT ..> TrackEntity
```

---

## 4. Jam Room State, Sync & RBAC Domain

```mermaid
classDiagram
    class JamRole {
        <<enumeration>>
        HOST
        CO_HOST
        LISTENER
    }

    class JamSyncSnapshot {
        <<frozen dataclass>>
        +room_id: UUID
        +room_code: str
        +current_track_id: UUID | None
        +is_playing: bool
        +position_sec: float
        +playback_updated_at: datetime
        +allow_guest_queue: bool
    }

    class JamRbacPolicy {
        +assert_can_control_playback(role: JamRole) None
        +assert_can_manage_roles(role: JamRole) None
        +assert_can_add_queue(role: JamRole, allow_guest_queue: bool) None
        +assert_can_remove_queue_item(role: JamRole, added_by: UUID, actor_id: UUID) None
    }

    class RoomCodeGenerator {
        -_alphabet: str
        +generate(length: int) str
    }

    class JamRoomService {
        -_jam_repo: JamRepository
        -_code_gen: RoomCodeGenerator
        +create_room(user: AuthenticatedUser, name: str) JamRoomDetailDTO
        +join_room(user: AuthenticatedUser, code: str) JamRoomDetailDTO
        +update_playback(user: AuthenticatedUser, code: str, cmd: JamPlaybackDTO) JamSyncSnapshot
        +handoff_host(user: AuthenticatedUser, code: str, target_user_id: UUID | None) None
    }

    class JamQueueService {
        -_jam_repo: JamRepository
        +add_item(user: AuthenticatedUser, code: str, track_id: UUID) list~JamQueueItemDTO~
        +toggle_vote(user: AuthenticatedUser, code: str, item_id: UUID) list~JamQueueItemDTO~
        +remove_item(user: AuthenticatedUser, code: str, item_id: UUID) None
    }

    JamRoomService *-- JamRepository
    JamRoomService *-- RoomCodeGenerator
    JamRoomService ..> JamRbacPolicy
    JamRoomService ..> JamSyncSnapshot
    JamQueueService *-- JamRepository
    JamQueueService ..> JamRbacPolicy
    JamRbacPolicy ..> JamRole
```

---

## 5. Custom Exception Hierarchy (`SpotifyAppError`)

```mermaid
classDiagram
    class Exception
    class SpotifyAppError {
        +status_code: int
        +error_code: str
        +message: str
    }
    class ValidationError
    class AuthenticationError
    class AuthorizationError
    class NotFoundError
    class RateLimitError
    class ExternalProviderError
    class ProviderTimeoutError
    class DatabaseError
    class CheckpointError
    class JamRoomError

    Exception <|-- SpotifyAppError
    SpotifyAppError <|-- ValidationError
    SpotifyAppError <|-- AuthenticationError
    SpotifyAppError <|-- AuthorizationError
    SpotifyAppError <|-- NotFoundError
    SpotifyAppError <|-- RateLimitError
    SpotifyAppError <|-- ExternalProviderError
    ExternalProviderError <|-- ProviderTimeoutError
    SpotifyAppError <|-- DatabaseError
    SpotifyAppError <|-- CheckpointError
    SpotifyAppError <|-- JamRoomError
```

---

## 6. Lab 3 Method Specification Table

| Class / Module | Method | Parameters (`Name: Type`) | Expected Format / Constraints | Return Type |
| :--- | :--- | :--- | :--- | :--- |
| `UrlValidator` | `validate_https_url` | `url: str` | Non-empty `https://` URL, allowlisted host, no private/loopback IP | `str` |
| `MusicProvider` | `search_tracks` | `query: str, limit: int` | `query` stripped `1..120` chars; `1 <= limit <= 50` | `list[TrackEntity]` |
| `ResilientMusicProvider` | `search_with_failover` | `query: str, limit: int` | Retries primary `3` times with backoff before secondary | `tuple[list[TrackEntity], str]` |
| `TrackEntity` | `__lt__` | `other: TrackEntity` | Compares `(play_count, title)` deterministically | `bool` |
| `FilterPipelines` | `apply_filters` | `tracks: Iterable[TrackEntity], spec: FilterSpec` | Pure, side-effect-free generator/tuple pipeline | `tuple[TrackEntity, ...]` |
| `SimilarityWorker` | `score_batch` | `target_genres: tuple[str, ...], candidates: tuple[dict, ...]` | Picklable primitives/tuples only for Windows `spawn` | `list[tuple[str, float]]` |
| `PlaybackQueueADT` | `enqueue` / `enqueue_next` | `track: TrackEntity` | Valid `TrackEntity`; FIFO tail append vs immediate next | `None` |
| `PlaybackQueueADT` | `dequeue` | `(none)` | Raises `ValidationError` if queue is empty | `TrackEntity` |
| `PlaylistUndoRedoADT` | `record` | `cmd: PlaylistCommand` | Frozen command snapshot; clears redo stack | `None` |
| `PlaylistUndoRedoADT` | `undo` / `redo` | `(none)` | Raises `ValidationError` if target stack is empty | `PlaylistCommand` |
| `PlayEventBuffer` | `enqueue` | `event: PlayEventRecord` | Thread-safe append guarded by `threading.Lock` | `None` |
| `JamRbacPolicy` | `assert_can_control_playback` | `role: JamRole` | Allows `HOST` or `CO_HOST`; raises `AuthorizationError` else | `None` |
| `RoomCodeGenerator` | `generate` | `length: int = 8` | Uses `secrets.choice` over unambiguous `[A-Z2-9]` | `str` |
