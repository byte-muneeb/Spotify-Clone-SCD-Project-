"""Vercel Python Serverless entrypoint exporting the FastAPI app."""

from pathlib import Path
import sys

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from backend.app.main import app  # noqa: E402

__all__ = ["app"]
