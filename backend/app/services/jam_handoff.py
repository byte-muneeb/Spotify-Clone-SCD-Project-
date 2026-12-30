"""Host management helpers: kick, guest-queue toggle, and Host Handoff."""

from typing import Any

from backend.app.core.exceptions import AuthorizationError, NotFoundError
from backend.app.domain.jam_rbac import JamRbacPolicy, JamRole
from backend.app.repositories.jam_room_repo import JamRoomRepository


def _active_room(
    repo: JamRoomRepository, raw_jwt: str, code: str
) -> dict[str, Any]:
    room = repo.get_by_code(raw_jwt, code)
    if not room or not room.get("is_active", True):
        raise NotFoundError("Active Jam Room not found.")
    return room


def _assert_host(
    repo: JamRoomRepository, raw_jwt: str, room_id: str, actor_id: str
) -> None:
    for member in repo.list_participants(raw_jwt, room_id):
        if str(member["user_id"]) == actor_id:
            JamRbacPolicy.assert_is_host(JamRole(str(member["role"])))
            return
    raise AuthorizationError("Join the Jam Room first.")


def kick_jam_member(
    repo: JamRoomRepository, raw_jwt: str,
    actor_id: str, code: str, target_id: str,
) -> None:
    """Remove a participant from the Jam Room (HOST only)."""
    room = _active_room(repo, raw_jwt, code)
    room_id = str(room["id"])
    _assert_host(repo, raw_jwt, room_id, actor_id)
    repo.remove_participant(raw_jwt, room_id, target_id)


def toggle_guest_queue(
    repo: JamRoomRepository, raw_jwt: str,
    actor_id: str, code: str, allow_guest_queue: bool,
) -> dict[str, Any]:
    """Toggle listener queue permission (HOST only)."""
    room = _active_room(repo, raw_jwt, code)
    room_id = str(room["id"])
    _assert_host(repo, raw_jwt, room_id, actor_id)
    return repo.update_playback(
        raw_jwt, room_id, {"allow_guest_queue": allow_guest_queue}
    )


def handoff_or_leave_room(
    repo: JamRoomRepository, raw_jwt: str, user_id: str, code: str
) -> dict[str, Any]:
    """Promote longest-tenured successor while host, then remove caller."""
    room = _active_room(repo, raw_jwt, code)
    room_id = str(room["id"])
    if str(room["host_id"]) != user_id:
        repo.remove_participant(raw_jwt, room_id, user_id)
        return room
    others = [
        m for m in repo.list_participants(raw_jwt, room_id)
        if str(m["user_id"]) != user_id
    ]
    co_hosts = [m for m in others if m["role"] == "co_host"]
    nxt = str((co_hosts or others)[0]["user_id"]) if others else None
    updated = repo.transfer_host(raw_jwt, room_id, nxt)
    repo.remove_participant(raw_jwt, room_id, user_id)
    return updated
