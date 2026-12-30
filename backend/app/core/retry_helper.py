"""Reusable bounded-retry helper with exponential backoff (Lab 6)."""

from collections.abc import Callable
import json
import time
from typing import TypeVar

import httpx

from backend.app.core.exceptions import ValidationError
from backend.app.core.provider_exceptions import (
    ExternalProviderError,
    ProviderTimeoutError,
)


T = TypeVar("T")
_RETRYABLE_ERRORS: tuple[type[Exception], ...] = (
    ProviderTimeoutError,
    ExternalProviderError,
    httpx.TimeoutException,
    httpx.HTTPError,
    json.JSONDecodeError,
)


def execute_with_retry(
    fn: Callable[[], T],
    attempts: int = 3,
    backoff_sec: float = 0.5,
    sleeper: Callable[[float], None] = time.sleep,
) -> T:
    """Execute fn with bounded retries and exponential backoff on I/O errors.

    Args:
        fn (Callable[[], T]): Zero-argument callable executing external I/O.
        attempts (int): Maximum attempts (>= 1).
        backoff_sec (float): Base delay in seconds (0 disables sleeping).
        sleeper (Callable[[float], None]): Sleep function (injectable in test).

    Returns:
        T: Successful return value from fn.

    Raises:
        ValidationError: If attempts < 1 or backoff_sec < 0.
        ProviderTimeoutError: If final exhausted failure is a timeout.
        ExternalProviderError: If final exhausted failure is HTTP/JSON error.
    """
    if attempts < 1 or backoff_sec < 0:
        raise ValidationError("Retry attempts must be >= 1 and backoff >= 0.")

    last_exc: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except _RETRYABLE_ERRORS as exc:
            last_exc = exc
            if attempt < attempts and backoff_sec > 0:
                sleeper(backoff_sec * (2 ** (attempt - 1)))

    if isinstance(last_exc, (httpx.TimeoutException, ProviderTimeoutError)):
        raise ProviderTimeoutError(
            f"Upstream provider timed out after {attempts} attempts."
        ) from last_exc
    raise ExternalProviderError(
        f"Upstream provider failed after {attempts} attempts."
    ) from last_exc
