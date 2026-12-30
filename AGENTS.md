# AGENTS.md — Workspace Orchestration & Engineering Contract

## Current Project Phase
**ALL 6 SPRINTS COMPLETE — READY FOR FINAL DEMO & DEPLOYMENT**

- **Sprint 1 Sign-Off:** Sprint 1 (`docs/plans/sprint-01-foundation.md`) passed local `quality-gate` (`10.00/10` Pylint, `0` Mypy, `0` Flake8, `0` Bandit, `25/25` `unittest`, `21/21` files `<= 100` lines), live Supabase 12-table RLS migration (`0` Security Advisor warnings), and `architect-reviewer` (`pro`) audit sign-off.
- **Sprint 2 Sign-Off:** Sprint 2 (`docs/plans/sprint-02-music-providers.md`) passed local `quality-gate` (`10.00/10` Pylint on `backend/app` and `tools/`, `0` Mypy across `35` files, `0` Flake8, `0` Bandit, `44/44` `unittest`, `33/33` backend + `2/2` tools files `<= 100` lines), live Supabase seeding (`71` Audius tracks persisted in `public.tracks`, checkpoint resume verified with `0` duplicates, `0` Security Advisor warnings), and `architect-reviewer` (`pro`) audit sign-off.
- **Sprint 3 Sign-Off:** Sprint 3 (`docs/plans/sprint-03-search-discovery.md`) passed local `quality-gate` (`10.00/10` Pylint, `0` Mypy across `47` files, `0` Flake8, `0` Bandit, `80/80` `unittest`, `47/47` backend files `<= 100` lines; report `docs/reports/static-analysis/20261220-125817_sprint-03.txt`).
- **Sprint 4 Sign-Off:** Sprint 4 (`docs/plans/sprint-04-library-adts.md`) passed local `quality-gate` (`61/61` backend files `<= 100` lines, `0` Flake8, Pylint PASS, `0` Mypy, `0` Bandit, all `unittest` suites OK; report `docs/reports/static-analysis/20261220-151430_sprint-04.txt`).
- **Sprint 5 Sign-Off:** Sprint 5 (`docs/plans/sprint-05-spotify-ui.md`) passed full `quality-gate` (all `backend/app` + `frontend/src` files `<= 100` lines, `npm run typecheck` `0` errors, `npm run lint` `0` errors/warnings, `npm run build` OK; report `docs/reports/static-analysis/20261220-152426_sprint-05.txt`).
- **Sprint 6 Sign-Off:** Sprint 6 (`docs/plans/sprint-06-jam-room.md`) passed full final `quality-gate` (`129/129` files `<= 100` lines, `0` Flake8, `9.98/10` Pylint, `0` Mypy across `70` files, `0` Bandit across `4,001` LOC, `112/112` `unittest` OK, `0` frontend typecheck/lint errors, `vite build` OK; report `docs/reports/static-analysis/20261220-170223_sprint-06-final.txt`), plus `render.yaml` and `frontend/vercel.json`.
- **Final Production Security & Two-Browser E2E Sign-Off (`P-012`):** Passed unmodified `final-audit` quality gate (`131/131` files `<= 100` lines, `0` Flake8 across `app`/`tests`/`tools`, `9.98/10` Pylint, `0` Mypy across `70` files, `0` Bandit across `4,033` LOC, `113/113` `unittest` OK, `0` TS/ESLint errors, `vite build` PASS with `0` bundle secrets; report `docs/reports/static-analysis/20261220-200135_final-audit.txt`), live Supabase migration `004` (`12/12` RLS tables), and `15/15` live two-browser Playwright E2E checks (`10` UI screenshots in `docs/reports/screenshots/`).
- **UI Replication, 45-Route Contract & Performance Sign-Off (`P-013`–`P-018`):** Upgraded to Pixlpin-aligned 3-panel Spotify Desktop Web Player UI, verified all `45` OpenAPI `/api/v1` endpoints (`115/115` `unittest` OK), fixed loop/repeat, queue deduplication, signup email-confirmation notice, Jam Room real display names & presence throttling, added per-JWT SHA-256 connection pooling + `25s` frontend GET caching + shared `libraryStore`, and configured zero-card Vercel deployment (`vercel.json`, `api/index.py`, `requirements.txt`, `frontend/vercel.json`). Final unmodified quality gate (`docs/reports/static-analysis/20261230-153241_spotify-final-p018.txt`): **`140/140` files PASS**, `0` Flake8/Mypy/Bandit/TS/ESLint, `115/115` `unittest` OK, `vite build` PASS (`2,363` modules in `4.71s`).

## Non-Negotiable Code Constraint: Hard 100-Line Cap
- Every application source file in `backend/app/**/*.py` and `frontend/src/**/*.{ts,tsx}` **MUST NEVER exceed 100 total lines** (including imports, docstrings, comments, and blank lines).
- Split responsibilities cleanly into single-purpose modules, helpers, hooks, and small UI components rather than cramming logic or omitting docstrings/types.
- Enforce this deterministically using `.agents/skills/quality-gate/scripts/check_limits.py`.

## Two-Tier Model Routing & Quota Discipline
1. **`architect-reviewer` (`pro`):**
   - Use **ONLY** for requirements/architecture design, file-by-file blueprints in `docs/plans/` (planned at `<= 85` lines/file for safety margin), Mermaid UML diagrams in `docs/architecture/`, final diff audits, and root-cause debugging of complex cross-layer issues.
   - Never spend `pro` quota on bulk boilerplate, unit test generation, or routine lint fixes.
2. **`coder-worker` (`flash`):**
   - Use for TDD test authoring (`unittest`), modular implementation strictly following approved blueprints in `docs/plans/`, refactoring, routine lint/type/test fixes, synthetic dataset scripts in `tools/`, and prompt logging.
3. **Zero-Token Local Verification First:**
   - Always run `.agents/skills/quality-gate/scripts/run_quality_gate.py` locally (`0` LLM tokens) and resolve all automated violations via `coder-worker` before escalating anything to `architect-reviewer`.

## CSE-301 Mandatory Engineering Invariants
- Follow all lab rules in `.agents/rules/scd-labs.md`, `.agents/rules/backend-python.md`, `.agents/rules/frontend-react.md`, and `.agents/rules/prompt-logging.md`.
- Every feature must follow the 6-step workflow in `.agents/skills/tdd-feature-pipeline/SKILL.md`:
  1. Approved `<= 85`-line/file blueprint + UML update (`architect-reviewer`).
  2. Failing `unittest` tests written first — Red (`coder-worker`).
  3. Minimal clean implementation — Green & Refactor (`coder-worker`).
  4. Local `quality-gate --save-report <feature>` passing (`0` LLM tokens; `coder-worker` fixes violations).
  5. Final diff & static analysis report audit (`architect-reviewer`).
  6. Structured prompt entry appended to `docs/prompt-log.md` (`prompt-logger`).
- **Bonus Feature:** Live Synchronized Jam Room (approved in Phase 1 Architecture; blueprint in `docs/plans/sprint-06-jam-room.md`).
