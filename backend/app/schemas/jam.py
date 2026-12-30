"""Strict Pydantic v2 schemas for Jam Room lifecycle, queue, and sync."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.app.core.exceptions import ValidationError

ROOM_CODE_RE = re.compile(r"^[A-Z2-9]{8}$")
EmojiLiteral = Literal["🔥", "❤️", "🎧", "🙌", "✨", "🎵"]


def validate_room_code(code: str) -> str:
    """Normalize and validate an 8-character Jam Room code."""
    normalized = code.strip().upper()
    if not ROOM_CODE_RE.match(normalized):
        raise ValidationError(
            "Room code must be 8 characters using A-Z and 2-9."
        )
    return normalized


class JamRoomCreateDTO(BaseModel):
    """Payload for creating a new Jam Room."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=2, max_length=80)
    allow_guest_queue: bool = True


class JamPlaybackDTO(BaseModel):
    """Payload for Host/Co-Host synchronized playback updates."""

    model_config = ConfigDict(extra="forbid")

    current_track_id: str | None = Field(default=None, max_length=64)
    is_playing: bool
    position_sec: float = Field(..., ge=0.0, le=86400.0)


class JamRoleUpdateDTO(BaseModel):
    """Payload for Host role assignment (co_host or listener)."""

    model_config = ConfigDict(extra="forbid")

    role: Literal["co_host", "listener"]


class JamQueueAddDTO(BaseModel):
    """Payload for adding a cached track to the Jam Room queue."""

    model_config = ConfigDict(extra="forbid")

    track_id: str = Field(..., min_length=1, max_length=64)


class JamReactionDTO(BaseModel):
    """Payload for sending an allow-listed live emoji reaction."""

    model_config = ConfigDict(extra="forbid")

    emoji: EmojiLiteral


class JamGuestQueueToggleDTO(BaseModel):
    """Payload for toggling listener queue permissions."""

    model_config = ConfigDict(extra="forbid")

    allow_guest_queue: bool
