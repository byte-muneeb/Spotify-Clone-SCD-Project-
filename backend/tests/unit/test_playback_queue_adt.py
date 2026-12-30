"""Unit tests for FIFO PlaybackQueueADT (CSE-301 Lab 8)."""

import unittest

from backend.app.core.exceptions import ValidationError
from backend.app.domain.playback_queue_adt import PlaybackQueueADT
from backend.tests.unit.factories import make_track


class TestPlaybackQueueADT(unittest.TestCase):
    """Verify Creator, Producer, Observer, and Mutator ADT invariants."""

    def setUp(self) -> None:
        """Create sample TrackEntities and an empty queue."""
        self.t1 = make_track("t1")
        self.t2 = make_track("t2")
        self.t3 = make_track("t3")
        self.queue = PlaybackQueueADT()

    def test_fifo_enqueue_dequeue_and_observers(self) -> None:
        """enqueue/dequeue follow strict FIFO; observers do not mutate."""
        self.assertEqual(len(self.queue), 0)
        self.assertIsNone(self.queue.peek_next())
        self.queue.enqueue(self.t1)
        self.queue.enqueue(self.t2)
        self.assertEqual(len(self.queue), 2)
        self.assertEqual(self.queue.peek_next(), self.t1)
        self.assertEqual(list(self.queue), [self.t1, self.t2])
        self.assertEqual(self.queue.dequeue(), self.t1)
        self.assertEqual(self.queue.dequeue(), self.t2)
        self.assertEqual(len(self.queue), 0)

    def test_enqueue_next_and_immutable_snapshot(self) -> None:
        """enqueue_next inserts at head; snapshot returns a frozen tuple."""
        self.queue.enqueue(self.t1)
        self.queue.enqueue_next(self.t2)
        self.queue.enqueue(self.t3)
        snap = self.queue.snapshot()
        self.assertIsInstance(snap, tuple)
        self.assertEqual(snap, (self.t2, self.t1, self.t3))
        self.assertEqual(self.queue.peek_next(), self.t2)

    def test_remove_at_and_bounds_validation(self) -> None:
        """remove_at removes by index and rejects out-of-range indices."""
        queue = PlaybackQueueADT((self.t1, self.t2, self.t3))
        removed = queue.remove_at(1)
        self.assertEqual(removed, self.t2)
        self.assertEqual(queue.snapshot(), (self.t1, self.t3))
        for bad in (-1, 2, 99):
            with self.assertRaises(ValidationError):
                queue.remove_at(bad)

    def test_clear_and_empty_dequeue_raises_validation_error(self) -> None:
        """clear empties queue; dequeuing an empty queue raises error."""
        self.queue.enqueue(self.t1)
        self.queue.clear()
        self.assertEqual(len(self.queue), 0)
        with self.assertRaises(ValidationError):
            self.queue.dequeue()


if __name__ == "__main__":
    unittest.main()
