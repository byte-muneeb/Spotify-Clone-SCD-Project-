"""HTTP security headers middleware and sanitized global exception handlers."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.base import (
    BaseHTTPMiddleware,
    RequestResponseEndpoint,
)
from starlette.responses import Response

from backend.app.core.exceptions import SpotifyAppError


_LOGGER = logging.getLogger("spotify_clone")
_NO_STORE_PREFIXES: tuple[str, ...] = (
    "/auth",
    "/profile",
    "/api/v1/auth",
    "/api/v1/profile",
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attaches mandatory HTTP security headers to every API response."""

    @staticmethod
    def apply_headers(path: str, response: Response) -> None:
        """Apply strict browser security headers onto an HTTP response."""
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = (
            "strict-origin-when-cross-origin"
        )
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )
        if not path.startswith(("/docs", "/redoc")):
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
            )
        if path.startswith(_NO_STORE_PREFIXES):
            response.headers["Cache-Control"] = "no-store"

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        """Process request and attach mandatory security response headers."""
        response = await call_next(request)
        self.apply_headers(request.url.path, response)
        return response


def register_exception_handlers(app: FastAPI) -> None:
    """Attach sanitized JSON exception handlers without leaking tracebacks."""
    @app.exception_handler(SpotifyAppError)
    async def _handle_app_error(
        _request: Request, exc: SpotifyAppError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error_code": exc.error_code, "message": exc.message},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        _request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error_code": "VALIDATION_ERROR",
                "message": "Request payload validation failed.",
            },
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        _LOGGER.error("Unhandled exception: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected server error occurred.",
            },
        )
