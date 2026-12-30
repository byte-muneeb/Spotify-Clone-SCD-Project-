# Security Architecture & Threat Model — Spotify Web Clone

## 1. Trust Boundaries & Defense-in-Depth

```mermaid
flowchart LR
    Browser["Untrusted Client Browser"] -->|"HTTPS + Bearer JWT"| Perimeter["API Perimeter: Security Headers, CORS, Rate Limiter"]
    Perimeter --> Auth["JWT Verifier (Signature, exp, aud, iss)"]
    Auth -->|"AuthenticatedUser"| App["FastAPI Routers, Services, Validators"]
    App -->|"Anon Key + Caller JWT"| RLS["Supabase RLS Boundary (User-Scoped Tables)"]
    App -->|"Service Role (Catalog Upsert Only)"| Cat["Supabase tracks Table"]
    App -->|"SSRF URL Allowlist"| Ext["Audius / Jamendo HTTPS APIs"]
```

---

## 2. STRIDE Threat Model

| Category | Threat Vector | Target | Implemented Control | Verification |
| :--- | :--- | :--- | :--- | :--- |
| **Spoofing** | Forged JWT, expired token, or client-supplied `user_id` impersonating another listener | FastAPI protected endpoints | `jwt_verifier.py` checks crypto signature (JWKS / `SUPABASE_JWT_SECRET`), `exp`, `aud="authenticated"`, `iss`. `user_id` is read strictly from `AuthenticatedUser` dependency. | `test_auth_jwt.py` |
| **Tampering** | Cross-user playlist/queue modification, Jam Room playback hijacking, SQL injection | Postgres tables, Jam Room state | 100% Supabase RLS + user-JWT PostgREST queries; `JamRbacPolicy` server checks; Pydantic `extra="forbid"`; parameterized SDK queries only. | `test_rls_isolation.py`, `test_jam_rbac.py` |
| **Repudiation** | Unattributed destructive actions or credential stuffing without audit trail | Auth & Jam Room actions | Structured `logging` with `RedactingFormatter` recording `user_id` (not secrets), action, and timestamp for auth lockouts, playlist deletes, and Jam kicks/handoffs. | `test_security_logging.py` |
| **Info Disclosure** | Leaking Bearer tokens/keys in logs, exposing private playlists, stack traces in 500s | Logs, API error payloads, `playlists` | `RedactingFormatter` strips JWTs/keys; global exception handler returns sanitized error JSON without tracebacks; RLS blocks private playlists (`is_public = false`). | `test_exceptions_and_logging.py` |
| **Denial of Service** | Brute-force login flooding, external API search spam, Jam reaction spam | `/auth`, `/search`, `/jam` | Sliding-window `RateLimiter` (`429` + `Retry-After`) + `LoginLockoutTracker` (5 failures -> 15m lock) + 3x bounded retry timeouts (`5s`). | `test_rate_limiter.py` |
| **Elevation of Privilege** | Listener self-promoting to Jam `host`/`co_host` via direct Supabase REST API or FastAPI | `jam_participants`, `tracks` | Postgres `prevent_jam_role_escalation` trigger + `jam_participants` RLS INSERT restricted to `role = 'listener'` + FastAPI `JamRbacPolicy` + `service_role` isolated from user endpoints. | `test_jam_rbac.py`, RLS policy checks |

---

## 3. Mandatory Security Controls (7 Non-Negotiable Pillars)

### 3.1 Authentication & JWT Verification
- **Frontend:** Uses Supabase Auth PKCE flow (`flowType: "pkce"`). Tokens are managed by Supabase JS SDK and attached as `Authorization: Bearer <access_token>` to FastAPI calls.
- **Backend (`core/jwt_verifier.py`, `core/dependencies.py`):**
  - Validates token header/signature using Supabase JWKS (`ES256`/`RS256`, cached in memory with TTL) or configured `SUPABASE_JWT_SECRET` (`HS256`), verifying `exp`, `aud == "authenticated"`, and `iss == f"{SUPABASE_URL}/auth/v1"`.
  - Extracts immutable `AuthenticatedUser(user_id: UUID, email: str, raw_jwt: str)`.
  - `user_id` is **never** accepted from request JSON bodies, path params, or query strings for ownership checks.

### 3.2 Row Level Security (RLS) & Client Key Separation
- All 12 Supabase tables have `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` with explicit `SELECT`, `INSERT`, `UPDATE`, and `DELETE` policies.
- **User-Scoped Repositories (`SupabaseClientFactory.for_user(raw_jwt)`):** Instantiates a request-scoped Supabase/PostgREST client configured with `SUPABASE_ANON_KEY` and the caller's `Authorization: Bearer <raw_jwt>` header. Postgres enforces `auth.uid()` natively on every query.
- **Service-Role Isolation (`SupabaseClientFactory.for_catalog_admin()`):** Uses `SUPABASE_SERVICE_ROLE_KEY` **exclusively** inside `TrackRepository.upsert_catalog_tracks()` (lazy caching / seeding) after SSRF URL validation—never inside user-facing CRUD repositories.

### 3.3 SSRF & URL Allowlisting (`core/url_validator.py`)
Every external `stream_url`, `artwork_url`, and `avatar_url` is validated before storage or API response:
- Scheme MUST be `https` (reject `http`, `file`, `javascript`, `data`, `ftp`).
- Reject embedded `username:password@` authority info and non-443 explicit ports.
- Resolve hostname format and reject IP literals or hostnames mapping to loopback (`127.0.0.0/8`, `::1`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), link-local (`169.254.0.0/16`, `fe80::/10`), or reserved ranges.
- Hostname MUST match allowlisted suffixes/hosts:
  - Audius: `api.audius.co`, `*.audius.co`, `*.audius.org`, `*.audius-content.org`
  - Jamendo: `api.jamendo.com`, `*.jamendo.com`
  - Supabase Storage (for user avatars if uploaded later): configured `<project>.supabase.co`
- Canonical Audius stream URLs are normalized to `https://api.audius.co/v1/tracks/{provider_track_id}/stream?app_name={AUDIUS_APP_NAME}` to prevent stale/unsafe third-party redirect persistence.

### 3.4 Input Validation & Injection Prevention
- All request DTOs inherit a base Pydantic v2 config: `ConfigDict(extra="forbid", str_strip_whitespace=True)`.
- String lengths, numeric bounds (`duration_ms > 0`, `position_sec >= 0`), UUID formats, and literal enums (`provider`, `role`, `repeat_mode`) are enforced at the schema boundary.
- 100% parameterized Supabase PostgREST/SDK calls (zero `f"SELECT ... {user_input}"` SQL string construction).
- React relies on JSX text auto-escaping; `dangerouslySetInnerHTML` and `eval` are strictly prohibited.

### 3.5 Rate Limiting & Brute-Force Lockout
- **Sliding-Window `RateLimiter` (`core/rate_limiter.py`):** Thread-safe (`threading.Lock`) in-memory window buckets:
  - Auth login/signup endpoints: `10` requests / min / client IP
  - Live external search: `30` requests / min / `user_id`
  - Jam Room create/join: `10` requests / min / `user_id`
  - Jam Room reactions: `20` requests / min / `user_id`
  - Default API endpoints: `120` requests / min / IP
- **`LoginLockoutTracker` (`core/lockout.py`):** Tracks failed sign-ins keyed by `f"{normalized_email}:{client_ip}"`. After `5` consecutive failures within `15` minutes, blocks further attempts for `15` minutes with HTTP `429` and `Retry-After`. Resets cleanly upon successful login.

### 3.6 HTTP Security Headers, CORS & Log Redaction
- **`SecurityHeadersMiddleware` (`core/middleware.py`):** Attaches `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, and `Cache-Control: no-store` on auth/profile responses.
- **CORS:** Strict origin allowlist parsed from `CORS_ALLOWED_ORIGINS` (never `*` with `allow_credentials=True`).
- **Log Hygiene (`core/logging_config.py`):** Custom `RedactingFormatter` masks `Bearer <token>`, JWT prefixes (`eyJ[A-Za-z0-9_-]+...`), `apikey`, `service_role`, and `password` values across all log lines.

### 3.7 Jam Room Authorization & Realtime Channel Security
- Room codes use `secrets.choice` from an unambiguous 32-char uppercase alphanumeric alphabet (`ABCDEFGHJKLMNPQRSTUVWXYZ23456789`, 8 chars = `~40` bits entropy) plus rate-limited joins.
- Every Jam state mutation (`play`, `pause`, `seek`, `switch`, `kick`, `promote`, `handoff`, `end_room`) runs through FastAPI `JamRbacPolicy` before writing to Postgres.
- Broadcast channel names use opaque `jam-room:{room_id}` (UUID) rather than guessable short codes where possible, and Realtime Presence payloads are cross-checked against the authorized `jam_participants` roster rendered in UI.
