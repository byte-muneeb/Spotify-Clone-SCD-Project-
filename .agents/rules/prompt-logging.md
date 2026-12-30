---
trigger: model_decision
description: "Rules for documenting every significant prompt, model used, constraints, and outcome into docs/prompt-log.md for the CSE-301 submission report."
---

# Prompt Logging Rules (CSE-301 Deliverable #2)

Maintain `docs/prompt-log.md` as an auditable chronological log of every significant prompt used to plan, implement, verify, or refine the project.

## Required Entry Template
Append every new entry to `docs/prompt-log.md` using this exact Markdown structure:

```markdown
### Entry P-XXX — <Short Descriptive Title>
- **Prompt ID:** P-XXX
- **Date / Phase:** YYYY-MM-DD / <Phase & Feature Name>
- **Agent & Model Tier:** <Agent Role> (`pro` | `flash`)
- **Prompt Summary / Exact Prompt:**
  > <Verbatim prompt or faithful complete summary of the instruction>
- **SCD Lab Principles Enforced:**
  - <e.g., Lab 1 (UC-01), Lab 5 (<=100 lines/file, PEP8 <=79 chars), Lab 9 (TDD Red-Green-Refactor)>
- **Artifacts Created / Modified:**
  - `<relative/path/to/file>` — <brief purpose>
- **Quality Gate Result:**
  - <Exact outcomes of check_limits.py, flake8, pylint, mypy, bandit, unittest, frontend typecheck/lint, and saved report path if applicable>
- **Refinements Made:**
  - <Any follow-up fixes, constraint adjustments, or architectural refinements; or "None" if accepted cleanly>
```

## Logging Standards
- Increment `P-XXX` sequentially (`P-001`, `P-002`, ...).
- Never fabricate tool outputs or test scores; record only observed command results and actual file paths.
- Record both `pro` (architecture/review/debugging) and `flash` (TDD implementation/refactoring/logging) invocations accurately for the CSE-301 prompt report.
