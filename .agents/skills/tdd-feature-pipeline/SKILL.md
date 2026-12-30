---
name: tdd-feature-pipeline
description: >-
  Execute the mandatory 6-step CSE-301 two-tier feature delivery pipeline
  (blueprint -> TDD Red tests -> Green/Refactor -> zero-token quality-gate ->
  pro audit -> prompt-logger). Use for every feature after Phase 0.
---

# TDD Feature Pipeline Skill

Follow this exact 6-step workflow for every feature once Phase 0 is complete and Requirements/Architecture are approved.

## 6-Step Feature Lifecycle

1. **Blueprint (`architect-reviewer` — `pro`):**
   - Trace the feature to `UC-xx`, `US-xx` (Given/When/Then), `FR-xx`/`NFR-xx`, and Error Handling in `docs/requirements/`.
   - Write a file-by-file blueprint in `docs/plans/<feature>.md` where every planned file has a single responsibility and an estimated line budget **<= 85 lines**.
   - Update Mermaid UML diagrams in `docs/architecture/` if domain/service/repository classes change.
2. **Red — Failing Tests First (`coder-worker` — `flash`):**
   - Write failing `unittest.TestCase` tests (using `setUp` and standard `assert*` methods) in `backend/tests/` before writing production code (Lab 9).
   - Run `python -m unittest discover -s backend/tests -v` to confirm the new tests fail for the expected reason.
3. **Green & Refactor (`coder-worker` — `flash`):**
   - Implement the minimal modular code strictly matching `docs/plans/<feature>.md`, keeping every file `<= 100` total lines and Python lines `<= 79` characters.
   - Refactor duplication while keeping tests green.
4. **Zero-Token Quality Gate (`0` LLM tokens; fixed by `coder-worker` — `flash`):**
   - Run `python .agents/skills/quality-gate/scripts/run_quality_gate.py --save-report <feature>`.
   - Resolve any `check_limits`, `flake8`, `pylint`, `mypy`, `bandit`, `unittest`, or frontend lint/typecheck failures using `flash`, then re-run until exit code `0`.
5. **Final Audit (`architect-reviewer` — `pro`):**
   - Audit the final diff and the saved unmodified report in `docs/reports/static-analysis/` against `.agents/rules/scd-labs.md`.
6. **Prompt Log (`prompt-logger` — `flash`):**
   - Append a complete structured entry to `docs/prompt-log.md` following `.agents/skills/prompt-logger/SKILL.md`.
