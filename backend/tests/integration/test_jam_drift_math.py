"""Integration tests for Jam Room 0.4s drift compensation math."""

import unittest

from backend.app.domain.jam_rbac import (
    DRIFT_THRESHOLD_SEC,
    JamSyncSnapshot,
    should_resync,
)


class TestJamDriftMath(unittest.TestCase):
    """Verify 0.4s drift threshold triggers resync only when exceeded."""

    def test_within_threshold_does_not_resync(self) -> None:
        """Drift <= 0.4s avoids micro-seeks."""
        snap = JamSyncSnapshot(
            room_id="r1",
            room_code="ABCD2345",
            current_track_id="t1",
            is_playing=True,
            position_sec=20.0,
            server_timestamp=500.0,
        )
        expected = snap.expected_position(501.0)
        self.assertAlmostEqual(expected, 21.0)
        self.assertFalse(should_resync(expected, 20.65))
        self.assertFalse(should_resync(expected, 21.4))

    def test_beyond_threshold_triggers_resync(self) -> None:
        """Drift > 0.4s triggers corrective seek."""
        self.assertAlmostEqual(DRIFT_THRESHOLD_SEC, 0.4)
        self.assertTrue(should_resync(25.0, 24.5))
        self.assertTrue(should_resync(25.0, 25.41))


if __name__ == "__main__":
    unittest.main()
