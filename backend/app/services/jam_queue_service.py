"""Service enforcing Jam Queue guest policy, voting, and reactions."""

from typing import Any

from backend.app.core.exceptions import AuthorizationError, NotFoundError
from backend.app.domain.jam_rbac import JamRbacPolicy, JamRole
from backend.app.repositories.jam_queue_repo import JamQueueRepository
from backend.app.repositories.jam_room_repo import JamRoomRepository


class JamQueueService:
    """Coordinate collaborative queue voting and live emoji reactions."""

    def __init__(
        self, queue_repo: JamQueueRepository, room_repo: JamRoomRepository
    ) -> None:
        self._queue_repo = queue_repo
        self._room_repo = room_repo

    def _active_room(self, raw_jwt: str, code: str) -> dict[str, Any]:
        room = self._room_repo.get_by_code(raw_jwt, code)
        if not room or not room.get("is_active", True):
            raise NotFoundError("Active Jam Room not found.")
        return room

    def _member_role(
        self, raw_jwt: str, room_id: str, user_id: str
    ) -> JamRole:
        for member in self._room_repo.list_participants(raw_jwt, room_id):
            if str(member["user_id"]) == user_id:
                return JamRole(str(member["role"]))
        raise AuthorizationError("Join the Jam Room first.")

    def list_queue(self, raw_jwt: str, code: str) -> list[dict[str, Any]]:
        """Return queue sorted by vote_count DESC, position ASC."""
        room = self._active_room(raw_jwt, code)
        items = self._queue_repo.list_queue(raw_jwt, str(room["id"]))
        return sorted(
            items,
            key=lambda x: (-int(x.get("vote_count", 0)), int(x["position"])),
        )

    def add_track(
        self, raw_jwt: str, user_id: str, code: str, track_id: str
    ) -> dict[str, Any]:
        """Enqueue a track after enforcing allow_guest_queue policy."""
        room = self._active_room(raw_jwt, code)
        room_id = str(room["id"])
        role = self._member_role(raw_jwt, room_id, user_id)
        JamRbacPolicy.assert_can_add_queue(
            role, bool(room.get("allow_guest_queue", True))
        )
        cur = self._queue_repo.list_queue(raw_jwt, room_id)
        pos = max((int(i.get("position", 0)) for i in cur), default=-1) + 1
        return self._queue_repo.add_item(
            raw_jwt,
            {
                "room_id": room_id, "track_id": track_id,
                "added_by": user_id, "position": pos,
            },
        )

    def toggle_vote(
        self, raw_jwt: str, user_id: str, code: str, item_id: str
    ) -> dict[str, Any]:
        """Toggle caller's upvote on a queue item without duplicates."""
        room_id = str(self._active_room(raw_jwt, code)["id"])
        self._member_role(raw_jwt, room_id, user_id)
        items = self._queue_repo.list_queue(raw_jwt, room_id)
        target = next((i for i in items if str(i["id"]) == item_id), None)
        if target is None:
            raise NotFoundError("Queue item not found.")
        voters = [str(v) for v in (target.get("voter_ids") or [])]
        updated = (
            [v for v in voters if v != user_id]
            if user_id in voters
            else [*voters, user_id]
        )
        return self._queue_repo.update_votes(raw_jwt, item_id, updated)

    def remove_item(
        self, raw_jwt: str, user_id: str, code: str, item_id: str
    ) -> None:
        """Remove a queue item (HOST or CO_HOST only)."""
        room_id = str(self._active_room(raw_jwt, code)["id"])
        JamRbacPolicy.assert_can_control_playback(
            self._member_role(raw_jwt, room_id, user_id)
        )
        self._queue_repo.remove_item(raw_jwt, item_id)

    def send_reaction(
        self, raw_jwt: str, user_id: str, code: str, emoji: str
    ) -> dict[str, Any]:
        """Record an allow-listed emoji reaction for a room member."""
        room_id = str(self._active_room(raw_jwt, code)["id"])
        self._member_role(raw_jwt, room_id, user_id)
        return self._queue_repo.add_reaction(raw_jwt, room_id, user_id, emoji)
