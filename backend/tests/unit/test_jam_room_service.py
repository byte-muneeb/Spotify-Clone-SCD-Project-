"""Unit tests for JamRoomService lifecycle, RBAC, and Host Handoff."""

import unittest
from typing import Any

from backend.app.core.exceptions import AuthorizationError, NotFoundError
from backend.app.services.jam_handoff import handoff_or_leave_room
from backend.app.services.jam_room_service import JamRoomService


class FakeJamRoomRepo:
    """In-memory stub for JamRoomRepository."""

    def __init__(self) -> None:
        self.rooms: dict[str, dict[str, Any]] = {}
        self.members: dict[str, list[dict[str, Any]]] = {}

    def create_room(
        self, raw_jwt: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Store room and return row with generated id."""
        _ = raw_jwt
        row = {"id": "room-1", "is_active": True, **payload}
        self.rooms[row["room_code"]] = row
        self.members[row["id"]] = []
        return row

    def get_by_code(self, raw_jwt: str, code: str) -> dict[str, Any] | None:
        """Fetch room by code."""
        _ = raw_jwt
        return self.rooms.get(code)

    def upsert_participant(
        self, raw_jwt: str, room_id: str, user_id: str, role: str
    ) -> dict[str, Any]:
        """Add or update participant in memory."""
        _ = raw_jwt
        items = self.members.setdefault(room_id, [])
        for item in items:
            if item["user_id"] == user_id:
                item["role"] = role
                return item
        entry = {
            "room_id": room_id,
            "user_id": user_id,
            "role": role,
            "joined_at": f"2026-12-20T00:0{len(items)}:00Z",
        }
        items.append(entry)
        return entry

    def list_participants(
        self, raw_jwt: str, room_id: str
    ) -> list[dict[str, Any]]:
        """List participants ordered by join time."""
        _ = raw_jwt
        return list(self.members.get(room_id, []))

    def update_playback(
        self, raw_jwt: str, room_id: str, fields: dict[str, Any]
    ) -> dict[str, Any]:
        """Update playback state fields on room."""
        _ = raw_jwt
        for room in self.rooms.values():
            if room["id"] == room_id:
                room.update(fields)
                return room
        raise NotFoundError("Room not found.")

    def update_role(
        self, raw_jwt: str, room_id: str, target_user_id: str, role: str
    ) -> dict[str, Any]:
        """Update a participant role."""
        return self.upsert_participant(raw_jwt, room_id, target_user_id, role)

    def remove_participant(
        self, raw_jwt: str, room_id: str, target_user_id: str
    ) -> None:
        """Remove participant from room."""
        _ = raw_jwt
        self.members[room_id] = [
            m for m in self.members.get(room_id, [])
            if m["user_id"] != target_user_id
        ]

    def transfer_host(
        self, raw_jwt: str, room_id: str, new_host_id: str | None
    ) -> dict[str, Any]:
        """Transfer host while current host is still an active member (RLS)."""
        _ = raw_jwt
        for room in self.rooms.values():
            if room["id"] == room_id:
                cur_host = room["host_id"]
                active_ids = {
                    m["user_id"] for m in self.members.get(room_id, [])
                }
                if cur_host not in active_ids:
                    raise AuthorizationError("RLS: host already left room.")
                if new_host_id is None:
                    room["is_active"] = False
                else:
                    room["host_id"] = new_host_id
                    self.upsert_participant(
                        raw_jwt, room_id, new_host_id, "host"
                    )
                return room
        raise NotFoundError("Room not found.")


class TestJamRoomService(unittest.TestCase):
    """Verify room creation, snapshot sync, RBAC, and host handoff."""

    def setUp(self) -> None:
        self.repo = FakeJamRoomRepo()
        self.svc = JamRoomService(self.repo)  # type: ignore[arg-type]

    def test_create_join_and_playback_rbac(self) -> None:
        """Host creates room; listener joins and cannot mutate playback."""
        room = self.svc.create_room("jwt", "u-host", "Chill Room", True)
        code = str(room["room_code"])
        self.svc.join_room("jwt", "u-guest", code)
        with self.assertRaises(AuthorizationError):
            self.svc.update_playback("jwt", "u-guest", code, None, True, 5.0)
        updated = self.svc.update_playback(
            "jwt", "u-host", code, "track-1", True, 12.5
        )
        self.assertTrue(updated["is_playing"])
        self.assertEqual(updated["position_sec"], 12.5)

    def test_host_handoff_prefers_co_host_then_deactivates_empty(self) -> None:
        """Host leave promotes co_host; last member leaving closes room."""
        room = self.svc.create_room("jwt", "u-host", "Party", True)
        code = str(room["room_code"])
        self.svc.join_room("jwt", "u-lis", code)
        self.svc.join_room("jwt", "u-co", code)
        self.svc.change_role("jwt", "u-host", code, "u-co", "co_host")
        after = handoff_or_leave_room(
            self.repo, "jwt", "u-host", code  # type: ignore[arg-type]
        )
        self.assertEqual(after["host_id"], "u-co")
        self.assertTrue(after["is_active"])
        handoff_or_leave_room(
            self.repo, "jwt", "u-lis", code  # type: ignore[arg-type]
        )
        closed = handoff_or_leave_room(
            self.repo, "jwt", "u-co", code  # type: ignore[arg-type]
        )
        self.assertFalse(closed["is_active"])


if __name__ == "__main__":
    unittest.main()
