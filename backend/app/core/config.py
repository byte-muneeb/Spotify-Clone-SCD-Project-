"""Environment-driven application configuration using pydantic-settings."""

from functools import lru_cache

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _readable_env_file(path: str = ".env") -> str | None:
    """Return path if readable, else None when missing or sandbox-blocked."""
    try:
        with open(path, encoding="utf-8"):
            return path
    except OSError:
        return None


class Settings(BaseSettings):
    """Typed runtime settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=_readable_env_file(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Spotify Web Clone API"
    log_level: str = "INFO"
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    audius_app_name: str = "cse301-spotify-clone"
    jamendo_client_id: str = ""
    cors_allowed_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        validation_alias=AliasChoices(
            "CORS_ALLOWED_ORIGINS",
            "ALLOWED_ORIGINS",
            "cors_allowed_origins",
            "allowed_origins",
        ),
    )
    rate_limit_per_minute: int = Field(default=120, ge=1, le=10000)
    jwks_cache_ttl_sec: int = Field(default=300, ge=10, le=86400)

    @field_validator("rate_limit_per_minute", mode="before")
    @classmethod
    def default_rate_limit(cls, raw: object) -> object:
        """Use 120 when RATE_LIMIT_PER_MINUTE is unset or blank."""
        return 120 if raw is None or str(raw).strip() == "" else raw

    @field_validator("jwks_cache_ttl_sec", mode="before")
    @classmethod
    def default_jwks_ttl(cls, raw: object) -> object:
        """Use 300 when JWKS_CACHE_TTL_SEC is unset or blank."""
        return 300 if raw is None or str(raw).strip() == "" else raw

    @field_validator("supabase_url", mode="before")
    @classmethod
    def normalize_supabase_url(cls, raw: object) -> str:
        """Strip trailing /rest/v1 or /auth/v1 from pasted project URLs."""
        val = str(raw or "").strip().rstrip("/")
        for suffix in ("/rest/v1", "/auth/v1"):
            if val.endswith(suffix):
                val = val[: -len(suffix)].rstrip("/")
        return val

    @property
    def allowed_origins_list(self) -> list[str]:
        """Return explicit CORS origins with wildcard entries removed."""
        raw = self.cors_allowed_origins.split(",")
        return [
            origin.strip()
            for origin in raw
            if origin.strip() and origin.strip() != "*"
        ]

    @property
    def supabase_issuer(self) -> str:
        """Return expected Supabase Auth JWT issuer URL."""
        base = self.supabase_url.strip().rstrip("/")
        return f"{base}/auth/v1" if base else ""

    @property
    def supabase_jwks_url(self) -> str:
        """Return Supabase Auth JWKS discovery endpoint URL."""
        issuer = self.supabase_issuer
        return f"{issuer}/.well-known/jwks.json" if issuer else ""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
