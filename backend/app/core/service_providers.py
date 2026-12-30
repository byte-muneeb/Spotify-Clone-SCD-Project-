"""Shared FastAPI dependency providers for Sprint 4 & 6 services."""

from typing import Annotated

from fastapi import Depends

from backend.app.core.config import Settings, get_settings
from backend.app.repositories.history_repository import HistoryRepository
from backend.app.repositories.jam_queue_repo import JamQueueRepository
from backend.app.repositories.jam_room_repo import JamRoomRepository
from backend.app.repositories.library_repository import LibraryRepository
from backend.app.repositories.playlist_repository import PlaylistRepository
from backend.app.repositories.supabase_client import SupabaseClientFactory
from backend.app.services.jam_queue_service import JamQueueService
from backend.app.services.jam_room_service import JamRoomService
from backend.app.services.library_service import LibraryService
from backend.app.services.play_event_buffer import PlayEventBuffer
from backend.app.services.playlist_service import PlaylistService

_SINGLETONS: dict[str, object] = {}


def get_playlist_service() -> PlaylistService:
    """Return process-wide PlaylistService preserving undo/redo stacks."""
    svc = _SINGLETONS.get("playlist_service")
    if not isinstance(svc, PlaylistService):
        factory = SupabaseClientFactory(get_settings())
        svc = PlaylistService(PlaylistRepository(factory))
        _SINGLETONS["playlist_service"] = svc
    return svc


def get_play_event_buffer() -> PlayEventBuffer:
    """Return process-wide PlayEventBuffer for background play flushes."""
    buf = _SINGLETONS.get("play_event_buffer")
    if not isinstance(buf, PlayEventBuffer):
        factory = SupabaseClientFactory(get_settings())
        buf = PlayEventBuffer(HistoryRepository(factory))
        _SINGLETONS["play_event_buffer"] = buf
    return buf


def get_library_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LibraryService:
    """Build LibraryService bound to request-scoped Settings."""
    factory = SupabaseClientFactory(settings)
    return LibraryService(
        LibraryRepository(factory), HistoryRepository(factory)
    )


def get_jam_room_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> JamRoomService:
    """Build JamRoomService bound to request-scoped Settings."""
    return JamRoomService(JamRoomRepository(SupabaseClientFactory(settings)))


def get_jam_queue_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> JamQueueService:
    """Build JamQueueService bound to request-scoped Settings."""
    factory = SupabaseClientFactory(settings)
    return JamQueueService(
        JamQueueRepository(factory), JamRoomRepository(factory)
    )


def shutdown_play_event_buffer() -> None:
    """Flush and shut down the shared PlayEventBuffer if initialized."""
    buf = _SINGLETONS.pop("play_event_buffer", None)
    if isinstance(buf, PlayEventBuffer):
        buf.shutdown()
