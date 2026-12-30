"""FastAPI application factory with CORS, security headers, and routers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging_config import configure_logging
from backend.app.core.middleware import (
    SecurityHeadersMiddleware,
    register_exception_handlers,
)
from backend.app.core.service_providers import shutdown_play_event_buffer
from backend.app.routers.discovery import router as discovery_router
from backend.app.routers.health_auth_profile import router as foundation_router
from backend.app.routers.jam_queue import router as jam_queue_router
from backend.app.routers.jam_rooms import router as jam_rooms_router
from backend.app.routers.library import router as library_router
from backend.app.routers.playlists import router as playlists_router
from backend.app.routers.search import router as search_router


@asynccontextmanager
async def _lifespan(_application: FastAPI) -> AsyncIterator[None]:
    """Flush buffered play events cleanly during application shutdown."""
    yield
    shutdown_play_event_buffer()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct and configure the FastAPI application instance.

    Args:
        settings (Settings | None): Optional Settings override for testing.

    Returns:
        FastAPI: Configured ASGI application with security middleware.
    """
    cfg = settings or get_settings()
    configure_logging(cfg.log_level)

    application = FastAPI(
        title=cfg.app_name,
        version="0.1.0",
        lifespan=_lifespan,
    )
    if settings is not None:
        application.dependency_overrides[get_settings] = lambda: cfg

    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    register_exception_handlers(application)

    for router in (
        foundation_router, discovery_router, search_router,
        playlists_router, library_router, jam_rooms_router, jam_queue_router,
    ):
        application.include_router(router, prefix="/api/v1")
    application.include_router(foundation_router, include_in_schema=False)
    return application


app: FastAPI = create_app()
