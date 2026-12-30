"""Service orchestrating Jam Room lifecycle, RBAC, sync, and handoff."""

from datetime import datetime, timezone
from typing import Any

from backend.app.core.exceptions import AuthorizationError, NotFoundError
from backend.app.domain.jam_rbac import (
    JamRbacPolicy, JamRole, RoomCodeGenerator,
)
from backend.app.repositories.jam_room_repo import JamRoomRepository


class JamRoomService:
    """Coordinate room creation, join, playback sync, roles, and handoff."""

    def __init__(self, repo: JamRoomRepository) -> None:
        self.repo = repo

    def _active_room(self, raw_jwt: str, code: str) -> dict[str, Any]:
        room = self.repo.get_by_code(raw_jwt, code)
        if not room or not room.get("is_active", True):
            raise NotFoundError("Active Jam Room not found.")
        return room

    def _member_role(
        self, raw_jwt: str, room_id: str, user_id: str
    ) -> JamRole:
        for member in self.repo.list_participants(raw_jwt, room_id):
            if str(member["user_id"]) == user_id:
                return JamRole(str(member["role"]))
        raise AuthorizationError("Join the Jam Room first.")

    def create_room(
        self, raw_jwt: str, host_id: str, name: str, allow_guest_queue: bool
    ) -> dict[str, Any]:
        """Create a Jam Room with an 8-char code and register the host."""
        room = self.repo.create_room(
            raw_jwt,
            {
                "room_code": RoomCodeGenerator.generate(),
                "name": name.strip(),
                "host_id": host_id,
                "allow_guest_queue": allow_guest_queue,
            },
        )
        self.repo.upsert_participant(
            raw_jwt, str(room["id"]), host_id, "host"
        )
        return room

    def join_room(
        self, raw_jwt: str, user_id: str, code: str
    ) -> dict[str, Any]:
        """Join an active Jam Room and return snapshot + participants."""
        room = self._active_room(raw_jwt, code)
        room_id = str(room["id"])
        members = self.repo.list_participants(raw_jwt, room_id)
        if not any(str(m["user_id"]) == user_id for m in members):
            role = "host" if str(room["host_id"]) == user_id else "listener"
            self.repo.upsert_participant(raw_jwt, room_id, user_id, role)
        return self.get_snapshot(raw_jwt, code)

    def get_snapshot(self, raw_jwt: str, code: str) -> dict[str, Any]:
        """Return authoritative room snapshot, server_time, and members."""
        room = self._active_room(raw_jwt, code)
        members = self.repo.list_participants(raw_jwt, str(room["id"]))
        return {
            **room,
            "participants": members,
            "server_timestamp": datetime.now(timezone.utc).timestamp(),
        }

    def update_playback(
        self, raw_jwt: str, user_id: str, code: str,
        track_id: str | None, is_playing: bool, position_sec: float,
    ) -> dict[str, Any]:
        """Update playback state after verifying HOST or CO_HOST RBAC."""
        room = self._active_room(raw_jwt, code)
        JamRbacPolicy.assert_can_control_playback(
            self._member_role(raw_jwt, str(room["id"]), user_id)
        )
        fields: dict[str, Any] = {
            "is_playing": is_playing,
            "position_sec": position_sec,
            "playback_updated_at": datetime.now(timezone.utc).isoformat(),
        }
        if track_id is not None:
            fields["current_track_id"] = track_id
        return self.repo.update_playback(raw_jwt, str(room["id"]), fields)

    def change_role(
        self, raw_jwt: str, actor_id: str, code: str, target_id: str, role: str
    ) -> dict[str, Any]:
        """Promote/demote a participant (HOST only)."""
        room = self._active_room(raw_jwt, code)
        JamRbacPolicy.assert_is_host(
            self._member_role(raw_jwt, str(room["id"]), actor_id)
        )
        return self.repo.update_role(raw_jwt, str(room["id"]), target_id, role)
