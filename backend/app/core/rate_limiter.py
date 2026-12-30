"""Thread-safe sliding-window in-memory API rate limiter."""

from collections import deque
from collections.abc import Callable
import threading
import time

from backend.app.core.exceptions import RateLimitError, ValidationError


MAX_TRACKED_KEYS: int = 10000


class RateLimiter:
    """Sliding-window rate limiter synchronized with threading.Lock."""

    def __init__(
        self,
        clock: Callable[[], float] | None = None,
    ) -> None:
        """Initialize bounded rate-limit store with optional clock override."""
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = {}
        self._clock = clock or time.monotonic

    def check_limit(
        self,
        key: str,
        limit: int,
        window_sec: int = 60,
    ) -> None:
        """Record request for key or raise RateLimitError if exceeded."""
        if limit < 1 or window_sec < 1:
            raise ValidationError("Rate limit and window must be >= 1.")

        now = self._clock()
        cutoff = now - float(window_sec)
        with self._lock:
            if (
                key not in self._buckets
                and len(self._buckets) >= MAX_TRACKED_KEYS
            ):
                self._buckets.pop(next(iter(self._buckets)), None)
            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(bucket[0] + window_sec - now) + 1)
                raise RateLimitError(
                    message="Too many requests. Please try again shortly.",
                    retry_after_sec=retry_after,
                )
            bucket.append(now)

    def reset(self, key: str | None = None) -> None:
        """Clear a specific key bucket or all tracked buckets."""
        with self._lock:
            if key is None:
                self._buckets.clear()
            else:
                self._buckets.pop(key, None)
