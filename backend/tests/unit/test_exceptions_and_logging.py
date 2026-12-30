"""Unit tests for custom exception hierarchy and log secret redaction."""

import logging
import unittest

from backend.app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    RateLimitError,
    SpotifyAppError,
    ValidationError,
)
from backend.app.core.logging_config import (
    RedactingFormatter,
    configure_logging,
    redact_sensitive_text,
)
from backend.app.core.provider_exceptions import (
    CheckpointError,
    DatabaseError,
    ExternalProviderError,
    JamRoomError,
    ProviderTimeoutError,
)


class TestExceptionsAndLogging(unittest.TestCase):
    """Verify Lab 6 exception hierarchy and redacting log formatter."""

    def setUp(self) -> None:
        """Instantiate RedactingFormatter for log tests."""
        self.formatter = RedactingFormatter("%(levelname)s %(message)s")

    def test_exception_status_codes_and_inheritance(self) -> None:
        """All subclasses inherit SpotifyAppError with exact HTTP statuses."""
        cases = [
            (ValidationError("bad input"), 422, "VALIDATION_ERROR"),
            (AuthenticationError("bad jwt"), 401, "AUTHENTICATION_ERROR"),
            (AuthorizationError("denied"), 403, "AUTHORIZATION_ERROR"),
            (NotFoundError("missing"), 404, "NOT_FOUND"),
            (RateLimitError("slow", retry_after_sec=42), 429,
             "RATE_LIMIT_EXCEEDED"),
            (ExternalProviderError("down"), 502, "EXTERNAL_PROVIDER_ERROR"),
            (ProviderTimeoutError("slow"), 504, "PROVIDER_TIMEOUT"),
            (DatabaseError("db"), 503, "DATABASE_ERROR"),
            (CheckpointError("cp"), 500, "CHECKPOINT_ERROR"),
            (JamRoomError("jam"), 409, "JAM_ROOM_ERROR"),
        ]
        for err, expected_status, expected_code in cases:
            self.assertIsInstance(err, SpotifyAppError)
            self.assertEqual(err.status_code, expected_status)
            self.assertEqual(err.error_code, expected_code)
        rl_err = RateLimitError("slow", retry_after_sec=30)
        self.assertEqual(rl_err.headers, {"Retry-After": "30"})

    def test_exception_chaining_preserves_cause(self) -> None:
        """Explicit raise ... from exc preserves __cause__."""
        origin = RuntimeError("root failure")
        with self.assertRaises(DatabaseError) as ctx:
            try:
                raise origin
            except RuntimeError as exc:
                raise DatabaseError("wrapped") from exc
        self.assertIs(ctx.exception.__cause__, origin)

    def test_redacting_formatter_masks_tokens_jwts_and_keys(self) -> None:
        """Bearer tokens, raw JWTs, passwords, and API keys are masked."""
        fake_jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.sig_part_99"
        raw = (
            f"Authorization: Bearer tok_secret_123 "
            f"jwt={fake_jwt} apikey=sb_secret_key "
            f"password=MyPass123! service_role=sr_val"
        )
        record = logging.LogRecord(
            name="test",
            level=logging.WARNING,
            pathname=__file__,
            lineno=1,
            msg=raw,
            args=(),
            exc_info=None,
        )
        rendered = self.formatter.format(record)
        self.assertNotIn("tok_secret_123", rendered)
        self.assertNotIn(fake_jwt, rendered)
        self.assertNotIn("sb_secret_key", rendered)
        self.assertNotIn("MyPass123!", rendered)
        self.assertNotIn("sr_val", rendered)
        self.assertIn("[REDACTED]", rendered)
        self.assertEqual(
            redact_sensitive_text(f"raw {fake_jwt}"),
            "raw [REDACTED_JWT]",
        )
        json_secret = '{"password": "My Spaced Secret!", "apikey": "sb_99"}'
        redacted_json = redact_sensitive_text(json_secret)
        self.assertNotIn("My Spaced Secret!", redacted_json)
        self.assertNotIn("sb_99", redacted_json)
        self.assertIn("[REDACTED]", redacted_json)

    def test_configure_logging_is_idempotent(self) -> None:
        """Calling configure_logging twice does not duplicate handlers."""
        logger = configure_logging("INFO")
        count_first = len(logger.handlers)
        configure_logging("DEBUG")
        self.assertEqual(len(logger.handlers), count_first)


if __name__ == "__main__":
    unittest.main()
