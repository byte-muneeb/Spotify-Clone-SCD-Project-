"""FastAPI router for Jam Room collaborative queue, voting, and reactions."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from backend.app.core.dependencies import enforce_rate_limit, get_current_user
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.core.service_providers import (
    get_jam_queue_service, get_jam_room_service,
)
from backend.app.schemas.jam import (
    JamGuestQueueToggleDTO, JamQueueAddDTO, JamReactionDTO, validate_room_code,
)
from backend.app.services.jam_handoff import toggle_guest_queue
from backend.app.services.jam_queue_service import JamQueueService
from backend.app.services.jam_room_service import JamRoomService

router = APIRouter(prefix="/jam/rooms", tags=["jam-queue"])
UserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]
QueueSvcDep = Annotated[JamQueueService, Depends(get_jam_queue_service)]
RoomSvcDep = Annotated[JamRoomService, Depends(get_jam_room_service)]


@router.get("/{code}/queue")
def list_jam_queue(
    code: str, user: UserDep, svc: QueueSvcDep,
) -> list[dict[str, Any]]:
    """Return vote-sorted collaborative queue for a Jam Room."""
    return svc.list_queue(user.raw_jwt, validate_room_code(code))


@router.post("/{code}/queue", status_code=status.HTTP_201_CREATED)
def add_jam_queue_track(
    code: str, body: JamQueueAddDTO, user: UserDep, svc: QueueSvcDep,
) -> dict[str, Any]:
    """Add a track to the Jam Room collaborative queue."""
    return svc.add_track(
        user.raw_jwt, str(user.user_id), validate_room_code(code),
        body.track_id,
    )


@router.post("/{code}/queue/{item_id}/vote")
def vote_jam_queue_item(
    code: str, item_id: str, user: UserDep, svc: QueueSvcDep,
) -> dict[str, Any]:
    """Toggle caller's upvote on a Jam Room queue item."""
    return svc.toggle_vote(
        user.raw_jwt, str(user.user_id), validate_room_code(code), item_id
    )


@router.delete("/{code}/queue/{item_id}", status_code=204)
def remove_jam_queue_item(
    code: str, item_id: str, user: UserDep, svc: QueueSvcDep,
) -> None:
    """Remove a Jam Queue item (HOST or CO_HOST only)."""
    svc.remove_item(
        user.raw_jwt, str(user.user_id), validate_room_code(code), item_id
    )


@router.post(
    "/{code}/reactions", status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit("jam_reactions", 30, 60))],
)
def send_jam_reaction(
    code: str, body: JamReactionDTO, user: UserDep, svc: QueueSvcDep,
) -> dict[str, Any]:
    """Post a rate-limited live emoji reaction."""
    return svc.send_reaction(
        user.raw_jwt, str(user.user_id), validate_room_code(code), body.emoji
    )


@router.patch("/{code}/guest-queue")
def update_guest_queue_policy(
    code: str, body: JamGuestQueueToggleDTO, user: UserDep, svc: RoomSvcDep,
) -> dict[str, Any]:
    """Toggle allow_guest_queue setting (HOST only)."""
    return toggle_guest_queue(
        svc.repo, user.raw_jwt, str(user.user_id),
        validate_room_code(code), body.allow_guest_queue,
    )
