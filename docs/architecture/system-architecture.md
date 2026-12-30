# System Architecture — Spotify Web Clone & Live Synchronized Jam Room

## 1. Layered System Overview

```mermaid
flowchart TB
    subgraph Client["Frontend (React 19 + TypeScript + Vite)"]
        UI["Pages and UI Components"]
        Stores["Zustand Stores (Auth, Player, Queue, Jam)"]
        Audio["Dual-Audio Engine (Preload Slot A/B)"]
        SupaJS["Supabase JS SDK (Auth PKCE + Realtime)"]
        UI --> Stores
        Stores --> Audio
        UI --> SupaJS
    end

    subgraph API["Backend (FastAPI - Strict Unidirectional Layers)"]
        MW["Security Headers + CORS + Rate Limiter"]
        JWT["JWT Verifier Dependency (get_current_user)"]
        Routers["Routers (Thin HTTP Controllers)"]
        Services["Services (Composition, Concurrency, Fault Tolerance)"]
        Domain["Domain (OOP ABCs, Entities, Pure FP, ADTs, Jam RBAC)"]
        Repos["Repositories (User-JWT Scoped & Service-Role Isolated)"]
        MW --> JWT --> Routers --> Services
        Services --> Domain
        Services --> Repos
    end

    subgraph Data["Supabase & External Audio Providers"]
        SupaPG["Supabase PostgreSQL (12 Tables + RLS)"]
        SupaRT["Supabase Realtime (Broadcast + Presence)"]
        Audius["Audius REST API v1 (Primary)"]
        Jamendo["Jamendo API v3.0 (Failover)"]
    end

    UI -->|"HTTPS REST + Bearer JWT"| MW
    SupaJS <-->|"PKCE Auth + WS Broadcast/Presence"| SupaRT
    Repos -->|"User JWT (anon key + RLS)"| SupaPG
    Repos -->|"Catalog Upsert Only (service_role)"| SupaPG
    Services -->|"3x Retry + SSRF Validator"| Audius
    Services -->|"Automatic Failover"| Jamendo
```

---

## 2. Performance & Caching Strategy
1. **Instant Home & Browse (`< 100ms`):** `tools/seed_catalog.py` pre-populates multi-genre tracks into Supabase `tracks` using concurrent genre workers and checkpoint recovery. Home/Browse endpoints query indexed Postgres columns directly without waiting on external APIs.
2. **Live Search with Lazy Caching:** `SearchService` queries Supabase cache and `ResilientMusicProvider` (`Audius` -> `Jamendo`), merges/deduplicates via `TrackEntity`, filters with pure FP pipelines, and persists external tracks into `tracks` only when a user plays, likes, or adds them to a playlist/Jam Queue.
3. **Zero-Lag Track Transitions:** Frontend `useAudioEngine` manages two `<audio>` elements (active + standby) and preloads `queue.peek_next()` during the last 10 seconds of playback so skips begin in `< 150ms`.
4. **Non-Blocking Play History:** `PlayEventBuffer` accepts play events behind a `threading.Lock` and flushes batches asynchronously via a named `ThreadPoolExecutor`.

---

## 3. Jam Room Synchronization Protocol

```mermaid
sequenceDiagram
    participant H as "Jam Host (Browser)"
    participant API as "FastAPI JamRouter / Service"
    participant DB as "Supabase Postgres (jam_rooms)"
    participant RT as "Supabase Realtime Broadcast"
    participant L as "Listener (Browser)"

    H->>API: "POST /jam/{code}/playback (play/seek/switch)"
    API->>API: "Verify JWT + JamRbacPolicy (host/co_host)"
    API->>DB: "Persist JamSyncSnapshot + playback_updated_at"
    API-->>H: "200 OK (Snapshot)"
    H->>RT: "Broadcast sync_state {track_id, pos, is_playing, server_ts}"
    RT-->>L: "Deliver sync_state"
    L->>L: "Compute expected = pos + (now - server_ts)"
    alt "|expected - local_pos| > 0.4s"
        L->>L: "Seek local <audio> to expected"
    else "|drift| <= 0.4s"
        L->>L: "Ignore micro-drift (no stutter)"
    end
    Note over L,API: "Late Joiner calls GET /jam/{code} -> syncs immediately from DB snapshot"
```

---

## 4. CSE-301 Lab Traceability Matrix (Labs 1–10)

| Lab | Concept / Invariant | Concrete Implementation in This Repository | Blueprint |
| :--- | :--- | :--- | :--- |
| **Lab 1** | Requirements & Traceability | `UC-01`–`UC-14`, `US-01`–`US-22` (Given/When/Then), `FR-01`–`FR-29`, `NFR-01`–`NFR-10`, Error Table, `UAT #1`–`#5` in `docs/requirements/requirements-v1.0.md`. | Phase 1 |
| **Lab 2** | Project Planning & Risks | 6-sprint milestone table, Mermaid Gantt chart, and 10-risk register (`R-01`–`R-10`) in `docs/planning/`. | Phase 1 |
| **Lab 3** | OOP Design & Repository Isolation | `MusicProvider(ABC)`, `AudiusProvider`, `JamendoProvider`, `CatalogFacade` (composition), `TrackEntity` (`__eq__`, `__lt__`, `__str__`), isolated `repositories/`, Mermaid UMLs in `docs/architecture/uml-class-diagrams.md`, `tools/seed_catalog.py`. | Sprint 2, 3 |
| **Lab 4** | Functional Programming | Frozen dataclasses (`TrackMetrics`, `FilterSpec`, `ScoredTrack`), higher-order filters/sorters (`map`, `filter`, `functools.reduce`, function composition), lazy chunk generator in `backend/app/domain/fp_pipelines.py` & `stats_calculator.py`. | Sprint 3, 4 |
| **Lab 5** | Static Analysis & 100-Line Cap | Every source file `<= 100` lines (`<= 85` planned), PEP8 `<= 79` chars, `flake8`, `pylint >= 9.0`, `mypy --strict`, `bandit` `0` Med/High; reports in `docs/reports/static-analysis/`. | All Sprints |
| **Lab 6** | Fault Tolerance & Recovery | `SpotifyAppError` hierarchy (`core/exceptions.py`), `ResilientMusicProvider` (3x bounded retry + backoff + Audius->Jamendo->cache failover), `SeedCheckpointManager` (`tools/seed_checkpoint.py`) resuming without duplicates. | Sprint 1, 2 |
| **Lab 7** | Concurrency & Parallelism | Named `ThreadPoolExecutor` + `threading.Lock` in `PlayEventBuffer` (`services/play_event_buffer.py`) & concurrent genre seeding; `multiprocessing` pool in `domain/similarity_worker.py` + `services/recommendation_service.py`. | Sprint 2, 3, 4 |
| **Lab 8** | Abstract Data Types (ADTs) | `PlaybackQueueADT` (`domain/playback_queue_adt.py`) and Two-Stack `PlaylistUndoRedoADT` (`domain/undo_redo_adt.py`) with documented Creator, Producer, Observer, and Mutator operations. | Sprint 4 |
| **Lab 9** | TDD (`unittest`) | Red-Green-Refactor `unittest.TestCase` suites in `backend/tests/unit/` and `backend/tests/integration/` written prior to every production module. | Sprints 1–4, 6 |
| **Lab 10** | GUI, Bonus Feature & Artifacts | Spotify Web UI + Live Synchronized Jam Room (`frontend/src/`), loading/empty/error states, destructive modals, Playwright screenshots (`docs/reports/screenshots/`), `docs/prompt-log.md`. | Sprint 5, 6 |

---

## 5. Planned Environment Variables Contract (Sprint 1 Addition)
During Sprint 1, `.env.example` will be expanded to include:
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`
- `AUDIUS_APP_NAME` (e.g., `cse301-spotify-clone`)
- `JAMENDO_CLIENT_ID` (optional; graceful degradation if unset)
- `CORS_ALLOWED_ORIGINS` (comma-separated explicit origins, e.g., `http://localhost:5173`)
- `RATE_LIMIT_PER_MINUTE` (default `120`)
- `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL`
