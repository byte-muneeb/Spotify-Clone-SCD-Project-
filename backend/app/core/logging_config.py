"""Structured logging configuration with automatic secret redaction."""

import logging
import re


_BEARER_RE = re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9\-._~+/]+=*")
_JWT_RE = re.compile(
    r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"
)
_KV_RE = re.compile(
    r"(?i)\b(apikey|api_key|service_role|supabase_service_role_key|"
    r"supabase_anon_key|supabase_jwt_secret|password|secret|token)"
    r"(['\"]?\s*[:=]\s*)(?:\"[^\"]*\"|'[^']*'|[^\s,'\"&}]+)"
)


def redact_sensitive_text(text: str) -> str:
    """Mask Bearer tokens, raw JWTs, API keys, and passwords in log text.

    Args:
        text (str): Raw formatted log text.

    Returns:
        str: Sanitized log text with sensitive tokens masked.
    """
    masked = _BEARER_RE.sub(r"\1[REDACTED]", text)
    masked = _JWT_RE.sub("[REDACTED_JWT]", masked)
    return _KV_RE.sub(r"\1\2[REDACTED]", masked)


class RedactingFormatter(logging.Formatter):
    """Log formatter that automatically redacts credentials and JWTs."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record and scrub sensitive values before output.

        Args:
            record (logging.LogRecord): Standard Python log record.

        Returns:
            str: Redacted formatted log line.
        """
        rendered = super().format(record)
        return redact_sensitive_text(rendered)


def configure_logging(level: str = "INFO") -> logging.Logger:
    """Configure application logger with idempotent redacting handler.

    Args:
        level (str): Logging level name such as INFO, WARNING, or DEBUG.

    Returns:
        logging.Logger: Configured application logger instance.
    """
    logger = logging.getLogger("spotify_clone")
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        fmt = "%(asctime)s %(levelname)s %(name)s %(message)s"
        handler.setFormatter(RedactingFormatter(fmt))
        logger.addHandler(handler)
    logger.propagate = False
    return logger
