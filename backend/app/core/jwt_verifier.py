"""Supabase JWT verifier supporting asymmetric JWKS and HS256 fallback."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Any
from uuid import UUID

import jwt

from backend.app.core.config import Settings
from backend.app.core.exceptions import AuthenticationError


ASYMMETRIC_ALGS: tuple[str, ...] = ("ES256", "RS256")


@lru_cache(maxsize=4)
def _cached_jwks_client(jwks_url: str, ttl_sec: int) -> jwt.PyJWKClient:
    """Return process-cached PyJWKClient keyed by JWKS URL and TTL."""
    return jwt.PyJWKClient(
        uri=jwks_url,
        cache_jwk_set=True,
        lifespan=ttl_sec,
        timeout=5.0,
    )


@dataclass(frozen=True)
class AuthenticatedUser:
    """Immutable verified caller identity extracted from Supabase JWT."""

    user_id: UUID
    email: str
    raw_jwt: str


class JwtVerifier:
    """Verifies Supabase JWT signature, exp, aud, and iss claims."""

    def __init__(
        self,
        settings: Settings,
        jwks_client: jwt.PyJWKClient | None = None,
    ) -> None:
        """Initialize verifier with Settings and optional JWKS override."""
        self._settings = settings
        self._jwks_client = jwks_client

    @property
    def expected_issuer(self) -> str:
        """Return configured Supabase Auth issuer URI."""
        return self._settings.supabase_issuer

    def _get_jwks_client(self) -> jwt.PyJWKClient:
        """Return injected or process-cached PyJWKClient instance."""
        if self._jwks_client is not None:
            return self._jwks_client
        jwks_url = self._settings.supabase_jwks_url
        if not jwks_url:
            raise AuthenticationError("Auth JWKS URL is not configured.")
        return _cached_jwks_client(jwks_url, self._settings.jwks_cache_ttl_sec)

    def _resolve_key_and_algs(self, token: str) -> tuple[Any, list[str]]:
        """Select verification key for ES256/RS256 JWKS or HS256 secret."""
        alg = str(jwt.get_unverified_header(token).get("alg", ""))
        if alg in ASYMMETRIC_ALGS:
            key = self._get_jwks_client().get_signing_key_from_jwt(token).key
            return key, [alg]
        if alg == "HS256" and self._settings.supabase_jwt_secret:
            return self._settings.supabase_jwt_secret, ["HS256"]
        raise AuthenticationError("Unsupported or unconfigured JWT algorithm.")

    def verify(self, token: str) -> AuthenticatedUser:
        """Decode and validate Supabase JWT signature, exp, aud, and iss."""
        cleaned, issuer = token.strip(), self.expected_issuer
        if not cleaned or not issuer:
            raise AuthenticationError("Missing token or auth configuration.")
        try:
            key, algs = self._resolve_key_and_algs(cleaned)
            payload = jwt.decode(
                cleaned,
                key=key,
                algorithms=algs,
                audience="authenticated",
                issuer=issuer,
                options={"require": ["exp", "sub", "aud", "iss"]},
            )
            return AuthenticatedUser(
                user_id=UUID(str(payload["sub"])),
                email=str(payload.get("email") or ""),
                raw_jwt=cleaned,
            )
        except (jwt.PyJWTError, ValueError, KeyError) as exc:
            raise AuthenticationError(
                "Invalid or expired authentication token."
            ) from exc
