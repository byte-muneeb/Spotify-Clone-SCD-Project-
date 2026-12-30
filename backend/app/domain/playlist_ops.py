"""Pure playlist track-order transformation helpers (Labs 4 & 8)."""

from typing import Any
from uuid import UUID

from backend.app.core.exceptions import ValidationError


def extract_track_ids(row: dict[str, Any]) -> list[UUID]:
    """Extract ordered track UUIDs from a playlist_with_tracks dict."""
    return [UUID(str(t["track_id"])) for t in row.get("tracks", [])]


def compute_add(before: list[UUID], tid: UUID) -> list[UUID]:
    """Return new track list with tid appended, rejecting duplicates."""
    if tid in before:
        raise ValidationError("Track is already in this playlist.")
    return [*before, tid]


def compute_remove(before: list[UUID], tid: UUID) -> list[UUID]:
    """Return new track list with tid removed, keeping contiguous order."""
    if tid not in before:
        raise ValidationError("Track is not in this playlist.")
    return [x for x in before if x != tid]


def compute_reorder(before: list[UUID], src: int, dst: int) -> list[UUID]:
    """Move element from src to dst, validating 0..N-1 bounds."""
    if not (0 <= src < len(before) and 0 <= dst < len(before)):
        raise ValidationError("Reorder index out of range.")
    after = list(before)
    after.insert(dst, after.pop(src))
    return after


def rename_cmd(row: dict[str, Any], updates: dict[str, Any]) -> Any:
    """Return a PlaylistCommand if updates renames row, else None."""
    from backend.app.domain.undo_redo_adt import PlaylistCommand
    nm = updates.get("name")
    if nm is None or nm == row["name"]:
        return None
    ids = tuple(extract_track_ids(row))
    return PlaylistCommand("rename", ids, ids, str(row["name"]), str(nm))
