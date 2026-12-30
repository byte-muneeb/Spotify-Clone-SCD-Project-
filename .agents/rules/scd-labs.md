---
trigger: always_on
description: "CSE-301 Software Construction and Development mandatory lab engineering rules (Labs 1-10) enforced across the Spotify Web Clone project."
---

# CSE-301 Software Construction & Development — Mandatory Lab Invariants

Every feature, module, test, and deliverable in this repository must satisfy all 10 CSE-301 lab standards below.

## Lab 1 — Requirements Engineering & Traceability
- Every feature must trace to a Use Case ID (`UC-xx`), User Story (`US-xx`) with explicit `Given / When / Then` acceptance criteria, Functional/Non-Functional Requirement IDs (`FR-xx` / `NFR-xx`), and an explicit **Error Handling** case in `docs/requirements/`.
- Bonus feature status remains `TBD - Architecture Phase` until approved in `docs/requirements/`.

## Lab 2 — Project Planning & Risk Tracking
- Track milestones, sprint/phase progress, dependencies, and technical risks (with likelihood, impact, and mitigation) in `docs/planning/`.

## Lab 3 — Object-Oriented Design & Repository Boundary
- Apply **Encapsulation** (private `_` attributes with validated properties/methods), **Abstraction** (`abc.ABC` + `@abstractmethod`), **Inheritance & Polymorphism** (method overriding and meaningful dunder operator overloading such as `__eq__`, `__len__`, `__iter__`, `__str__`), and **Composition over Inheritance** when wiring services.
- Isolate all database/storage calls behind a single Repository/Database boundary (`backend/app/repositories/`).
- Maintain Mermaid UML class diagrams in `docs/architecture/` matching the implemented domain/service/repository classes.
- Provide a synthetic test dataset generator in `tools/` for reproducible testing and demos.
- Document every public method's parameters, datatypes, expected formats, and return types in docstrings.

## Lab 4 — Functional Programming
- Keep pure domain calculations side-effect free using immutable data structures (`tuple`, `@dataclass(frozen=True)`), higher-order functions, function composition, lazy generators where appropriate, and declarative `map` / `filter` / `functools.reduce` / comprehensions.

## Lab 5 — Code Quality, Refactoring & Static Analysis
- Enforce strict PEP8 across all Python code:
  - Maximum **79 characters per line**, 4-space indentation, 2 blank lines before top-level definitions.
  - `snake_case` for functions/variables, `PascalCase` for classes, `UPPER_CASE` for constants.
  - Use f-strings (zero `%` formatting), explicit exception chaining (`raise ... from exc`), complete docstrings, and zero dead/unused code.
- Hard file cap: **<= 100 total lines** per application source file (`backend/app/**/*.py`, `frontend/src/**/*.{ts,tsx}`).
- Every feature must pass `flake8`, `pylint` (score **>= 9.0/10**), `mypy` (**0 errors**), and `bandit` (**0 Medium/High issues**).
- Save unmodified static analysis outputs to `docs/reports/static-analysis/` using `run_quality_gate.py --save-report <feature-name>`.

## Lab 6 — Fault Tolerance & Recovery
- Define a custom exception hierarchy rooted at `SpotifyAppError` with specific domain/infrastructure subclasses.
- Validate all external inputs defensively with clear user-facing error messages.
- External/network calls must implement bounded retries (e.g., 3 attempts with backoff delay), catching specific exceptions (timeout, connection, HTTP status, JSON decode) with graceful fallback.
- Long-running or batch jobs must implement Checkpoint & Recovery so interrupted runs resume cleanly without data loss or duplicate records.

## Lab 7 — Concurrency & Parallelism
- Use named `threading.Thread` or `concurrent.futures.ThreadPoolExecutor` with thread-safe synchronization (`threading.Lock`, `queue.Queue`) for I/O-bound background tasks.
- Use `multiprocessing` (with safe IPC such as `multiprocessing.Queue` or `Pool`) for CPU-bound tasks to bypass the GIL.

## Lab 8 — Abstract Data Types (ADTs)
- Implement explicit domain ADTs (e.g., FIFO Playback Queue ADT, Two-Stack Playlist Undo/Redo ADT) hiding internal representation and clearly documenting **Creator**, **Producer**, **Observer**, and **Mutator** operations in docstrings.

## Lab 9 — Test-Driven Development (TDD) & `unittest`
- Strictly follow **Red -> Green -> Refactor**:
  1. Write failing `unittest.TestCase` tests (using `setUp` and standard `assert*` methods) **before** writing production code.
  2. Implement the minimal modular code to pass.
  3. Refactor while keeping tests and static analysis green.

## Lab 10 — GUI & Final Deliverables
- Replicate Spotify Web cleanly in React with explicit **loading**, **empty**, and **error** states on every view, confirmation prompts for destructive actions, accessible color contrast, and the approved bonus feature.
- Record all tool/model names and prompt iterations in `docs/prompt-log.md`, and store final UI verification screenshots in `docs/reports/screenshots/`.
