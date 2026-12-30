"""Provider, database, checkpoint, and Jam Room exception subclasses."""

from backend.app.core.exceptions import SpotifyAppError


class ExternalProviderError(SpotifyAppError):
    """Raised when upstream Audius or Jamendo APIs fail unexpectedly."""

    def __init__(
        self,
        message: str,
        status_code: int = 502,
        error_code: str = "EXTERNAL_PROVIDER_ERROR",
    ) -> None:
        """Initialize HTTP 502 external provider error."""
        super().__init__(
            message, status_code=status_code, error_code=error_code
        )


class ProviderTimeoutError(ExternalProviderError):
    """Raised when an external music provider request times out."""

    def __init__(self, message: str) -> None:
        """Initialize HTTP 504 provider timeout error."""
        super().__init__(
            message, status_code=504, error_code="PROVIDER_TIMEOUT"
        )


class DatabaseError(SpotifyAppError):
    """Raised when Supabase database access fails or is misconfigured."""

    def __init__(self, message: str) -> None:
        """Initialize HTTP 503 database availability error."""
        super().__init__(
            message, status_code=503, error_code="DATABASE_ERROR"
        )


class CheckpointError(SpotifyAppError):
    """Raised when batch seeding checkpoint read or write fails."""

    def __init__(self, message: str) -> None:
        """Initialize HTTP 500 checkpoint recovery error."""
        super().__init__(
            message, status_code=500, error_code="CHECKPOINT_ERROR"
        )


class JamRoomError(SpotifyAppError):
    """Raised on invalid Jam Room state transitions or conflicts."""

    def __init__(self, message: str) -> None:
        """Initialize HTTP 409 Jam Room conflict error."""
        super().__init__(
            message, status_code=409, error_code="JAM_ROOM_ERROR"
        )
