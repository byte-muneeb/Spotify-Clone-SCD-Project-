"""FastAPI router for Jam Room lifecycle, playback sync, roles, and leave."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from backend.app.core.dependencies import enforce_rate_limit, get_current_user
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.core.service_providers import get_jam_room_service
from backend.app.schemas.jam import (
    JamPlaybackDTO, JamRoleUpdateDTO, JamRoomCreateDTO, validate_room_code,
)
from backend.app.services.jam_handoff import (
    handoff_or_leave_room, kick_jam_member,
)
from backend.app.services.jam_room_service import JamRoomService

router = APIRouter(prefix="/jam/rooms", tags=["jam-rooms"])
UserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]
RoomSvcDep = Annotated[JamRoomService, Depends(get_jam_room_service)]


@router.post(
    "", status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit("jam_create", 10, 60))],
)
def create_jam_room(
    body: JamRoomCreateDTO, user: UserDep, svc: RoomSvcDep,
) -> dict[str, Any]:
    """Create a new Live Synchronized Jam Room."""
    return svc.create_room(
        user.raw_jwt, str(user.user_id), body.name, body.allow_guest_queue
    )


@router.get("/{code}")
def get_jam_snapshot(
    code: str, user: UserDep, svc: RoomSvcDep,
) -> dict[str, Any]:
    """Fetch authoritative Jam Room playback snapshot and participants."""
    return svc.get_snapshot(user.raw_jwt, validate_room_code(code))


@router.post(
    "/{code}/join",
    dependencies=[Depends(enforce_rate_limit("jam_join", 20, 60))],
)
def join_jam_room(
    code: str, user: UserDep, svc: RoomSvcDep,
) -> dict[str, Any]:
    """Join an active Jam Room by 8-character code."""
    return svc.join_room(
        user.raw_jwt, str(user.user_id), validate_room_code(code)
    )


@router.post("/{code}/playback")
def sync_jam_playback(
    code: str, body: JamPlaybackDTO, user: UserDep, svc: RoomSvcDep,
) -> dict[str, Any]:
    """Update synchronized room playback (HOST or CO_HOST only)."""
    return svc.update_playback(
        user.raw_jwt, str(user.user_id), validate_room_code(code),
        body.current_track_id, body.is_playing, body.position_sec,
    )


@router.patch("/{code}/roles/{target_id}")
def update_jam_role(
    code: str, target_id: str, body: JamRoleUpdateDTO,
    user: UserDep, svc: RoomSvcDep,
) -> dict[str, Any]:
    """Promote or demote a Jam Room participant (HOST only)."""
    return svc.change_role(
        user.raw_jwt, str(user.user_id), validate_room_code(code),
        target_id, body.role,
    )


@router.delete("/{code}/participants/{target_id}", status_code=204)
def kick_participant(
    code: str, target_id: str, user: UserDep, svc: RoomSvcDep,
) -> None:
    """Kick a participant from the Jam Room (HOST only)."""
    kick_jam_member(
        svc.repo, user.raw_jwt, str(user.user_id),
        validate_room_code(code), target_id,
    )


@router.post("/{code}/leave")
def leave_jam_room(
    code: str, user: UserDep, svc: RoomSvcDep,
) -> dict[str, Any]:
    """Leave a Jam Room, triggering Host Handoff if caller is Host."""
    return handoff_or_leave_room(
        svc.repo, user.raw_jwt, str(user.user_id), validate_room_code(code)
    )
