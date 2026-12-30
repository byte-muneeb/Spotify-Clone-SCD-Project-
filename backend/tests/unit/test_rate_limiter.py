"""Unit tests for thread-safe sliding-window RateLimiter."""

from concurrent.futures import ThreadPoolExecutor
import unittest

from backend.app.core.exceptions import RateLimitError
from backend.app.core.rate_limiter import RateLimiter


class TestRateLimiter(unittest.TestCase):
    """Verify RateLimiter window enforcement and thread safety."""

    def setUp(self) -> None:
        """Create RateLimiter backed by deterministic mutable clock."""
        self.now = 1000.0
        self.limiter = RateLimiter(clock=lambda: self.now)

    def test_allows_within_limit_and_blocks_at_threshold(self) -> None:
        """Requests up to limit succeed; next raises RateLimitError 429."""
        for _ in range(3):
            self.limiter.check_limit("search:u1", limit=3, window_sec=60)

        with self.assertRaises(RateLimitError) as ctx:
            self.limiter.check_limit("search:u1", limit=3, window_sec=60)
        self.assertEqual(ctx.exception.status_code, 429)
        self.assertIsNotNone(ctx.exception.headers)
        self.assertIn("Retry-After", ctx.exception.headers or {})

    def test_window_expiration_and_key_isolation(self) -> None:
        """Expired window allows new requests; keys are isolated."""
        self.limiter.check_limit("auth:ip1", limit=1, window_sec=60)
        self.limiter.check_limit("auth:ip2", limit=1, window_sec=60)

        self.now += 61.0
        self.limiter.check_limit("auth:ip1", limit=1, window_sec=60)

    def test_thread_safety_under_concurrent_workers(self) -> None:
        """Exactly N requests pass under concurrent ThreadPoolExecutor load."""
        def _attempt(_idx: int) -> bool:
            try:
                self.limiter.check_limit("burst:k1", limit=5, window_sec=60)
                return True
            except RateLimitError:
                return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(_attempt, range(20)))
        self.assertEqual(sum(outcomes), 5)


if __name__ == "__main__":
    unittest.main()
