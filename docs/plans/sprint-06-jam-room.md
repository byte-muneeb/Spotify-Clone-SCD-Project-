# Sprint 6 Blueprint — Bonus Feature: Live Synchronized Jam Room & Final E2E Audit

- **Linked Use Cases:** `UC-13`, `UC-14` (`FR-24`–`FR-29`, `NFR-02`, `NFR-06`, `NFR-07`, `UAT #4`, `UAT #5`)
- **CSE-301 Labs Satisfied:** All Labs 1–10 integrated (Server RBAC, Cryptographic Room Codes, Postgres Snapshot + Supabase Realtime Broadcast/Presence, `0.4s` Drift Compensation, Host Handoff, Collaborative Queue Voting, Live Emoji Reactions, TDD `unittest`, Playwright E2E + Lab 10 Screenshots).

---

## 1. Planned Backend Files (10 Files — All `<= 85` Lines)

| # | File Path | Single Responsibility | Classes / Functions & Signatures | Line Budget | TDD Test First | Labs |
| :-: | :--- | :--- | :--- | :---: | :--- | :--- |
| 1 | `backend/app/domain/jam_rbac.py` | Defines `JamRole`, `JamSyncSnapshot`, `RoomCodeGenerator`, and `JamRbacPolicy`. | `JamRole(Enum)`, `JamSyncSnapshot`, `RoomCodeGenerator.generate()`, `JamRbacPolicy.assert_can_*` | `85` | `test_jam_rbac.py` | Lab 3, 6 |
| 2 | `backend/app/schemas/jam.py` | Validates room create/join, playback commands, role updates, queue votes, and reactions. | `JamRoomCreateDTO`, `JamPlaybackDTO`, `JamRoleUpdateDTO`, `JamQueueAddDTO`, `JamReactionDTO`, `JamRoomDetailDTO` | `85` | `test_jam_api.py` | Lab 5, 6 |
| 3 | `backend/app/repositories/jam_room_repo.py` | Manages RLS-scoped `jam_rooms` & `jam_participants` persistence and snapshots. | `class JamRoomRepository`: `create_room`, `get_by_code`, `upsert_participant`, `update_playback`, `update_role`, `remove_participant`, `transfer_host` | `85` | `test_jam_room_service.py` | Lab 3 |
| 4 | `backend/app/repositories/jam_queue_repo.py` | Manages RLS-scoped `jam_queue` voting/ordering and `jam_reactions` persistence. | `class JamQueueRepository`: `list_queue`, `add_item`, `toggle_vote`, `remove_item`, `add_reaction`, `list_recent_reactions` | `85` | `test_jam_queue_service.py` | Lab 3 |
| 5 | `backend/app/services/jam_room_service.py` | Orchestrates room create/join, RBAC playback sync, kick, promote, and Host Handoff. | `class JamRoomService`: `create_room`, `join_room`, `get_snapshot`, `update_playback`, `change_role`, `kick_member`, `handoff_or_leave` | `85` | `test_jam_room_service.py` | Lab 3, 6 |
| 6 | `backend/app/services/jam_queue_service.py` | Enforces guest-queue policy, deterministic vote sorting, and reaction throttling. | `class JamQueueService`: `add_track`, `toggle_vote`, `remove_item`, `send_reaction` | `80` | `test_jam_queue_service.py` | Lab 4, 6 |
| 7 | `backend/app/routers/jam_rooms.py` | Exposes `/jam/rooms` create/join/snapshot, playback sync, role/kick, and handoff routes. | `router = APIRouter(prefix="/jam/rooms")`, 7 thin handlers with rate limiting | `85` | `test_jam_api.py` | Lab 5, 6 |
| 8 | `backend/app/routers/jam_queue.py` | Exposes `/jam/rooms/{code}/queue`, `/vote`, `/reactions`, and guest-queue toggle. | `router = APIRouter(prefix="/jam/rooms")`, 5 thin handlers | `80` | `test_jam_api.py` | Lab 5, 6 |
| 9 | `backend/app/core/dependencies.py` | Adds DI factories for `JamRoomService` and `JamQueueService` (`edit`). | `get_jam_room_service()`, `get_jam_queue_service()` | `85` | `test_jam_api.py` | Lab 3 |
| 10 | `backend/app/main.py` | Registers `jam_rooms.router` and `jam_queue.router` (`edit`). | `create_app()` updated with Jam Room routers | `85` | `test_jam_api.py` | Lab 5 |

---

## 2. Planned Frontend Files (12 Files — All `<= 85` Lines)

| # | File Path | Single Responsibility | Exports / Key Responsibilities | Line Budget | Verification |
| :-: | :--- | :--- | :--- | :---: | :--- |
| 1 | `frontend/src/types/jam.ts` | Defines `JamRole`, `JamSyncSnapshot`, `JamParticipant`, `JamQueueItem`, `JamReaction`. | Strict TypeScript interfaces (zero `any`) | `65` | `tsc`, `eslint` |
| 2 | `frontend/src/services/jamApi.ts` | Calls FastAPI `/jam/rooms/*` endpoints for room lifecycle, playback, queue, reactions. | `createJamRoom`, `joinJamRoom`, `sendJamPlayback`, `voteJamTrack`, `sendJamReaction`, `handoffJamHost` | `85` | `tsc`, `eslint` |
| 3 | `frontend/src/stores/jamStore.ts` | Zustand store holding active room snapshot, participants, queue, and floating emojis. | `useJamStore` actions updating room, presence, votes, reactions | `85` | `tsc`, `eslint` |
| 4 | `frontend/src/hooks/useJamRealtime.ts` | Subscribes to Supabase Broadcast (`sync_state`, `reaction`) & Presence on `jam-room:{id}`. | Handles reconnect snapshot resync & Host Presence leave handoff trigger | `85` | `tsc`, `eslint` |
| 5 | `frontend/src/hooks/useJamDriftSync.ts` | Applies `0.4s` drift compensation (`expected = pos + (now - server_ts)`) on `<audio>`. | Avoids micro-seeks when `abs(drift) <= 0.4`; exposes `forceResync()` | `70` | `tsc`, `eslint` |
| 6 | `frontend/src/components/JamParticipantsList.tsx` | Renders live Presence roster with Host/Co-Host badges and Promote/Kick/Handoff actions. | Host-only action buttons with `ConfirmModal` for Kick | `85` | `tsc`, `eslint` |
| 7 | `frontend/src/components/JamQueuePanel.tsx` | Renders collaborative Jam Queue sorted by votes + upvote button + Add Track search picker. | Respects `allowGuestQueue` for listener permissions | `85` | `tsc`, `eslint` |
| 8 | `frontend/src/components/JamReactionOverlay.tsx` | Renders 6 emoji reaction buttons (`🔥`, `❤️`, `🎧`, `🙌`, `✨`, `🎵`) and floating animation layer. | Throttled clicks matching backend rate limit | `75` | `tsc`, `eslint` |
| 9 | `frontend/src/components/JamSyncPlayer.tsx` | Jam Room playback deck with role-gated controls + Listener "Resync to Host" button. | Displays live drift indicator (`Synced` vs `Resyncing`) | `85` | `tsc`, `eslint` |
| 10 | `frontend/src/pages/JamLobbyPage.tsx` | Create Jam Room form + Join by 8-char code input with validation & error states. | Navigates to `/jam/:code` cleanly | `80` | `tsc`, `eslint` |
| 11 | `frontend/src/pages/JamRoomPage.tsx` | Composes `JamSyncPlayer`, `JamParticipantsList`, `JamQueuePanel`, `JamReactionOverlay`, invite link copy. | Loading snapshot, ended-room error, Leave/End room confirm | `85` | `tsc`, `eslint` |
| 12 | `frontend/src/App.tsx` | Adds `/jam` (`JamLobbyPage`) and `/jam/:code` (`JamRoomPage`) protected routes (`edit`). | Route wiring inside `AppShell` | `85` | `tsc`, `eslint` |

---

## 3. TDD `unittest` Suites to Author FIRST (Red Phase — 5 Files) & Lab 10 E2E Verification

| # | Test File Path | Assertions Covered |
| :-: | :--- | :--- |
| 1 | `backend/tests/unit/test_jam_rbac.py` | `RoomCodeGenerator` produces 8-char `[A-Z2-9]` codes; `JamRbacPolicy` permits `HOST`/`CO_HOST` playback, blocks `LISTENER` (`403`), restricts role changes/kick/handoff to `HOST` only. |
| 2 | `backend/tests/unit/test_jam_room_service.py` | Late joiner gets exact `JamSyncSnapshot`; host leave hands off to longest-tenured `co_host` (or `listener`), or deactivates empty room. |
| 3 | `backend/tests/unit/test_jam_queue_service.py` | Enforces `allow_guest_queue=False` for listeners (`403`), prevents duplicate voter IDs, toggles upvote count cleanly, sorts by `(vote_count DESC, position ASC)`. |
| 4 | `backend/tests/integration/test_jam_api.py` | `/jam/rooms/*` validates 8-char room codes, enforces rate limits on create/join/reactions, and rejects unauthorized listener playback mutations (`403`). |
| 5 | `backend/tests/integration/test_jam_drift_math.py` | Verifies server-timestamped position calculation triggers resync strictly when `abs(expected - local) > 0.4s`. |

### Lab 10 Playwright Verification & Evidence Capture
- Temporarily enable Playwright MCP (`.agents/mcp_config.json`) after Sprint 6 code & tests pass.
- Execute multi-context browser verification covering `UAT #1`–`UAT #5` (including 2 simultaneous Jam Room browsers checking playback sync, Presence roster, upvote, emoji reactions, and Host Handoff).
- Save final UI verification screenshots to `docs/reports/screenshots/` and run `python .agents/skills/quality-gate/scripts/run_quality_gate.py --save-report sprint-06-final`.
