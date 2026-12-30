"""FastAPI dependency injection providers for auth, rate limit, and lockout."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.core.config import Settings, get_settings
from backend.app.core.exceptions import AuthenticationError
from backend.app.core.jwt_verifier import AuthenticatedUser, JwtVerifier
from backend.app.core.lockout import LoginLockoutTracker
from backend.app.core.rate_limiter import RateLimiter
from backend.app.core.service_providers import (
    get_library_service,
    get_play_event_buffer,
    get_playlist_service,
)

__all__ = [
    "enforce_rate_limit", "get_client_ip", "get_current_user",
    "get_jwt_verifier", "get_library_service", "get_lockout_tracker",
    "get_play_event_buffer", "get_playlist_service", "get_rate_limiter",
]


_BEARER_SCHEME = HTTPBearer(auto_error=False)
_RATE_LIMITER = RateLimiter()
_LOCKOUT_TRACKER = LoginLockoutTracker()


def get_rate_limiter() -> RateLimiter:
    """Return shared sliding-window RateLimiter instance."""
    return _RATE_LIMITER


def get_lockout_tracker() -> LoginLockoutTracker:
    """Return shared LoginLockoutTracker instance."""
    return _LOCKOUT_TRACKER


def get_jwt_verifier(
    settings: Annotated[Settings, Depends(get_settings)],
) -> JwtVerifier:
    """Construct JwtVerifier bound to current application settings."""
    return JwtVerifier(settings=settings)


def get_client_ip(request: Request) -> str:
    """Safely extract caller IP address from FastAPI Request.

    Args:
        request (Request): Incoming FastAPI HTTP request.

    Returns:
        str: Client IP host string or 'unknown'.
    """
    return request.client.host if request.client else "unknown"


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_BEARER_SCHEME)
    ],
    verifier: Annotated[JwtVerifier, Depends(get_jwt_verifier)],
) -> AuthenticatedUser:
    """Verify Bearer JWT and return immutable AuthenticatedUser.

    Raises:
        AuthenticationError: If Bearer credentials are missing or invalid.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Missing Bearer authentication token.")
    return verifier.verify(credentials.credentials)


def enforce_rate_limit(
    scope: str,
    limit: int,
    window_sec: int = 60,
) -> Callable[[Request, RateLimiter], None]:
    """Create a FastAPI dependency enforcing per-IP sliding-window limits.

    Args:
        scope (str): Logical endpoint scope prefix.
        limit (int): Maximum requests permitted in window_sec.
        window_sec (int): Window length in seconds.

    Returns:
        Callable[[Request, RateLimiter], None]: FastAPI dependency callable.
    """
    def _dependency(
        request: Request,
        limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    ) -> None:
        key = f"{scope}:{get_client_ip(request)}"
        limiter.check_limit(key=key, limit=limit, window_sec=window_sec)

    return _dependency
