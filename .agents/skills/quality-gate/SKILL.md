---
name: quality-gate
description: >-
  Run zero-token local verification checks (100-line cap, flake8, pylint, mypy,
  bandit, unittest, and frontend typecheck/lint) and optionally save unmodified
  Lab 5 static analysis reports. Use after editing code or before escalating to
  architect-reviewer.
---

# Quality Gate Skill

Run deterministic local checks (**0 LLM tokens**) before asking `architect-reviewer` (`pro`) to audit changes.

## Commands (Windows PowerShell)

1. **Check the hard 100-line file limit only:**
   ```powershell
   python .agents/skills/quality-gate/scripts/check_limits.py
   ```
2. **Run the full quality gate suite:**
   ```powershell
   python .agents/skills/quality-gate/scripts/run_quality_gate.py
   ```
3. **Run and save an unmodified static analysis report (Lab 5 Task 3):**
   ```powershell
   python .agents/skills/quality-gate/scripts/run_quality_gate.py --save-report <feature-name>
   ```
   Reports are written to `docs/reports/static-analysis/<YYYYMMDD-HHMMSS>_<feature-name>.txt`.

## Check Sequence & Failure Resolution
1. `check_limits.py`: Fails if any `backend/app/**/*.py` or `frontend/src/**/*.{ts,tsx}` file exceeds **100 total lines**. Split helpers/components rather than deleting docstrings or type hints.
2. `flake8`: Enforces PEP8 and max **79 characters per line** (`backend/.flake8`).
3. `pylint`: Enforces code quality, naming, and docstrings with `--fail-under=9.0` (`backend/pyproject.toml`).
4. `mypy`: Enforces `--strict` PEP 484 type checking (`0` errors).
5. `bandit`: Scans `backend/app` for security issues (`0` Medium/High findings).
6. `unittest`: Runs `python -m unittest discover -s backend/tests -v`.
7. `frontend`: Runs `npm run typecheck` and `npm run lint` when `frontend/node_modules` and `frontend/src` source files exist.

## Escalation Rule
- `coder-worker` (`flash`) must fix routine line-count, PEP8, pylint, mypy, bandit, and unit test failures locally first.
- Escalate to `architect-reviewer` (`pro`) only if a module split or cross-layer bug requires architectural revision.
