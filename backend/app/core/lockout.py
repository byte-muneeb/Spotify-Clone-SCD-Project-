"""Failed-login lockout tracker defending against credential stuffing."""

from collections import deque
from collections.abc import Callable
import threading
import time

from backend.app.core.exceptions import RateLimitError


MAX_FAILED_ATTEMPTS: int = 5
FAILURE_WINDOW_SEC: int = 900
LOCKOUT_DURATION_SEC: int = 900
MAX_TRACKED_KEYS: int = 10000


class LoginLockoutTracker:
    """Tracks consecutive login failures per normalized email and IP."""

    def __init__(
        self,
        clock: Callable[[], float] | None = None,
    ) -> None:
        """Initialize thread-safe lockout tracker with optional clock."""
        self._lock = threading.Lock()
        self._failures: dict[str, deque[float]] = {}
        self._locked_until: dict[str, float] = {}
        self._clock = clock or time.monotonic

    @staticmethod
    def build_key(email: str, client_ip: str) -> str:
        """Return normalized '<email>:<ip>' lockout key."""
        return f"{email.strip().lower()}:{client_ip.strip()}"

    def assert_not_locked(self, key: str) -> None:
        """Raise RateLimitError if key is inside an active lockout window."""
        now = self._clock()
        with self._lock:
            until = self._locked_until.get(key)
            if until is None:
                return
            if until > now:
                remaining = max(1, int(until - now))
                raise RateLimitError(
                    message=(
                        "Too many failed attempts. "
                        f"Try again in {remaining} seconds."
                    ),
                    retry_after_sec=remaining,
                )
            self._locked_until.pop(key, None)

    def record_failure(self, key: str) -> None:
        """Record a failed login and activate 15-min lockout on 5th hit."""
        now = self._clock()
        cutoff = now - float(FAILURE_WINDOW_SEC)
        with self._lock:
            if (
                key not in self._failures
                and len(self._failures) >= MAX_TRACKED_KEYS
            ):
                self._failures.pop(next(iter(self._failures)), None)
            bucket = self._failures.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            bucket.append(now)
            if len(bucket) >= MAX_FAILED_ATTEMPTS:
                if (
                    key not in self._locked_until
                    and len(self._locked_until) >= MAX_TRACKED_KEYS
                ):
                    self._locked_until.pop(
                        next(iter(self._locked_until)), None
                    )
                self._locked_until[key] = now + float(LOCKOUT_DURATION_SEC)
                self._failures.pop(key, None)

    def reset(self, key: str) -> None:
        """Clear failure history and active lockout after valid login."""
        with self._lock:
            self._failures.pop(key, None)
            self._locked_until.pop(key, None)
