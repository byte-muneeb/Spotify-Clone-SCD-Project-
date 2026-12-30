---
trigger: glob
globs: "**/backend/**/*.py"
description: "Python 3.11+ FastAPI backend layering, 100-line file limit, PEP8 79-char line limit, PEP 484 types, docstrings, unittest, and env-based config rules."
---

# Backend Python & FastAPI Standards

## Layered Architecture
Enforce strict unidirectional dependency flow:
`routers/` -> `services/` -> `repositories/` -> Supabase
- `core/`: App configuration, logging, custom exception hierarchy (`SpotifyAppError`), retry/checkpoint utilities.
- `domain/`: Pure FP helpers, OOP abstractions (`abc.ABC`), and ADTs (Creator/Producer/Observer/Mutator). Zero FastAPI or Supabase imports.
- `schemas/`: Pydantic v2 request/response DTOs and input validation rules.
- `repositories/`: Isolated Supabase data access boundary behind abstract repository interfaces.
- `services/`: Business orchestration, concurrency (`threading` / `multiprocessing`), fault tolerance.
- `routers/`: Thin FastAPI route handlers (HTTP status mapping, dependency injection, schema validation only).

## Hard Limits & Code Style
- **File size:** Maximum **100 total lines** per `.py` file under `backend/app/` (including imports, docstrings, comments, blank lines).
- **Line length:** Maximum **79 characters** per line (`flake8` + `pylint`).
- **Types:** Full PEP 484 type annotations on all parameters and return values (`mypy --strict`, 0 errors).
- **Docstrings:** Complete Google- or NumPy-style docstrings on every module, class, and public function/method documenting parameters, types, formats, and return values.
- **Exception handling:** Catch specific exceptions and chain with `raise ... from exc`. Never use bare `except:` or swallow errors silently.

## Security & Testing
- **Zero hardcoded secrets:** Read all URLs, keys, and tokens from environment variables via `pydantic-settings` / `os.environ`.
- **TDD with `unittest`:** Place unit and integration tests in `backend/tests/unit/` and `backend/tests/integration/` using `unittest.TestCase`, `setUp`, and standard `assert*` methods. Write failing tests before production code.
