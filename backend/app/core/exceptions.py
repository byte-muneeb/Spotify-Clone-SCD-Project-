"""Core custom exception hierarchy rooted at SpotifyAppError (Lab 6)."""

from __future__ import annotations


class SpotifyAppError(Exception):
    """Base application exception carrying HTTP status and error code."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: str = "INTERNAL_ERROR",
        headers: dict[str, str] | None = None,
    ) -> None:
        """Initialize base application error.

        Args:
            message (str): Safe user-facing error description.
            status_code (int): HTTP response status code.
            error_code (str): Stable machine-readable error code.
            headers (dict[str, str] | None): Optional HTTP response headers.
        """
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.headers = headers


class ValidationError(SpotifyAppError):
    """Raised when external input fails domain or security validation."""

    def __init__(self, message: str) -> None:
        """Initialize HTTP 422 validation error."""
        super().__init__(
            message, status_code=422, error_code="VALIDATION_ERROR"
        )


class AuthenticationError(SpotifyAppError):
    """Raised when JWT credentials are missing, expired, or invalid."""

    def __init__(self, message: str) -> None:
        """Initialize HTTP 401 authentication error."""
        super().__init__(
            message, status_code=401, error_code="AUTHENTICATION_ERROR"
        )


class AuthorizationError(SpotifyAppError):
    """Raised when an authenticated caller lacks required permissions."""

    def __init__(self, message: str) -> None:
        """Initialize HTTP 403 authorization error."""
        super().__init__(
            message, status_code=403, error_code="AUTHORIZATION_ERROR"
        )


class NotFoundError(SpotifyAppError):
    """Raised when a requested domain resource does not exist."""

    def __init__(self, message: str) -> None:
        """Initialize HTTP 404 not-found error."""
        super().__init__(message, status_code=404, error_code="NOT_FOUND")


class RateLimitError(SpotifyAppError):
    """Raised when a client exceeds rate limits or login lockout."""

    def __init__(self, message: str, retry_after_sec: int = 60) -> None:
        """Initialize HTTP 429 error with Retry-After header."""
        safe_retry = max(1, int(retry_after_sec))
        super().__init__(
            message=message,
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            headers={"Retry-After": str(safe_retry)},
        )
