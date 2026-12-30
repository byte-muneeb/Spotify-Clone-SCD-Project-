# Software Requirements Specification — Spotify Web Clone & Live Synchronized Jam Room

| Metadata Field | Value |
| :--- | :--- |
| **Project Name** | Spotify Web Clone + Live Synchronized Jam Room |
| **Document Version** | `1.0` |
| **Date** | `2026-12-16` |
| **Author** | Muneeb Ahmed Siddiqui |
| **Student ID** | `24SP-030-SE` |
| **Course** | CSE-301 Software Construction and Development (Fall 2026) |
| **Status** | Baseline Drafted — Awaiting Phase 1 Approval |

## Version History

| Version | Date | Author | Summary of Changes |
| :--- | :--- | :--- | :--- |
| `0.1` | `2026-12-16` | Muneeb Ahmed Siddiqui | Phase 0 workspace setup and orchestration contract established (`AGENTS.md`, `.agents/`). |
| `1.0` | `2026-12-16` | Muneeb Ahmed Siddiqui | Complete Lab 1 Requirements Specification locking in Audius/Jamendo streaming, Spotify Web parity, security controls, and Live Synchronized Jam Room bonus feature. |

---

## 1. Project Plan

### 1.1 Description & Purpose
This project delivers a production-grade **Spotify Web Clone** paired with a **Live Synchronized Jam Room** bonus feature for CSE-301 Software Construction and Development (Fall 2026). The application provides full-length legal music streaming without manual MP3 downloads by integrating the **Audius REST API v1** (primary) and **Jamendo API v3.0** (automatic fallback), backed by a pre-seeded and lazily cached **Supabase PostgreSQL** catalog for sub-100ms Home and Browse loads. Users authenticate via Supabase Auth (PKCE + JWT), curate playlists with deterministic Undo/Redo history, manage a persistent FIFO playback queue with dual-`<audio>` next-track preloading, and host or join synchronized multi-user listening rooms over Supabase Realtime.

### 1.2 Scope

#### In-Scope (v1.0)
- **Authentication & Account (`UC-01`, `UC-02`):** Sign Up, Sign In, Sign Out, PKCE JWT session persistence, Profile & Avatar settings, failed-login lockout (5 failures -> 15-minute cooldown), and API rate limiting.
- **Home & Discovery (`UC-03`, `UC-04`):** Personalized Home shelves (Trending, Genres/Moods, Recently Played, Recommended For You), Browse Categories, Artist Page, and Album/Collection Page.
- **Multi-Provider Search & History (`UC-05`, `UC-06`):** Debounced instant search across Supabase cache + live Audius/Jamendo APIs, filtering by Genre, Mood, Duration, and Provider, lazy-caching into Supabase on play/like/add, and Search History (view, re-run, delete item, clear all).
- **Persistent Audio Player & FIFO Queue (`UC-07`, `UC-08`):** Play/Pause, Next/Previous, scrubbable seek bar, volume/mute, Shuffle, Repeat (`off`/`all`/`one`), FIFO Playback Queue drawer (add, play next, remove, clear), dual-`<audio>` next-track preloading, and keyboard shortcuts (`Space`, `ArrowLeft`/`ArrowRight`, `ArrowUp`/`ArrowDown`, `M`).
- **Your Library & Stats (`UC-09`, `UC-10`, `UC-11`, `UC-12`):** Liked Songs, Playlists CRUD (create, edit metadata, delete with confirmation, public/private toggle), track reordering, Two-Stack ADT Playlist Undo/Redo, Followed Artists, Recently Played History, and Personal Listening Stats.
- **Bonus Feature — Live Synchronized Jam Room (`UC-13`, `UC-14`):** Cryptographically random 8-character room code and shareable URL, Host / Co-Host / Listener RBAC, Supabase Realtime Broadcast drift-compensated Play/Pause/Seek/Track-Switch (resync triggered only when `|drift| > 0.4s`), Realtime Presence participant roster, collaborative queue (host-configurable guest-add toggle + track upvote ranking), Host Handoff on disconnect, live emoji reactions, and Postgres server snapshot for instant late-joiner synchronization.

#### Post-v1 (Future Backlog)
- Offline PWA audio caching for flaky mobile connections.
- Natural-language mood-prompt playlist generation.
- Real-time multi-editor collaborative playlists outside Jam Rooms.
- Lossless FLAC / adaptive bitrate HLS transcoding.

#### Out-of-Scope & Rationale
- **User-uploaded copyrighted MP3 files:** Excluded to avoid DMCA/copyright liability and Supabase Storage free-tier exhaustion.
- **Native iOS/Android mobile apps:** Web-first responsive React + TypeScript target satisfies CSE-301 scope cleanly.
- **Paid subscriptions / Stripe billing:** Excluded due to zero-cost academic project constraint.
- **Peer-to-peer WebRTC audio streaming:** Excluded because relaying audio streams peer-to-peer introduces NAT traversal failures and bandwidth amplification compared to synchronized metadata + CDN streaming.

### 1.3 Methodology & 6-Sprint Milestone Plan
Development follows a **6-Sprint TDD Feature Pipeline** (`docs/plans/sprint-01` through `sprint-06`) enforcing Red-Green-Refactor `unittest` cycles, `<= 100` lines/file (`<= 85` planned), PEP8 `<= 79` chars/line, static analysis (`flake8`, `pylint >= 9.0`, `mypy`, `bandit`), and chronological prompt logging in `docs/prompt-log.md`.

| Sprint | Focus Area | Linked Use Cases | Key Exit Criteria |
| :--- | :--- | :--- | :--- |
| **Sprint 1** | Foundation, Security Middleware, JWT Auth, Exceptions, DB Factory, Schema Migration | `UC-01`, `UC-02` | Schema + RLS live on Supabase; JWT/lockout/rate-limit tests & quality gate pass. |
| **Sprint 2** | Music Provider ABC, Audius/Jamendo Failover, SSRF Validator, Track Repo, Concurrent Seeder | `UC-03`, `UC-04`, `UC-05` | 3x retry + failover + checkpointed `tools/seed_catalog.py` tests & gate pass. |
| **Sprint 3** | Pure FP Pipelines, Multiprocessing Scorer, Live Search + Lazy Cache, Discovery Routers | `UC-03`, `UC-04`, `UC-05`, `UC-06` | Home/Browse/Search/History endpoints + FP/MP tests & gate pass. |
| **Sprint 4** | Domain ADTs (`PlaybackQueueADT`, `PlaylistUndoRedoADT`), Playlists, Library, Threaded `PlayEventBuffer`, Stats | `UC-07`, `UC-08`, `UC-09`, `UC-10`, `UC-11`, `UC-12` | ADT invariants, Undo/Redo, PlayEventBuffer thread-safety tests & gate pass. |
| **Sprint 5** | Full Spotify Web React + TypeScript UI & Dual-`<audio>` Engine | `UC-01`–`UC-12` | All 9 Spotify screens + loading/empty/error states + `tsc` & `eslint` pass. |
| **Sprint 6** | Bonus: Live Synchronized Jam Room (Backend RBAC + Frontend Realtime + Playwright E2E) | `UC-13`, `UC-14` | Multi-client sync (`|drift| <= 0.4s`), RBAC, E2E tests, & Lab 10 screenshots pass. |

---

## 2. Project Description

### 2.1 Stakeholder Scenarios
1. **Listener:** Signs in, browses fast pre-seeded Home shelves, searches live Audius/Jamendo catalogs, manages a FIFO queue, likes tracks, follows artists, and inspects listening stats.
2. **Playlist Creator:** Creates public or private playlists, adds/removes/reorders tracks, and undoes or redoes accidental edits cleanly via the Two-Stack ADT.
3. **Jam Room Host:** Generates an 8-character Jam Room code, controls playback state, promotes/demotes Co-Hosts, kicks disruptive users, toggles guest queue permissions, or passes Host ownership before leaving.
4. **Jam Room Participant (Co-Host / Listener):** Joins via code or link, stays automatically synchronized within `0.4s` of the host, views live Presence participants, adds/upvotes queue tracks (when permitted), and sends live emoji reactions.
5. **System Admin / Instructor (CSE-301 Evaluator):** Inspects Lab 1–10 deliverables, Mermaid UML diagrams, `unittest` suites, unmodified static analysis reports (`docs/reports/static-analysis/`), Playwright screenshots (`docs/reports/screenshots/`), and prompt log (`docs/prompt-log.md`).

### 2.2 Measurable Goals & Objectives

| Goal ID | Objective | Measurable Target |
| :--- | :--- | :--- |
| **G1** | Fast Catalog & Zero-Lag Playback | Cached Home/Browse API P95 `< 100ms`; next-track skip start `< 150ms` via dual-`<audio>` preloading. |
| **G2** | Resilient Multi-Provider Streaming | `>= 99%` search/stream resolution via 3x bounded retry + Audius -> Jamendo -> Supabase cache fallback. |
| **G3** | Tight Jam Room Synchronization | Cross-client drift corrected whenever `|drift| > 0.4s`; late joiners sync from Postgres snapshot in `< 1.5s`. |
| **G4** | Defense-in-Depth Security | 100% of tables RLS-enabled; 100% of external URLs SSRF-allowlisted; `0` Bandit Medium/High findings. |
| **G5** | Maintainable Modular Codebase | 100% of source files `<= 100` lines; PEP8 `<= 79` chars; Pylint `>= 9.0/10`; Mypy `0` errors. |
| **G6** | Complete CSE-301 Traceability | 100% of features traced `UC -> US -> FR -> Plan -> TDD Test -> Static Analysis Report -> Prompt Log`. |

### 2.3 Constraints & Mitigations

| Constraint | Impact | Mitigation |
| :--- | :--- | :--- |
| Hard `100`-line limit per app file (`<= 85` planned) | Prevents monolithic routers, services, or React pages | Split into single-purpose modules, hooks, stores, and presentational subcomponents; enforce via `check_limits.py` and ESLint `max-lines`. |
| Strict PEP8 `<= 79` chars/line + Google docstrings | Increases vertical line count in Python | Account for wraps in `<= 85`-line sprint budgets and extract small helper functions early. |
| Zero-cost free tiers (Supabase, Audius, Jamendo) | Storage, connection, and external rate limits | Batch play events (`PlayEventBuffer`), cap search/history queries, use Broadcast (ephemeral) for frequent sync ticks + Postgres for snapshots. |
| Windows PowerShell development environment | Path separators and `multiprocessing` spawn semantics | Use `pathlib.Path` everywhere, top-level picklable worker functions, and pure ASCII console output in scripts. |
| Two-Tier LLM Quota (`pro` vs `flash`) | Limited Pro quota | Reserve `pro` for design/audits/escalation; route TDD & implementation to `flash`; run local `quality-gate` (`0` tokens) first. |

---

## 3. Project Requirements

### 3.1 Use Case Catalogue

| UC ID | Use Case Name | Primary Actor | Goal | Linked Stories | MoSCoW |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `UC-01` | User Auth & Session Persistence | Listener | Register, sign in, sign out, and persist verified JWT sessions with lockout protection | `US-01`, `US-02` | Must |
| `UC-02` | Profile & Avatar Management | Listener | View and update display name and allowlisted avatar URL | `US-03` | Should |
| `UC-03` | Personalized Home Shelves | Listener | View Trending, Genre/Mood, Recently Played, and Recommended shelves in `< 100ms` | `US-04`, `US-05` | Must |
| `UC-04` | Browse Categories, Artist & Album Views | Listener | Explore curated genres, artist discographies, and album/collection tracklists | `US-06`, `US-07` | Must |
| `UC-05` | Multi-Provider Search & Filtering | Listener | Search Supabase + Audius/Jamendo with debounce, filters, and lazy DB caching | `US-08`, `US-09` | Must |
| `UC-06` | Search History Management | Listener | View, re-execute, remove single entry, or clear search history | `US-10` | Should |
| `UC-07` | Persistent Audio Player & Shortcuts | Listener | Stream audio seamlessly with dual-`<audio>` preload, scrub, volume, shuffle/repeat, hotkeys | `US-11`, `US-12` | Must |
| `UC-08` | FIFO Playback Queue Management | Listener | Enqueue, play next, dequeue, reorder/view, and clear upcoming tracks | `US-13` | Must |
| `UC-09` | Liked Songs & Followed Artists | Listener | Like/unlike tracks and follow/unfollow artists with optimistic persisted state | `US-14` | Must |
| `UC-10` | Playlist CRUD & Track Reordering | Playlist Creator | Create, edit, delete (with confirm), toggle visibility, and reorder playlist tracks | `US-15`, `US-16` | Must |
| `UC-11` | Playlist Undo & Redo (Two-Stack ADT) | Playlist Creator | Revert or reapply playlist add/remove/reorder/rename actions deterministically | `US-17` | Must |
| `UC-12` | Recently Played & Listening Stats | Listener | Track play history asynchronously and inspect top genres, minutes, and top artists | `US-18` | Should |
| `UC-13` | Jam Room Lifecycle, RBAC & Host Handoff | Jam Room Host / Participant | Create/join 8-char room, manage Host/Co-Host/Listener roles, and hand off host safely | `US-19`, `US-20` | Must (Bonus) |
| `UC-14` | Synchronized Playback, Voting & Reactions | Jam Room Host / Participant | Sync playback within `0.4s`, vote on collaborative queue tracks, and send emoji reactions | `US-21`, `US-22` | Must (Bonus) |

### 3.2 User Stories & Given / When / Then Acceptance Criteria

- **US-01 (`UC-01` — Sign Up & Sign In):**
  *As a Listener, I want to register and sign in with email and password so my playlists, likes, and history persist across sessions.*
  - **Given** a valid email and password (`>= 8` chars), **When** the user submits Sign Up or Sign In, **Then** Supabase Auth issues a PKCE session JWT and the API returns `200 OK` with profile data.
- **US-02 (`UC-01` — Brute-Force Lockout):**
  *As a System Owner, I want repeated failed login attempts locked temporarily so accounts are protected from credential stuffing.*
  - **Given** 5 consecutive failed sign-in attempts for an email+IP pair, **When** a 6th attempt arrives within 15 minutes, **Then** the API rejects it with `429 Too Many Requests` and a clear remaining cooldown message.
- **US-03 (`UC-02` — Profile Update):**
  *As a Listener, I want to update my display name and avatar URL so my identity displays cleanly in playlists and Jam Rooms.*
  - **Given** an authenticated user submitting a display name (`2–50` chars) and an `https://` allowlisted avatar URL, **When** `PATCH /api/v1/profile` is called, **Then** the profile updates in Postgres and rejects non-allowlisted URLs with `422`.
- **US-04 (`UC-03` — Fast Home Shelves):**
  *As a Listener, I want the Home page to render Trending, Genres, and Recently Played shelves almost instantly.*
  - **Given** a seeded `tracks` catalog in Supabase, **When** the user opens Home, **Then** `GET /api/v1/discovery/home` responds in `< 100ms` (cached) with distinct shelf sections.
- **US-05 (`UC-03` — Personalized Recommendations):**
  *As a Listener, I want a Recommended For You shelf tailored to my played and liked genres.*
  - **Given** a user with listening/like history, **When** recommendations are requested, **Then** the multiprocessing similarity scorer ranks candidate tracks without blocking the event loop.
- **US-06 (`UC-04` — Browse Categories):**
  *As a Listener, I want to browse tracks by genre or mood category.*
  - **Given** a selected genre slug (e.g., `electronic`), **When** `GET /api/v1/discovery/browse?genre=electronic` is called, **Then** paginated matching tracks render with loading and empty states.
- **US-07 (`UC-04` — Artist & Album Pages):**
  *As a Listener, I want dedicated Artist and Album pages so I can play full collections.*
  - **Given** an artist or album identifier, **When** the user navigates to `/artist/:name` or `/album/:id`, **Then** tracklists, total duration, and Play All / Follow controls load cleanly.
- **US-08 (`UC-05` — Multi-Provider Debounced Search & Failover):**
  *As a Listener, I want live search across Audius and Jamendo so I can find tracks even if one provider fails.*
  - **Given** a search query debounced at `300ms`, **When** Audius times out or returns `5xx` across 3 retries, **Then** `ResilientMusicProvider` automatically fails over to Jamendo (or cached tracks) and returns normalized `Track` results.
- **US-09 (`UC-05` — Lazy Caching & SSRF Check):**
  *As a Listener, I want searched tracks I play, like, or add to a playlist saved to the catalog.*
  - **Given** an external track with validated `https://` stream and artwork URLs, **When** the user plays, likes, or adds it, **Then** the backend upserts it into `tracks` using `service_role` after SSRF validation.
- **US-10 (`UC-06` — Search History):**
  *As a Listener, I want to see, re-run, or clear my past searches.*
  - **Given** authenticated search queries, **When** the user opens Search, **Then** the most recent queries appear and can be clicked to re-run, deleted individually, or cleared completely.
- **US-11 (`UC-07` — Persistent Dual-Audio Playback):**
  *As a Listener, I want smooth gap-minimized playback that continues while navigating pages.*
  - **Given** an active track playing on `<audio>` slot A and a queued next track, **When** playback reaches the final 10 seconds, **Then** `<audio>` slot B preloads the next stream URL so skipping starts in `< 150ms`.
- **US-12 (`UC-07` — Keyboard Shortcuts & Repeat/Shuffle):**
  *As a Listener, I want keyboard shortcuts and Shuffle/Repeat modes for effortless control.*
  - **Given** focus is outside text inputs, **When** the user presses `Space`, `ArrowLeft`, `ArrowRight`, or `M`, **Then** playback toggles, seeks `-5s`/`+5s`, or mutes audio cleanly.
- **US-13 (`UC-08` — FIFO Playback Queue):**
  *As a Listener, I want a persistent FIFO queue drawer so I can control what plays next.*
  - **Given** an active queue, **When** the user clicks Add to Queue, Play Next, Remove, or Clear, **Then** `PlaybackQueueADT` preserves FIFO order for appended tracks and places Play Next immediately after the current track.
- **US-14 (`UC-09` — Liked Songs & Followed Artists):**
  *As a Listener, I want to save favorite tracks and follow artists.*
  - **Given** an authenticated user, **When** clicking Like on a track or Follow on an artist, **Then** the state persists via RLS-protected endpoints and reflects immediately in Your Library.
- **US-15 (`UC-10` — Playlist CRUD & Visibility):**
  *As a Playlist Creator, I want to create, rename, toggle public/private, and delete playlists safely.*
  - **Given** an owned playlist, **When** the user clicks Delete, **Then** a confirmation modal appears before deleting; when toggled private, non-owners receive `403`/`404`.
- **US-16 (`UC-10` — Track Reordering):**
  *As a Playlist Creator, I want to reorder tracks inside my playlist.*
  - **Given** a playlist with `>= 2` tracks, **When** moving track `i` to position `j`, **Then** positions re-index contiguously (`0..N-1`) without duplicates or gaps.
- **US-17 (`UC-11` — Playlist Undo & Redo):**
  *As a Playlist Creator, I want to undo and redo playlist edits so mistakes are painless.*
  - **Given** a sequence of add, remove, reorder, or rename mutations, **When** Undo is clicked, **Then** `PlaylistUndoRedoADT` pops the undo stack, restores prior state, and pushes the inverse onto the redo stack (cleared upon any new mutation).
- **US-18 (`UC-12` — Async Play History & Listening Stats):**
  *As a Listener, I want my listening activity logged without slowing playback so I can view top genres and minutes.*
  - **Given** a track played for `>= 15s` or completed, **When** the event is submitted, **Then** `PlayEventBuffer` batches it in a thread-safe queue and flushes via background `ThreadPoolExecutor` to `play_history`.
- **US-19 (`UC-13` — Create & Join Jam Room):**
  *As a Jam Room Host, I want to create a room with an 8-character code and shareable link.*
  - **Given** an authenticated user, **When** clicking Create Jam Room, **Then** the backend generates a cryptographically random 8-char code (`secrets.choice`), assigns `host` role, and opens `/jam/:code`.
- **US-20 (`UC-13` — Jam RBAC & Host Handoff):**
  *As a Jam Room Host, I want to promote Co-Hosts, kick disruptive listeners, and transfer ownership when leaving.*
  - **Given** a room with active participants, **When** the Host promotes a listener or transfers host role, **Then** the backend enforces `host`-only authorization and updates `jam_participants`; if the Host disconnects abruptly, the longest-tenured Co-Host (or Participant) inherits Host.
- **US-21 (`UC-14` — Drift-Compensated Sync & Late Joiners):**
  *As a Jam Room Participant, I want playback to stay synced with the Host without micro-stutters.*
  - **Given** a Realtime Broadcast or initial Postgres snapshot `{track_id, is_playing, position_sec, updated_at}`, **When** `|expected_position - local_position| > 0.4s`, **Then** the client seeks to `expected_position`; otherwise it avoids jarring seeks.
- **US-22 (`UC-14` — Collaborative Queue, Voting & Reactions):**
  *As a Jam Room Participant, I want to add/upvote tracks and send live emoji reactions.*
  - **Given** a room where guest queue additions are enabled (or user is Host/Co-Host), **When** a track is upvoted or an emoji reaction is sent, **Then** the queue re-sorts by net votes + FIFO tie-breaker and emojis float across connected screens.

### 3.3 Functional Requirements Traceability

| FR ID | Requirement Description | Linked UC |
| :--- | :--- | :--- |
| `FR-01` | System shall support email/password Sign Up, Sign In, Sign Out, and session refresh via Supabase Auth PKCE. | `UC-01` |
| `FR-02` | Backend shall verify Supabase JWT signature, `exp`, `aud`, and `iss` on every protected route and derive `user_id` exclusively from the verified token. | `UC-01` |
| `FR-03` | System shall enforce sliding-window rate limits and 15-minute lockout after 5 consecutive failed logins per email+IP. | `UC-01` |
| `FR-04` | Authenticated users shall read and update their `profiles` record (`display_name`, allowlisted `avatar_url`). | `UC-02` |
| `FR-05` | System shall seed initial multi-genre catalog tracks idempotently via `tools/seed_catalog.py` with checkpoint recovery. | `UC-03`, `UC-04` |
| `FR-06` | Home endpoint shall serve Trending, Genre/Mood, Recently Played, and Recommended For You shelves from Supabase cache. | `UC-03` |
| `FR-07` | Discovery endpoints shall serve Browse by genre, Artist tracklists, and Album/Collection views with pagination. | `UC-04` |
| `FR-08` | `MusicProvider` ABC shall define a uniform contract implemented by `AudiusProvider` (primary) and `JamendoProvider` (fallback). | `UC-05` |
| `FR-09` | `ResilientMusicProvider` shall execute up to 3 bounded retries with backoff per provider and fail over automatically on network/timeout/HTTP errors. | `UC-05` |
| `FR-10` | `JamendoProvider` shall degrade gracefully with a warning log when `JAMENDO_CLIENT_ID` is unset. | `UC-05` |
| `FR-11` | All external stream and artwork URLs shall pass SSRF allowlist validation (`https://`, allowed hosts, no private/loopback IPs) before persistence or response. | `UC-05`, `UC-02` |
| `FR-12` | Search shall merge Supabase cache and live provider results, apply pure FP filters (genre, mood, duration, provider), and lazy-cache tracks on play/like/add. | `UC-05` |
| `FR-13` | System shall record user search queries and provide list, single-delete, and clear-all endpoints. | `UC-06` |
| `FR-14` | Player store and dual-`<audio>` hook shall support play/pause, next/prev, scrub seek, volume/mute, shuffle, repeat (`off`/`all`/`one`), and preload next track. | `UC-07` |
| `FR-15` | Player UI shall handle global keyboard shortcuts (`Space`, `ArrowLeft`/`ArrowRight`, `ArrowUp`/`ArrowDown`, `M`) when not typing in inputs. | `UC-07` |
| `FR-16` | `PlaybackQueueADT` shall enforce FIFO queue semantics with explicit `enqueue`, `enqueue_next`, `dequeue`, `remove`, `clear`, and `peek_next` operations. | `UC-08` |
| `FR-17` | Authenticated users shall toggle Like on tracks and Follow on artists, persisted under RLS. | `UC-09` |
| `FR-18` | Authenticated users shall create, read, update (name, description, `is_public`), and delete playlists (UI requires confirmation). | `UC-10` |
| `FR-19` | Playlist creators shall add, remove, and reorder tracks maintaining contiguous 0-based `position` indices. | `UC-10` |
| `FR-20` | `PlaylistUndoRedoADT` shall maintain bounded undo/redo command stacks per active playlist session and clear redo on new mutations. | `UC-11` |
| `FR-21` | `PlayEventBuffer` shall buffer play events thread-safely (`threading.Lock`) and flush asynchronously via named `ThreadPoolExecutor` workers. | `UC-12` |
| `FR-22` | Stats service shall compute total listening minutes, top genres, top artists, and track counts using pure FP reductions over `play_history`. | `UC-12` |
| `FR-23` | Similarity recommendation service shall score candidate tracks using `multiprocessing` worker pools on CPU-bound feature vectors. | `UC-03` |
| `FR-24` | Users shall create Jam Rooms with a unique cryptographically random 8-character code and join active rooms via code or URL. | `UC-13` |
| `FR-25` | Jam Room RBAC (`host`, `co_host`, `listener`) shall be enforced server-side for playback control, kicking, promotion/demotion, and queue moderation. | `UC-13`, `UC-14` |
| `FR-26` | Host disconnect or explicit leave shall support clean Host Handoff to a designated or longest-tenured Co-Host/Listener. | `UC-13` |
| `FR-27` | Playback mutations (`play`, `pause`, `seek`, `switch_track`) shall persist a server snapshot in `jam_rooms` and emit Realtime Broadcast events. | `UC-14` |
| `FR-28` | Client sync hook shall compute server-time-adjusted position and seek only when `|drift| > 0.4s`, plus sync late joiners immediately from the Postgres snapshot. | `UC-14` |
| `FR-29` | Jam Room participants shall view live Realtime Presence members, add/upvote tracks in the collaborative queue (respecting `allow_guest_queue`), and send persisted/broadcast emoji reactions. | `UC-14` |

### 3.4 Error Handling Table

| Situation | What User Sees | What System Does |
| :--- | :--- | :--- |
| Invalid email/password on Sign In | Inline alert: "Invalid email or password." | Returns `401 Unauthorized`; increments `LoginLockoutTracker` failure count without leaking whether email exists. |
| 5 consecutive failed logins | Alert: "Too many failed attempts. Try again in X minutes." | Returns `429 Too Many Requests` with `Retry-After` header; logs redacted security event. |
| Missing, tampered, or expired JWT | Redirect to `/auth` with "Session expired, please sign in again." | `jwt_verifier.py` rejects signature/`exp`/`aud`/`iss` check with `401`; clears client token. |
| Audius API timeout or `5xx` error | Seamless results (no crash); subtle badge if fallback used | `ResilientMusicProvider` retries 3x with exponential backoff, fails over to `JamendoProvider`, logs warning. |
| Both Audius and Jamendo unreachable | Banner: "Live providers unavailable — showing cached catalog." | Falls back to Supabase `tracks` cache and sets degraded provider metadata flag. |
| `JAMENDO_CLIENT_ID` not configured | Normal Home/Audius experience; Jamendo filter disabled/empty | `JamendoProvider` logs one startup warning and returns `[]` cleanly instead of raising. |
| External URL fails SSRF allowlist | Track skipped / "Invalid media URL rejected." | `url_validator.py` blocks non-`https`, private IPs, and non-allowlisted hosts (`422` on user input, drop+log on provider payload). |
| Playlist not found or private to another user | Friendly 404/access state with "Back to Library" button | RLS + service ownership check returns `404`/`403`; zero metadata leaked. |
| Undo or Redo requested on empty stack | Undo/Redo button disabled; tooltip "Nothing to undo/redo" | `PlaylistUndoRedoADT` returns `409`/`400` (`ValidationError`) if forced via API. |
| Invalid or closed Jam Room 8-char code | Inline error: "Jam Room not found or has ended." | `JamRoomService` returns `404 NotFoundError` (`room_code` format validated first via Pydantic). |
| Listener attempts Host-only action (seek/kick/promote) | Disabled controls in UI; toast "Host or Co-Host permission required." | `JamRbacPolicy` rejects action at FastAPI router/service with `403 Forbidden` before DB mutation. |
| Jam Room WebSocket drops or Host disconnects abruptly | "Reconnecting to Jam Room..." banner; seamless Host Handoff notice | Supabase Realtime auto-reconnects and re-fetches Postgres snapshot; Presence leave triggers Host Handoff RPC/service. |
| API rate limit exceeded (`429`) | Non-blocking toast: "Slow down — please wait a moment." | Sliding-window `RateLimiter` returns `429` with `Retry-After`; client backs off automatically. |

### 3.5 System & Non-Functional Requirements

| NFR ID | Category | Requirement | Verification Method |
| :--- | :--- | :--- | :--- |
| `NFR-01` | Performance | Cached Home/Browse API P95 latency `< 100ms`; dual-`<audio>` skip `< 150ms`. | Timed FastAPI test client + browser Performance timing check. |
| `NFR-02` | Security | 100% RLS coverage on all 12 tables, verified JWT on protected routes, SSRF allowlist, strict CORS & security headers. | `bandit` (`0` Med/High), `unittest` security suites, RLS cross-user tests. |
| `NFR-03` | Fault Tolerance | Bounded 3-attempt retries with backoff; checkpointed seeding resumes without duplicate rows. | `unittest` mock timeout/failover & interrupted-seed recovery tests. |
| `NFR-04` | Concurrency | Thread-safe I/O event flushing (`threading.Lock` + `ThreadPoolExecutor`); CPU-bound similarity via `multiprocessing`. | Concurrent stress `unittest` validating zero lost/corrupted events. |
| `NFR-05` | Maintainability | Every source file `<= 100` lines (`<= 85` planned); PEP8 `<= 79` chars; Pylint `>= 9.0/10`; Mypy `0` errors; strict TS (`no any`). | `python .agents/skills/quality-gate/scripts/run_quality_gate.py`. |
| `NFR-06` | Usability & A11y | Explicit loading skeletons, empty states, error+retry states on all views; destructive confirmations; WCAG AA contrast (`>= 4.5:1`). | React component checks + Playwright visual/DOM verification. |
| `NFR-07` | Realtime Sync | Jam Room drift resync threshold `0.4s`; late joiner initial snapshot load `< 1.5s`. | Two-client Jam Room E2E test + clock-drift `unittest` suite. |
| `NFR-08` | Privacy / Logging | Zero tokens, passwords, or keys printed in logs (`RedactingFormatter`). | `unittest` asserting log output redacts Bearer/JWT/secrets. |
| `NFR-09` | Portability | Runs cleanly on Windows 10/11 PowerShell and modern Chromium/Firefox/Edge browsers. | Executed on local Windows workstation + Playwright Chromium. |
| `NFR-10` | Cost | Operates completely within `$0` free tiers (Supabase Free, Audius open API, Jamendo free dev tier). | Architectural review of external APIs and resource caps. |

### 3.6 UI Screen Inventory & Interaction Rules

| Screen / Route | Loading State | Empty State | Error State | Destructive Confirmations |
| :--- | :--- | :--- | :--- | :--- |
| `/auth` (`AuthPage`) | Spinner on submit button | N/A | Inline auth/lockout alert | None |
| `/` (`HomePage`) | 4 shelf skeleton rows | "Catalog warming up" CTA | Error banner + Retry button | None |
| `/browse` (`BrowsePage`) | Genre grid & track skeletons | "No tracks in this genre yet" | Error banner + Retry button | None |
| `/artist/:name` (`ArtistPage`) | Header + row skeletons | "No tracks found for artist" | Error banner + Retry button | None |
| `/album/:id` (`AlbumPage`) | Artwork + tracklist skeleton | "Album has no tracks" | Error banner + Retry button | None |
| `/search` (`SearchPage`) | Debounced shimmer rows | "No matches — try different filters" | Provider warning / Retry | "Clear all search history?" modal |
| `/library` (`LibraryPage`) | Card grid skeleton | "Create your first playlist" CTA | Error banner + Retry button | "Delete playlist?" modal |
| `/playlist/:id` (`PlaylistPage`) | Header + table skeleton | "Playlist is empty — search tracks" | 404/Forbidden/Retry view | "Delete playlist?" modal |
| `/profile` (`ProfilePage`) | Profile + stats skeletons | "Play some tracks to see stats" | Error banner + Retry button | Sign Out action |
| `/jam` (`JamLobbyPage`) | Room status check spinner | "Create or enter an 8-char code" | Invalid code / Retry alert | None |
| `/jam/:code` (`JamRoomPage`) | Snapshot sync skeleton | "Queue empty — add a track!" | Room ended / Kick notice | "End Jam Room for all?" / "Kick user?" |

- **Color Palette (WCAG AA Accessible Contrast):** Primary background `#121212`, elevated surface `#181818`, hover surface `#282828`, brand accent `#1DB954` (dark text `#000000` on green buttons for `> 8:1` contrast), primary text `#FFFFFF`, muted text `#B3B3B3` (`~8.5:1` on `#121212`), destructive `#E22134`.
- **Keyboard Shortcuts:** `Space` (Play/Pause), `ArrowRight` (`+5s`), `ArrowLeft` (`-5s`), `ArrowUp`/`ArrowDown` (Volume `+/-5%`), `M` (Mute/Unmute). Disabled automatically while focus is inside `<input>`, `<textarea>`, or `<select>`.

### 3.7 Core Workflows

```mermaid
flowchart LR
    A["User Search / Home"] --> B{"Cached in Supabase?"}
    B -- "Yes (Home/Browse)" --> C["Return Fast Cached Tracks (<100ms)"]
    B -- "Live Search" --> D["AudiusProvider (3x Retry)"]
    D -- "Success" --> E["SSRF URL Validator + Pure FP Filter"]
    D -- "Timeout / 5xx" --> F["JamendoProvider Failover"]
    F -- "Success" --> E
    F -- "Both Down" --> C
    E --> G["Return Tracks + Lazy Cache on Play/Like/Add"]
```

1. **Playlist Undo/Redo Workflow (`PlaylistUndoRedoADT`):** Mutation (`add`/`remove`/`reorder`/`rename`) executes -> command pushed to `undo_stack` -> `redo_stack` cleared -> clicking **Undo** pops `undo_stack`, applies inverse operation to DB, pushes onto `redo_stack` -> clicking **Redo** pops `redo_stack`, re-applies operation, pushes back to `undo_stack`.
2. **Jam Room Sync Workflow:** Host acts -> FastAPI validates `host`/`co_host` RBAC -> updates `jam_rooms` Postgres snapshot -> broadcasts `{track_id, is_playing, position_sec, server_ts}` -> Listeners compute `expected = position_sec + (now - server_ts)` -> seek ONLY if `|expected - local| > 0.4s`.

### 3.8 Change Management & Risk Summary
- **Change Management:** Any scope, schema, or contract change requires a written update to `docs/requirements/requirements-v1.0.md` (incrementing minor version), impact check by `architect-reviewer` (`pro`), blueprint update in `docs/plans/`, TDD verification, and a new entry in `docs/prompt-log.md`.
- **Risk Matrix:** Tracked in full detail (`R-01` through `R-10`) in [risk-register.md](file:///d:/_UNI/SC%26D/PROJECT(SPOTIFY%20CLONE)/docs/planning/risk-register.md).

---

## 4. High-Level Tech Architecture
- **Frontend:** React 19 + TypeScript (strict, `no any`) + Vite + Zustand + Supabase JS SDK (Auth PKCE + Realtime Broadcast/Presence) + Dual-`<audio>` element engine.
- **Backend:** Python 3.11+ + FastAPI (`routers -> services -> domain -> repositories`) with security headers middleware, sliding-window rate limiter, JWT verification, OOP provider abstractions, pure FP pipelines, ADTs, `threading`, and `multiprocessing`.
- **Database / Auth / Realtime:** Supabase PostgreSQL with 100% RLS coverage, Auth, and Realtime channels.
- See [system-architecture.md](file:///d:/_UNI/SC%26D/PROJECT(SPOTIFY%20CLONE)/docs/architecture/system-architecture.md), [security-design.md](file:///d:/_UNI/SC%26D/PROJECT(SPOTIFY%20CLONE)/docs/architecture/security-design.md), [database-schema.md](file:///d:/_UNI/SC%26D/PROJECT(SPOTIFY%20CLONE)/docs/architecture/database-schema.md), and [uml-class-diagrams.md](file:///d:/_UNI/SC%26D/PROJECT(SPOTIFY%20CLONE)/docs/architecture/uml-class-diagrams.md).

---

## 5. Maintenance & Support
- **Seeding & Recovery:** `tools/seed_catalog.py` supports `--resume` via `tools/.seed_checkpoint.json` so interrupted runs recover cleanly without duplicate tracks.
- **Automated Quality Gates:** Every change must pass `python .agents/skills/quality-gate/scripts/run_quality_gate.py --save-report <feature>` (`0` LLM tokens) before review.
- **Log Hygiene:** `RedactingFormatter` prevents credential leaks in backend logs.

---

## 6. User Acceptance Tests (UAT)

| UAT ID | Scenario | Preconditions | Test Steps | Pass Criteria |
| :--- | :--- | :--- | :--- | :--- |
| **UAT #1** | Auth, Profile & Lockout | Clean test user | 1. Fail login 5x -> observe `429` lockout.<br>2. Sign up/in valid user.<br>3. Update display name & allowlisted avatar. | Lockout triggers on 6th attempt; valid session persists across reload; non-allowlisted URL rejected. |
| **UAT #2** | Discovery, Search Failover & Dual-Audio Queue | Seeded catalog + player | 1. Open Home (`< 100ms` API).<br>2. Search track & simulate Audius failure -> Jamendo failover.<br>3. Enqueue 3 tracks, Play Next, skip with `Space`/arrows. | Failover returns tracks seamlessly; dual-`<audio>` skip starts smoothly; FIFO order preserved. |
| **UAT #3** | Playlist CRUD, Reorder & Undo/Redo + Stats | Authenticated user | 1. Create playlist, add 3 tracks, reorder track 3 -> 1.<br>2. Click Undo twice, then Redo once.<br>3. Play >=15s and open Listening Stats. | DB matches undo/redo states; delete requires confirmation modal; stats reflect play duration. |
| **UAT #4** | Live Synchronized Jam Room (2 Clients) | Host (Browser A) + Listener (Browser B) | 1. Host creates 8-char room; Listener joins.<br>2. Host plays/seeks; Listener joins late on Browser C.<br>3. Upvote queue track, send emoji, test Listener seek block, perform Host Handoff. | Drift corrected within `<= 0.4s`; late joiner syncs immediately; Listener blocked from host actions (`403`); handoff succeeds. |
| **UAT #5** | Security & Quality Gate Audit | All code complete | 1. Attempt cross-user playlist edit via raw JWT.<br>2. Submit private-IP avatar/stream URL.<br>3. Run `run_quality_gate.py`. | Cross-user write fails (RLS); SSRF URL rejected (`422`); all files `<= 100` lines, Pylint `>= 9.0`, Mypy `0`, Bandit `0` Med/High. |

---

## 7. Sign-Offs

| Role | Name / ID | Signature / Status | Date |
| :--- | :--- | :--- | :--- |
| **Author / Lead Developer** | Muneeb Ahmed Siddiqui (`24SP-030-SE`) | Pending Approval | `2026-12-16` |
| **Architect & Reviewer** | `architect-reviewer` (`pro`) | Drafted v1.0 | `2026-12-16` |
| **Course Instructor** | CSE-301 Faculty / Lab Evaluator | Pending Final Demo | — |

---

## 8. References
1. Audius Open REST API v1 Documentation — `https://docs.audius.org/developers/api/`
2. Jamendo API v3.0 Developer Documentation — `https://developer.jamendo.com/v3.0`
3. FastAPI Documentation — `https://fastapi.tiangolo.com/`
4. Supabase Docs (Auth PKCE, Row Level Security, Realtime Broadcast & Presence) — `https://supabase.com/docs`
5. React, TypeScript & Vite Documentation — `https://react.dev/`, `https://www.typescriptlang.org/`
6. OWASP ASVS & API Security Top 10 — `https://owasp.org/`
7. Python PEP 8 Style Guide & PEP 484 Type Hints — `https://peps.python.org/`
