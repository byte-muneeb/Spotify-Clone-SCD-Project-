"""Vercel FastAPI entrypoint exporting the backend ASGI app."""

from backend.app.main import app

__all__ = ["app"]
