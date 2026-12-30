"""Unit tests for LoginLockoutTracker brute-force protection."""

import unittest

from backend.app.core.exceptions import RateLimitError
from backend.app.core.lockout import LoginLockoutTracker


class TestLoginLockoutTracker(unittest.TestCase):
    """Verify 5-failure 15-minute lockout and reset semantics."""

    def setUp(self) -> None:
        """Create tracker with deterministic fake clock."""
        self.now = 5000.0
        self.tracker = LoginLockoutTracker(clock=lambda: self.now)
        self.key = LoginLockoutTracker.build_key(
            "  User@Example.COM ", "127.0.0.1"
        )

    def test_build_key_normalizes_email_and_ip(self) -> None:
        """Key normalizes email case and trims whitespace."""
        self.assertEqual(self.key, "user@example.com:127.0.0.1")

    def test_locks_after_five_failures_and_expires_after_15_min(self) -> None:
        """Fifth consecutive failure locks key for 900 seconds."""
        for _ in range(4):
            self.tracker.record_failure(self.key)
            self.tracker.assert_not_locked(self.key)

        self.tracker.record_failure(self.key)
        with self.assertRaises(RateLimitError) as ctx:
            self.tracker.assert_not_locked(self.key)
        self.assertEqual(ctx.exception.status_code, 429)

        self.now += 901.0
        self.tracker.assert_not_locked(self.key)

    def test_reset_clears_lockout_and_isolates_other_keys(self) -> None:
        """Reset clears failure state; distinct keys stay independent."""
        other_key = LoginLockoutTracker.build_key("other@example.com", "1.1.1")
        for _ in range(5):
            self.tracker.record_failure(self.key)
        self.tracker.assert_not_locked(other_key)

        self.tracker.reset(self.key)
        self.tracker.assert_not_locked(self.key)


if __name__ == "__main__":
    unittest.main()
