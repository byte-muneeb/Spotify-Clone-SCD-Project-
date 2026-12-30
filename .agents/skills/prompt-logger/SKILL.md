---
name: prompt-logger
description: >-
  Append structured, CSE-301 report-ready prompt log entries to
  docs/prompt-log.md. Use after completing setup, architecture, or any feature
  pipeline step.
---

# Prompt Logger Skill

Maintain `docs/prompt-log.md` as Deliverable #2 for CSE-301 Software Construction and Development.

## Procedure
1. Read the end of `docs/prompt-log.md` to determine the next sequential `Prompt ID` (`P-001`, `P-002`, ...).
2. Gather verified facts from the current task:
   - Exact date and project phase/feature name.
   - Agent role and model tier used (`pro` or `flash`).
   - Exact prompt or complete summary of the prompt issued.
   - Specific CSE-301 lab principles enforced (`Lab 1` through `Lab 10`).
   - Exact list of created or modified file paths.
   - Observed `quality-gate` outcomes (and saved report path under `docs/reports/static-analysis/` if generated).
   - Any refinements, splits, or fixes applied during the task.
3. Append the new entry using the exact 8-field template defined in `.agents/rules/prompt-logging.md`.
4. Never fabricate test counts, lint scores, or file paths; record only directly observed outputs.
