"""Vercel Python Serverless entrypoint exporting the FastAPI app."""

from backend.app.main import app

__all__ = ["app"]
