"""Unit tests for Two-Stack PlaylistUndoRedoADT (CSE-301 Lab 4 & Lab 8)."""

from dataclasses import FrozenInstanceError
import unittest
from uuid import uuid4

from backend.app.core.exceptions import ValidationError
from backend.app.domain.undo_redo_adt import (
    PlaylistCommand,
    PlaylistUndoRedoADT,
)


class TestPlaylistUndoRedoADT(unittest.TestCase):
    """Verify two-stack undo/redo transitions, bounds, and immutability."""

    def setUp(self) -> None:
        """Create sample track UUIDs and a fresh undo/redo manager."""
        self.a, self.b, self.c = uuid4(), uuid4(), uuid4()
        self.mgr = PlaylistUndoRedoADT(max_depth=3)

    def test_command_is_frozen_immutable(self) -> None:
        """PlaylistCommand value objects cannot be mutated in place."""
        cmd = PlaylistCommand("reorder", (self.a, self.b), (self.b, self.a))
        with self.assertRaises(FrozenInstanceError):
            cmd.action = "hacked"  # type: ignore[misc]

    def test_record_undo_redo_and_redo_clear_on_new_edit(self) -> None:
        """Undo/redo transfer commands; recording a new edit clears redo."""
        c1 = PlaylistCommand("add", (self.a,), (self.a, self.b))
        c2 = PlaylistCommand("reorder", (self.a, self.b), (self.b, self.a))
        self.assertFalse(self.mgr.can_undo())
        self.assertFalse(self.mgr.can_redo())

        self.mgr.record(c1)
        self.mgr.record(c2)
        self.assertTrue(self.mgr.can_undo())
        self.assertEqual(self.mgr.undo(), c2)
        self.assertTrue(self.mgr.can_redo())
        self.assertEqual(self.mgr.redo(), c2)
        self.assertFalse(self.mgr.can_redo())

        self.mgr.undo()
        c3 = PlaylistCommand("rename", (self.a,), (self.a,), "Old", "New")
        self.mgr.record(c3)
        self.assertFalse(self.mgr.can_redo())
        self.assertEqual(self.mgr.undo(), c3)

    def test_max_depth_bound_evicts_oldest_command(self) -> None:
        """Undo stack never exceeds max_depth."""
        cmds = [
            PlaylistCommand(f"op-{i}", (self.a,), (self.b,))
            for i in range(5)
        ]
        for cmd in cmds:
            self.mgr.record(cmd)
        self.assertEqual(self.mgr.undo_depth(), 3)
        popped = [self.mgr.undo() for _ in range(3)]
        self.assertEqual(popped, [cmds[4], cmds[3], cmds[2]])
        self.assertFalse(self.mgr.can_undo())

    def test_empty_undo_and_redo_raise_validation_error(self) -> None:
        """Empty stack operations fail explicitly with ValidationError."""
        with self.assertRaises(ValidationError):
            self.mgr.undo()
        with self.assertRaises(ValidationError):
            self.mgr.redo()
        self.mgr.record(PlaylistCommand("add", (), (self.a,)))
        self.mgr.clear()
        self.assertFalse(self.mgr.can_undo())
        self.assertFalse(self.mgr.can_redo())


if __name__ == "__main__":
    unittest.main()
