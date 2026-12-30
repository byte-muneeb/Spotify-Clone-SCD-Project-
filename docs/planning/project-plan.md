# Project Plan — Spotify Web Clone & Live Synchronized Jam Room (CSE-301 Lab 2)

## 1. Project Charter Summary

| Charter Field | Details |
| :--- | :--- |
| **Project Title** | Spotify Web Clone + Live Synchronized Jam Room |
| **Course / Sponsor** | CSE-301 Software Construction and Development (Fall 2026) — Final Lab Project (20 Marks) |
| **Lead Author** | Muneeb Ahmed Siddiqui (`24SP-030-SE`) |
| **Bonus Feature** | **Live Synchronized Jam Room** (8-char code, RBAC, Realtime Broadcast `0.4s` drift threshold, Presence, Voting, Reactions, Host Handoff) |
| **Target Budget** | `$0` (Supabase Free Tier, Audius Open API v1, Jamendo Free Dev API v3, local Windows PowerShell workstation) |
| **Core Constraints** | Hard `<= 100` lines/file (`<= 85` planned), PEP8 `<= 79` chars/line, Pylint `>= 9.0/10`, Mypy `0` errors, Bandit `0` Med/High, strict TDD (`unittest`), 100% Supabase RLS |

---

## 2. Six-Sprint Delivery Schedule & Milestone Exit Criteria

| Sprint | Milestone & Scope | Use Cases | Labs Satisfied | Planned Files | Milestone Exit Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Sprint 1** | Foundation, Security Middleware, JWT Auth, Lockout, Exceptions, DB Factory, Profile API, Schema Migration | `UC-01`, `UC-02` | Lab 1, 5, 6, 9 | 20 app + 6 tests | Schema + 12-table RLS applied via Supabase MCP; JWT/lockout/SSRF/rate-limit `unittest` & `quality-gate --save-report sprint-01` pass; `P-003` logged. |
| **Sprint 2** | `MusicProvider` ABC, `AudiusProvider`, `JamendoProvider`, SSRF Validator, `ResilientMusicProvider`, `TrackRepository`, Checkpointed Concurrent Seeder | `UC-03`, `UC-04`, `UC-05` | Lab 3, 5, 6, 7, 9 | 12 app + 2 tools + 6 tests | Retry/failover/SSRF/checkpoint `unittest` pass; `tools/seed_catalog.py` seeds catalog idempotently; `quality-gate --save-report sprint-02` passes. |
| **Sprint 3** | Pure FP Pipelines, `multiprocessing` Similarity Scorer, Live Search + Lazy Cache, Search History, Home/Browse/Artist/Album Routers | `UC-03`, `UC-04`, `UC-05`, `UC-06` | Lab 3, 4, 5, 7, 9 | 12 app + 6 tests | Pure FP, multiprocessing similarity, lazy-cache & search history `unittest` pass; Home API `< 100ms`; `quality-gate --save-report sprint-03` passes. |
| **Sprint 4** | `PlaybackQueueADT`, `PlaylistUndoRedoADT`, Playlists CRUD/Reorder, Likes, Follows, Threaded `PlayEventBuffer`, Listening Stats | `UC-07`–`UC-12` | Lab 3, 4, 5, 7, 8, 9 | 14 app + 6 tests | ADT invariants, Undo/Redo, PlayEventBuffer thread-safety & stats `unittest` pass; `quality-gate --save-report sprint-04` passes. |
| **Sprint 5** | Full Spotify Web React + TypeScript UI (Auth PKCE, Home/Browse/Artist/Album, Search, Library/Playlists/Undo-Redo, Dual-`<audio>` Player & Queue Drawer) | `UC-01`–`UC-12` | Lab 5, 10 | 46 frontend files | `tsc --noEmit`, `eslint` (`max-lines: 100`, `no-explicit-any`), `check_limits.py`, loading/empty/error states, & destructive modals pass. |
| **Sprint 6** | Bonus: Live Synchronized Jam Room (Backend RBAC/Snapshot/Queue/Reactions + Frontend Realtime Sync/Presence/Voting + Playwright E2E Screenshots) | `UC-13`, `UC-14` | Lab 1–10 | 10 backend + 12 frontend + 5 tests | Jam RBAC/sync/handoff `unittest` pass; 2-client E2E & Playwright screenshots saved to `docs/reports/screenshots/`; final `pro` audit passes. |

---

## 3. Project Schedule (Mermaid Gantt)

```mermaid
gantt
    title CSE-301 Spotify Web Clone - 6-Sprint Delivery Plan
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section Phase 0 & 1
    Phase 0 Workspace Setup           :done, p0, 2026-12-16, 1d
    Phase 1 Requirements & Blueprints :done, p1, 2026-12-16, 1d
    section Backend Core (Sprints 1-4)
    Sprint 1 Foundation & Schema      :s1, after p1, 2d
    Sprint 2 Providers & Seeder       :s2, after s1, 2d
    Sprint 3 FP Search & Discovery    :s3, after s2, 2d
    Sprint 4 ADTs Library & Stats     :s4, after s3, 2d
    section Frontend & Bonus (Sprints 5-6)
    Sprint 5 Spotify Web React UI     :s5, after s4, 3d
    Sprint 6 Jam Room Bonus & E2E     :s6, after s5, 3d
    section Final Submission
    UAT Demo & Prompt Report Review   :demo, after s6, 1d
```

---

## 4. Two-Tier Model Routing & Quota Governance

| Task Type | Assigned Agent / Tier | Token Cost Discipline |
| :--- | :--- | :--- |
| Requirements, Security Design, UML, `<= 85`-line Blueprints, Final Diff Audits, Escalated Cross-Layer Bugs | `architect-reviewer` (`pro`) | Never used for bulk boilerplate, repetitive unit tests, or mechanical lint fixes. |
| Red `unittest` authoring, Green/Refactor implementation from `docs/plans/`, `tools/` scripts, lint/type fixes, `docs/prompt-log.md` updates | `coder-worker` (`flash`) | Strictly follows approved blueprints; resolves lint/test failures locally first. |
| `check_limits.py`, `flake8`, `pylint`, `mypy`, `bandit`, `unittest`, `tsc`, `eslint` | Local `run_quality_gate.py` | **0 LLM tokens**; must run cleanly before every `pro` audit. |
