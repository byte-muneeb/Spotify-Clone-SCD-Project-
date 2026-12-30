"""Playlist CRUD, contiguous reordering, and per-playlist undo/redo."""

from typing import Any
from uuid import UUID

from backend.app.core.exceptions import AuthorizationError
from backend.app.core.jwt_verifier import AuthenticatedUser as User
from backend.app.domain import playlist_ops as ops
from backend.app.domain.undo_redo_adt import PlaylistCommand as Cmd
from backend.app.domain.undo_redo_adt import PlaylistUndoRedoADT as Stack
from backend.app.repositories.playlist_repository import PlaylistRepository

Row = dict[str, Any]


class PlaylistService:
    """Orchestrates playlist mutations with ownership checks and undo/redo."""

    def __init__(self, repo: PlaylistRepository) -> None:
        """Compose PlaylistRepository and per-playlist undo stacks."""
        self._repo = repo
        self._stacks: dict[UUID, Stack] = {}

    def _owned(self, user: User, pid: UUID) -> Row:
        """Load playlist and assert the caller is its verified owner."""
        row = self._repo.get_with_tracks(user.raw_jwt, pid)
        if str(row.get("owner_id")) != str(user.user_id):
            raise AuthorizationError("Only the playlist owner may edit it.")
        return row

    def _commit(
        self, user: User, pid: UUID, act: str, b: list[UUID], a: list[UUID]
    ) -> Row:
        """Persist new track order, push undo command, and return playlist."""
        self._repo.replace_track_order(user.raw_jwt, pid, a)
        cmd = Cmd(act, tuple(b), tuple(a))
        self._stacks.setdefault(pid, Stack()).record(cmd)
        return self._repo.get_with_tracks(user.raw_jwt, pid)

    def _step(self, user: User, pid: UUID, is_undo: bool) -> Row:
        """Apply one undo or redo transition on an owned playlist."""
        self._owned(user, pid)
        st = self._stacks.setdefault(pid, Stack())
        c = st.undo() if is_undo else st.redo()
        ids = list(c.before_ids if is_undo else c.after_ids)
        name = c.before_name if is_undo else c.after_name
        self._repo.replace_track_order(user.raw_jwt, pid, ids)
        if name is not None:
            return self._repo.update_meta(user.raw_jwt, pid, {"name": name})
        return self._repo.get_with_tracks(user.raw_jwt, pid)

    def list_mine(self, user: User) -> list[Row]:
        """List playlists visible to the authenticated caller."""
        return self._repo.list_mine(user.raw_jwt)

    def get_playlist(self, user: User, pid: UUID) -> Row:
        """Return one playlist and its ordered tracks."""
        return self._repo.get_with_tracks(user.raw_jwt, pid)

    def create(self, user: User, data: Row) -> Row:
        """Create a new playlist owned by the verified caller."""
        return self._repo.create(user.raw_jwt, user.user_id, data)

    def update(self, user: User, pid: UUID, updates: Row) -> Row:
        """Update playlist metadata and record rename commands for undo."""
        cmd = ops.rename_cmd(self._owned(user, pid), updates)
        if cmd is not None:
            self._stacks.setdefault(pid, Stack()).record(cmd)
        return self._repo.update_meta(user.raw_jwt, pid, updates)

    def delete(self, user: User, pid: UUID) -> None:
        """Delete a playlist owned by the caller and clear its undo stack."""
        self._owned(user, pid)
        self._repo.delete(user.raw_jwt, pid)
        self._stacks.pop(pid, None)

    def add_track(self, user: User, pid: UUID, tid: UUID) -> Row:
        """Append track_id to playlist (rejecting duplicates) with undo."""
        b = ops.extract_track_ids(self._owned(user, pid))
        return self._commit(user, pid, "add", b, ops.compute_add(b, tid))

    def remove_track(self, user: User, pid: UUID, tid: UUID) -> Row:
        """Remove track_id while keeping contiguous 0..N-1 positions."""
        b = ops.extract_track_ids(self._owned(user, pid))
        return self._commit(user, pid, "remove", b, ops.compute_remove(b, tid))

    def reorder(self, user: User, pid: UUID, src: int, dst: int) -> Row:
        """Move track from src to dst and record undo snapshot."""
        b = ops.extract_track_ids(self._owned(user, pid))
        return self._commit(user, pid, "reorder", b,
                            ops.compute_reorder(b, src, dst))

    def undo(self, user: User, pid: UUID) -> Row:
        """Revert the most recent playlist edit."""
        return self._step(user, pid, True)

    def redo(self, user: User, pid: UUID) -> Row:
        """Reapply the most recently undone playlist edit."""
        return self._step(user, pid, False)
