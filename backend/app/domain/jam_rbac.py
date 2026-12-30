"""Jam Room RBAC policy, cryptographic room codes, and drift sync math."""

from dataclasses import dataclass
from enum import Enum
import secrets

from backend.app.core.exceptions import AuthorizationError

DRIFT_THRESHOLD_SEC: float = 0.4
_ROOM_ALPHABET: str = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_ROOM_CODE_LEN: int = 8


class JamRole(str, Enum):
    """Role-based access levels inside a Live Synchronized Jam Room."""

    HOST = "host"
    CO_HOST = "co_host"
    LISTENER = "listener"


@dataclass(frozen=True)
class JamSyncSnapshot:
    """Immutable server-timestamped playback state snapshot."""

    room_id: str
    room_code: str
    current_track_id: str | None
    is_playing: bool
    position_sec: float
    server_timestamp: float

    def expected_position(self, now_timestamp: float) -> float:
        """Compute drift-compensated playback position in seconds."""
        if not self.is_playing:
            return max(0.0, self.position_sec)
        elapsed = max(0.0, now_timestamp - self.server_timestamp)
        return max(0.0, self.position_sec + elapsed)


def should_resync(expected_sec: float, local_sec: float) -> bool:
    """Return True when playback drift exceeds the 0.4s threshold."""
    return abs(expected_sec - local_sec) > DRIFT_THRESHOLD_SEC


class RoomCodeGenerator:
    """Cryptographically secure 8-character Jam Room code generator."""

    @staticmethod
    def generate() -> str:
        """Generate an 8-char room code matching ^[A-Z2-9]{8}$."""
        return "".join(
            secrets.choice(_ROOM_ALPHABET) for _ in range(_ROOM_CODE_LEN)
        )


class JamRbacPolicy:
    """Server-side RBAC enforcement for Jam Room mutations."""

    @staticmethod
    def assert_can_control_playback(role: JamRole) -> None:
        """Allow only HOST and CO_HOST to mutate playback state."""
        if role not in (JamRole.HOST, JamRole.CO_HOST):
            raise AuthorizationError(
                "Only the room host or co-host can control playback."
            )

    @staticmethod
    def assert_is_host(role: JamRole) -> None:
        """Allow only HOST to manage roles, kick members, or settings."""
        if role != JamRole.HOST:
            raise AuthorizationError(
                "Only the room host can perform this management action."
            )

    @staticmethod
    def assert_can_add_queue(role: JamRole, allow_guest_queue: bool) -> None:
        """Permit listeners to add queue tracks only when enabled."""
        if role == JamRole.LISTENER and not allow_guest_queue:
            raise AuthorizationError(
                "Guest queue additions are disabled by the host."
            )
