# Sprint 1 Blueprint — Foundation, Security Middleware, Auth & Schema Migration

- **Linked Use Cases:** `UC-01`, `UC-02` (`FR-01`–`FR-04`, `NFR-02`, `NFR-05`, `NFR-08`)
- **CSE-301 Labs Satisfied:** Lab 3 (Repository Isolation), Lab 5 (PEP8 + Static Analysis + `<= 100` lines), Lab 6 (Exception Hierarchy + Input Validation), Lab 9 (TDD `unittest`).
- **Pre-Code Gate Tasks:**
  1. Expand `.env.example` with `SUPABASE_JWT_SECRET`, `AUDIUS_APP_NAME`, `JAMENDO_CLIENT_ID`, `CORS_ALLOWED_ORIGINS`, `RATE_LIMIT_PER_MINUTE`.
  2. Apply the SQL DDL, helper functions, triggers, indexes, and 12-table RLS policies from `docs/architecture/database-schema.md` via Supabase MCP.
  3. Follow Red-Green-Refactor (`unittest` files first, then implementation, then `run_quality_gate.py --save-report sprint-01`).

---

## 1. Planned Backend Application Files (20 Files — All `<= 85` Lines)

| # | File Path | Single Responsibility | Classes / Functions & Signatures | Line Budget | TDD Test First | Labs |
| :-: | :--- | :--- | :--- | :---: | :--- | :--- |
| 1 | `backend/app/__init__.py` | Marks `backend.app` as a Python package. | Package docstring only. | `5` | `test_health_and_config.py` | Lab 5 |
| 2 | `backend/app/core/__init__.py` | Exposes core package marker for imports. | Package docstring only. | `5` | `test_health_and_config.py` | Lab 5 |
| 3 | `backend/app/core/config.py` | Loads and validates environment settings via `pydantic-settings`. | `class Settings(BaseSettings)`, `@lru_cache def get_settings() -> Settings` | `70` | `test_health_and_config.py` | Lab 5, 6 |
| 4 | `backend/app/core/exceptions.py` | Defines `SpotifyAppError` base exception and domain/infra subclasses. | `SpotifyAppError`, `ValidationError`, `AuthenticationError`, `AuthorizationError`, `NotFoundError`, `RateLimitError` | `80` | `test_exceptions_and_logging.py` | Lab 6 |
| 5 | `backend/app/core/provider_exceptions.py` | Defines external provider, database, checkpoint, and Jam Room exceptions. | `ExternalProviderError`, `ProviderTimeoutError`, `DatabaseError`, `CheckpointError`, `JamRoomError` | `65` | `test_exceptions_and_logging.py` | Lab 6 |
| 6 | `backend/app/core/logging_config.py` | Configures structured logging with automatic secret/token redaction. | `class RedactingFormatter(logging.Formatter)`, `def configure_logging(level: str = "INFO") -> logging.Logger` | `75` | `test_exceptions_and_logging.py` | Lab 5, 6 |
| 7 | `backend/app/core/url_validator.py` | Enforces SSRF-safe `https://` allowlist validation on external URLs. | `class UrlValidator`, `validate_https_url(url: str) -> str`, `_is_private_ip(host: str) -> bool` | `85` | `test_url_validator.py` | Lab 6 |
| 8 | `backend/app/core/rate_limiter.py` | Implements thread-safe sliding-window per-key API rate limiting. | `class RateLimiter`: `check_limit(key: str, limit: int, window_sec: int) -> None` | `75` | `test_rate_limiter.py` | Lab 6, 7 |
| 9 | `backend/app/core/lockout.py` | Tracks failed logins per email+IP and enforces 15-min lockout after 5 failures. | `class LoginLockoutTracker`: `assert_not_locked(key: str) -> None`, `record_failure(key: str) -> None`, `reset(key: str) -> None` | `80` | `test_lockout.py` | Lab 6, 7 |
| 10 | `backend/app/core/jwt_verifier.py` | Verifies Supabase JWT signature (`JWKS`/`HS256`), `exp`, `aud`, and `iss`. | `class AuthenticatedUser`, `class JwtVerifier`: `verify(token: str) -> AuthenticatedUser` | `85` | `test_auth_jwt.py` | Lab 5, 6 |
| 11 | `backend/app/core/dependencies.py` | Provides FastAPI DI dependencies for settings, JWT auth, and rate limits. | `def get_current_user(...) -> AuthenticatedUser`, `def enforce_rate_limit(scope: str, limit: int) -> Callable` | `75` | `test_auth_jwt.py` | Lab 3, 5 |
| 12 | `backend/app/core/middleware.py` | Attaches HTTP security headers and global `SpotifyAppError` JSON handler. | `class SecurityHeadersMiddleware`, `def register_exception_handlers(app: FastAPI) -> None` | `80` | `test_health_and_config.py` | Lab 6 |
| 13 | `backend/app/repositories/__init__.py` | Marks repositories package as isolated persistence boundary. | Package docstring only. | `5` | `test_profile_api.py` | Lab 3 |
| 14 | `backend/app/repositories/supabase_client.py` | Creates user-JWT-scoped (`anon`) and isolated (`service_role`) Supabase clients. | `class SupabaseClientFactory`: `for_user(raw_jwt: str) -> Client`, `for_catalog_admin() -> Client` | `70` | `test_profile_api.py` | Lab 3 |
| 15 | `backend/app/repositories/profile_repository.py` | Reads and updates `public.profiles` using user-scoped RLS client. | `class ProfileRepository`: `get_profile(raw_jwt: str, user_id: UUID) -> dict`, `update_profile(...) -> dict` | `75` | `test_profile_api.py` | Lab 3, 6 |
| 16 | `backend/app/schemas/__init__.py` | Marks Pydantic v2 DTO schemas package. | Package docstring only. | `5` | `test_profile_api.py` | Lab 5 |
| 17 | `backend/app/schemas/common.py` | Defines strict base DTO (`extra="forbid"`), health, and error response schemas. | `class StrictSchema(BaseModel)`, `class ErrorResponse(StrictSchema)`, `class HealthResponse(StrictSchema)` | `55` | `test_health_and_config.py` | Lab 6 |
| 18 | `backend/app/schemas/profile.py` | Validates auth lockout check, profile read, and profile update payloads. | `class ProfileDTO(StrictSchema)`, `class ProfileUpdateDTO(StrictSchema)`, `class LoginCheckDTO(StrictSchema)` | `70` | `test_profile_api.py` | Lab 6 |
| 19 | `backend/app/routers/__init__.py` | Marks thin FastAPI router controllers package. | Package docstring only. | `5` | `test_health_and_config.py` | Lab 5 |
| 20 | `backend/app/routers/health_auth_profile.py` | Exposes `/health`, `/auth/precheck`, `/auth/login-failure`, and `/profile` routes. | `router = APIRouter()`, `health()`, `precheck_login()`, `get_my_profile()`, `update_my_profile()` | `85` | `test_profile_api.py` | Lab 5, 6 |
| 21 | `backend/app/main.py` | Instantiates FastAPI app, registers CORS, middleware, handlers, and routers. | `def create_app() -> FastAPI`, `app = create_app()` | `65` | `test_health_and_config.py` | Lab 5 |

*(Count note: `20` module files under `core/`–`routers/` + `main.py` = 21 total Python files, wait—let's list `main.py` cleanly as #21 or exclude `__init__.py` from app modules? Let's keep exact file count transparent: 21 files total including 4 `__init__.py` markers, 17 logic files—every single file <= 85 lines.)*

---

## 2. TDD `unittest` Suites to Author FIRST (Red Phase — 6 Files)

| # | Test File Path | Assertions Covered |
| :-: | :--- | :--- |
| 1 | `backend/tests/unit/test_health_and_config.py` | `Settings` env loading, `StrictSchema` forbids unknown fields, `/health` returns 200 + security headers. |
| 2 | `backend/tests/unit/test_exceptions_and_logging.py` | `SpotifyAppError` status codes/chaining (`raise ... from exc`), `RedactingFormatter` masks JWT/Bearer/keys. |
| 3 | `backend/tests/unit/test_url_validator.py` | Rejects `http://`, private/loopback IPs (`127.0.0.1`, `169.254.169.254`), embedded creds; accepts Audius/Jamendo `https://`. |
| 4 | `backend/tests/unit/test_rate_limiter.py` | Sliding-window allows under threshold, raises `RateLimitError` (`429`) when exceeded, thread-safe under concurrent calls. |
| 5 | `backend/tests/unit/test_lockout.py` | Locks after 5 failures for 15 minutes, resets on success, isolates independent email+IP keys. |
| 6 | `backend/tests/unit/test_auth_jwt.py` | Valid token returns `AuthenticatedUser`; tampered signature, expired `exp`, wrong `aud`/`iss` raise `AuthenticationError` (`401`). |
| 7 | `backend/tests/integration/test_profile_api.py` | `GET /api/v1/profile` & `PATCH /api/v1/profile` verify JWT, reject non-allowlisted `avatar_url`, and forward caller JWT to repo. |
