"""Thin FastAPI router for likes, follows, buffered play events, and stats."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status

from backend.app.core.dependencies import (
    get_current_user,
    get_library_service,
    get_play_event_buffer,
)
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.schemas.library import (
    FollowToggleDTO,
    LikeToggleDTO,
    ListeningStatsDTO,
    PlayEventDTO,
)
from backend.app.services.library_service import LibraryService
from backend.app.services.play_event_buffer import (
    PlayEventBuffer,
    PlayEventRecord,
)

router = APIRouter(tags=["library"])
_USER = Annotated[AuthenticatedUser, Depends(get_current_user)]
_LIB = Annotated[LibraryService, Depends(get_library_service)]
_BUF = Annotated[PlayEventBuffer, Depends(get_play_event_buffer)]


@router.get("/library/likes")
def list_liked_tracks(user: _USER, service: _LIB) -> list[dict[str, Any]]:
    """Return the authenticated caller's liked tracks."""
    return service.list_likes(user)


@router.post("/library/likes")
def toggle_like_track(
    payload: LikeToggleDTO, user: _USER, service: _LIB
) -> dict[str, bool]:
    """Toggle liked state for a track and return {'liked': bool}."""
    return {"liked": service.toggle_like(user, payload.track_id)}


@router.get("/library/follows")
def list_followed_artists(user: _USER, service: _LIB) -> list[dict[str, Any]]:
    """Return the authenticated caller's followed artists."""
    return service.list_follows(user)


@router.post("/library/follows")
def toggle_follow_artist(
    payload: FollowToggleDTO, user: _USER, service: _LIB
) -> dict[str, bool]:
    """Toggle follow state for an artist and return {'following': bool}."""
    following = service.toggle_follow(
        user, payload.artist_name, payload.provider, payload.artist_id
    )
    return {"following": following}


@router.post("/history/play", status_code=status.HTTP_202_ACCEPTED)
def record_play_event(
    payload: PlayEventDTO, user: _USER, buffer: _BUF
) -> dict[str, bool]:
    """Enqueue a play event onto the thread-safe background buffer."""
    buffer.enqueue(PlayEventRecord(
        raw_jwt=user.raw_jwt,
        user_id=user.user_id,
        track_id=payload.track_id,
        duration_played_ms=payload.duration_played_ms,
    ))
    return {"queued": True}


@router.get("/history/recent")
def list_recent_plays(
    user: _USER, service: _LIB, buffer: _BUF,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> list[dict[str, Any]]:
    """Flush pending events and return caller's recent play history."""
    buffer.flush_now()
    return service.list_recent_plays(user, limit)


@router.get("/stats", response_model=ListeningStatsDTO)
def get_listening_stats(
    user: _USER, service: _LIB, buffer: _BUF
) -> ListeningStatsDTO:
    """Flush pending events and return pure FP listening stats."""
    buffer.flush_now()
    return ListeningStatsDTO.from_entity(service.get_stats(user))
