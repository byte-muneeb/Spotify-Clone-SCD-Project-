"""Two-Stack PlaylistUndoRedoADT with frozen commands (Labs 4 & 8)."""

from dataclasses import dataclass
from uuid import UUID

from backend.app.core.exceptions import ValidationError


@dataclass(frozen=True)
class PlaylistCommand:
    """Immutable command snapshot capturing before/after playlist state."""

    action: str
    before_ids: tuple[UUID, ...]
    after_ids: tuple[UUID, ...]
    before_name: str | None = None
    after_name: str | None = None


class PlaylistUndoRedoADT:
    """Bounded two-stack undo/redo manager for playlist mutations.

    Rep Invariant:
        ``_undo`` and ``_redo`` are private LIFO stacks bounded by
        ``_max_depth >= 1``; recording a new command clears ``_redo``.
    """

    def __init__(self, max_depth: int = 50) -> None:
        """Creator: initialize bounded empty undo and redo stacks."""
        self._max_depth = max(1, max_depth)
        self._undo: list[PlaylistCommand] = []
        self._redo: list[PlaylistCommand] = []

    def can_undo(self) -> bool:
        """Observer: return True when at least one command can be undone."""
        return bool(self._undo)

    def can_redo(self) -> bool:
        """Observer: return True when at least one command can be redone."""
        return bool(self._redo)

    def undo_depth(self) -> int:
        """Observer: return current number of commands on the undo stack."""
        return len(self._undo)

    def redo_depth(self) -> int:
        """Observer: return current number of commands on the redo stack."""
        return len(self._redo)

    def record(self, cmd: PlaylistCommand) -> None:
        """Mutator: push command to undo, clear redo, and enforce depth cap."""
        self._undo.append(cmd)
        if len(self._undo) > self._max_depth:
            self._undo.pop(0)
        self._redo.clear()

    def undo(self) -> PlaylistCommand:
        """Mutator: pop top undo command onto redo and return it."""
        if not self._undo:
            raise ValidationError("Nothing to undo.")
        cmd = self._undo.pop()
        self._redo.append(cmd)
        return cmd

    def redo(self) -> PlaylistCommand:
        """Mutator: pop top redo command onto undo and return it."""
        if not self._redo:
            raise ValidationError("Nothing to redo.")
        cmd = self._redo.pop()
        self._undo.append(cmd)
        return cmd

    def clear(self) -> None:
        """Mutator: clear both undo and redo stacks."""
        self._undo.clear()
        self._redo.clear()
