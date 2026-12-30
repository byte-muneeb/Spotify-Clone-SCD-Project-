# Spotify Web Clone + Live Synchronized Jam Room

> **Course:** CSE-301 — Software Construction and Development (Fall 2026), UIT University  
> **Student:** Muneeb Ahmed Siddiqui (`24SP-030-SE`)  
> **Status:** `ALL 6 SPRINTS + P-018 COMPLETE — VERIFIED & DEPLOYMENT READY`

A full-stack Spotify Desktop Web Player clone built with **FastAPI**, **React + TypeScript (Vite)**, **Supabase** (PostgreSQL with Row-Level Security, Auth, Realtime), and legal streaming catalogs (**Audius** primary + **Jamendo** fallback), featuring a **Live Synchronized Jam Room** as the bonus feature.

## Live Deployment & Repository
- **Live Web App (Frontend):** [https://spotify-clone-scd-project.vercel.app](https://spotify-clone-scd-project.vercel.app)
- **Live API Health Check (Backend):** [https://spotify-clone-scd-project-backend.vercel.app/api/v1/health](https://spotify-clone-scd-project-backend.vercel.app/api/v1/health)
- **GitHub Repository:** [https://github.com/byte-muneeb/Spotify-Clone-SCD-Project-](https://github.com/byte-muneeb/Spotify-Clone-SCD-Project-)

## Key Features
- **Authentic 3-Panel Spotify Desktop Web Player UI:** Dark `#000000`/`#121212` 3-panel layout with Global Top Bar (Home, pill Search, Browse, Jam Room, Profile), Left "Your Library" sidebar (`+ Create`, `Recents`/`A–Z` sort, Liked Songs, Playlists, Followed Artists), toggleable Right "Now Playing View" with Credits & Next in Queue, Home filter pills & Popular Artists shelf, full-bleed Playlist/Artist Hero Banners, inline Playlist song finder, and 4-column Spotify footer.
- **Dual-`<audio>` Engine & Queue Management:** Gapless preloading, working repeat-one / repeat-all loop handling, deduplicated playback queue (`PlaybackQueueADT`), Smart Autoqueue radio fallback, keyboard shortcuts, and inline track context menus.
- **Playlists, Library & Telemetry:** Full playlist CRUD, inline metadata editing, track reordering with Two-Stack `PlaylistUndoRedoADT`, likes, artist follows, listening history, and stats backed by on-read `PlayEventBuffer` flushing.
- **Live Synchronized Jam Room (Bonus Feature):** 8-character room codes, Supabase Realtime Presence & Broadcast (`<= 0.4s` drift sync), real participant display names joined from `profiles`, Host/Co-Host/Listener RBAC (`403` enforcement), collaborative queue voting, live emoji reactions, and automatic Host Handoff.
- **Security & Performance:** JWKS/HS256 JWT validation, strict per-user Supabase RLS (`12/12` tables), per-JWT SHA-256 bounded TTL LRU connection pooling, SSRF URL allowlist, Pydantic v2 `extra="forbid"`, 5-failure login lockout, signup email-confirmation banner, `25s` frontend GET caching with in-flight deduplication, and shared `libraryStore`.

## Tech Stack
- **Backend (`backend/`):** Python 3.12+, FastAPI (`45` mounted `/api/v1` endpoints), Pydantic v2, `httpx`, Supabase Python client.
- **Frontend (`frontend/`):** React 18, TypeScript (`strict: true`, zero `any`), Vite 6, Zustand, React Router, Tailwind CSS.
- **Platform:** Supabase (PostgreSQL + RLS + Auth + Realtime Presence/Broadcast), Audius REST API (primary), Jamendo API v3 (fallback).

## Verified Final Quality Metrics (`P-018`)
Unmodified report: [`docs/reports/static-analysis/20261230-153241_spotify-final-p018.txt`](docs/reports/static-analysis/20261230-153241_spotify-final-p018.txt)

| Dimension | Verified Result |
| --- | --- |
| Source File Ceiling (`<= 100` lines) | **140 / 140 files PASS** (`0` violations) |
| Python Static Analysis | `flake8`: **0** · `pylint`: **PASS** · `mypy --strict`: **0** · `bandit`: **0** (`0` `#nosec`) |
| Backend Automated Tests | **115 / 115 `unittest` PASS** (including 45-route OpenAPI contract test) |
| Frontend TypeCheck & Lint | `tsc --noEmit`: **0 errors** · `eslint`: **0 errors, 0 warnings** |
| Production Build (`vite build`) | **PASS** — `2,363` modules built in `4.71s` |
| Database & Security (Supabase) | **12 / 12 tables RLS enabled** · `6` triggers · `71` live Audius tracks |

## Local Setup & Run (Windows PowerShell)

### 1. Environment Variables
Copy `.env.example` to `.env` in the repo root (and `frontend/.env` if running Vite separately) and fill in your Supabase keys:
- **Backend:** `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `ALLOWED_ORIGINS`, `JAMENDO_CLIENT_ID` (optional).
- **Frontend:** `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL` (local default: `127.0.0.1:8000/api/v1`).

### 2. Backend Setup & Run
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r backend\requirements-dev.txt
backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Frontend Setup & Run
```powershell
cd frontend
npm install
npm run dev
```
Open the local Vite dev server on port `5173`.

### 4. Run the Full CSE-301 Quality Gate
```powershell
backend\.venv\Scripts\python.exe .agents/skills/quality-gate/scripts/run_quality_gate.py --save-report <tag>
```

## Free Cloud Deployment — Zero Credit Card (Vercel + Supabase)
Deploy both the FastAPI backend and React/Vite frontend on **Vercel Hobby ($0, no credit card required)** connected to your live **Supabase Free Tier** database:

1. **Backend Project on Vercel (Root Directory: `.`):** Import your GitHub repo on Vercel with Root Directory left as the repository root (auto-uses [`main.py`](main.py), [`requirements.txt`](requirements.txt), and [`.vercelignore`](.vercelignore)). Add environment variables: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `ALLOWED_ORIGINS`, `APP_ENV=production`, `LOG_LEVEL=INFO`, and optional `JAMENDO_CLIENT_ID`.
2. **Frontend Project on Vercel (Root Directory: `frontend`):** Import the same GitHub repo a second time on Vercel with **Root Directory** set to `frontend` (auto-uses [`frontend/vercel.json`](frontend/vercel.json)). Add `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and `VITE_API_BASE_URL` pointing to your backend Vercel URL + `/api/v1`.
3. **CORS & Auth Redirects:** Set your backend Vercel project's `ALLOWED_ORIGINS` and Supabase's **Authentication -> URL Configuration** (`Site URL` + `Redirect URLs`) to your live frontend Vercel URL.

## Repository Structure & Submission Deliverables
- `main.py`, `requirements.txt`, `.vercelignore` — Zero-card Vercel FastAPI preset entrypoint & config.
- `backend/` — Layered FastAPI app (`routers/`, `services/`, `repositories/`, `domain/`, `schemas/`, `core/`), SQL migrations, and `tests/`.
- `frontend/` — Strict TypeScript React/Vite app (`pages/`, `components/`, `hooks/`, `stores/`, `services/`, `types/`) and `vercel.json`.
- `tools/` — Concurrent catalog seeder & utility scripts.
- `docs/` — Requirements (`requirements/`), sprint blueprints (`plans/`), UML diagrams (`architecture/`), prompt log (`prompt-log.md`), static analysis reports (`reports/static-analysis/`), and E2E UI screenshots (`reports/screenshots/`).
- `CSE301_Prompt_Engineering_Report.docx` & `CSE301_Prompt_Engineering_Report.pdf` — Complete CSE-301 Prompt Engineering & Verification Report.
