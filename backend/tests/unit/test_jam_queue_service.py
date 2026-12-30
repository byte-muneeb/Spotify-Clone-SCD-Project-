"""Unit tests for JamQueueService voting, guest policy, and reactions."""

import unittest
from typing import Any

from backend.app.core.exceptions import AuthorizationError
from backend.app.services.jam_queue_service import JamQueueService


class FakeJamQueueRepo:
    """In-memory stub for JamQueueRepository."""

    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = []
        self.reactions: list[dict[str, Any]] = []

    def list_queue(self, raw_jwt: str, room_id: str) -> list[dict[str, Any]]:
        """Return queue items for room."""
        _ = raw_jwt
        return [i for i in self.items if i["room_id"] == room_id]

    def add_item(
        self, raw_jwt: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Append queue item."""
        _ = raw_jwt
        row = {
            "id": f"q-{len(self.items) + 1}",
            "vote_count": 0,
            "voter_ids": [],
            **payload,
        }
        self.items.append(row)
        return row

    def update_votes(
        self, raw_jwt: str, item_id: str, voter_ids: list[str]
    ) -> dict[str, Any]:
        """Update voter_ids and vote_count for item."""
        _ = raw_jwt
        for item in self.items:
            if item["id"] == item_id:
                item["voter_ids"] = list(voter_ids)
                item["vote_count"] = len(voter_ids)
                return item
        raise KeyError(item_id)

    def remove_item(self, raw_jwt: str, item_id: str) -> None:
        """Delete queue item."""
        _ = raw_jwt
        self.items = [i for i in self.items if i["id"] != item_id]

    def add_reaction(
        self, raw_jwt: str, room_id: str, user_id: str, emoji: str
    ) -> dict[str, Any]:
        """Store reaction."""
        _ = raw_jwt
        row = {"id": f"rx-{len(self.reactions) + 1}", "room_id": room_id,
               "user_id": user_id, "emoji": emoji}
        self.reactions.append(row)
        return row

    def list_recent_reactions(
        self, raw_jwt: str, room_id: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        """Return recent reactions."""
        _ = raw_jwt
        return [r for r in self.reactions if r["room_id"] == room_id][-limit:]


class FakeRoomLookup:
    """Minimal room + member lookup stub for JamQueueService."""

    def __init__(self, allow_guest: bool = True) -> None:
        self.room: dict[str, Any] = {
            "id": "room-1",
            "room_code": "ABCD2345",
            "allow_guest_queue": allow_guest,
            "is_active": True,
        }
        self.roles: dict[str, str] = {"u-host": "host", "u-lis": "listener"}

    def get_by_code(self, raw_jwt: str, code: str) -> dict[str, Any] | None:
        """Return room if code matches."""
        _ = raw_jwt
        return self.room if code == "ABCD2345" else None

    def list_participants(
        self, raw_jwt: str, room_id: str
    ) -> list[dict[str, Any]]:
        """Return participant role rows."""
        _ = raw_jwt
        return [
            {"room_id": room_id, "user_id": uid, "role": role}
            for uid, role in self.roles.items()
        ]


class TestJamQueueService(unittest.TestCase):
    """Verify guest-queue policy, vote toggling, and deterministic sorting."""

    def test_guest_queue_blocked_when_disabled(self) -> None:
        """Listeners receive 403 when allow_guest_queue is False."""
        svc = JamQueueService(
            FakeJamQueueRepo(),  # type: ignore[arg-type]
            FakeRoomLookup(allow_guest=False),  # type: ignore[arg-type]
        )
        with self.assertRaises(AuthorizationError):
            svc.add_track("jwt", "u-lis", "ABCD2345", "track-1")
        added = svc.add_track("jwt", "u-host", "ABCD2345", "track-1")
        self.assertEqual(added["track_id"], "track-1")

    def test_vote_toggle_and_sort_order(self) -> None:
        """Upvote prevents duplicate voters and sorts votes DESC, pos ASC."""
        svc = JamQueueService(
            FakeJamQueueRepo(),  # type: ignore[arg-type]
            FakeRoomLookup(allow_guest=True),  # type: ignore[arg-type]
        )
        q1 = svc.add_track("jwt", "u-host", "ABCD2345", "t-1")
        q2 = svc.add_track("jwt", "u-lis", "ABCD2345", "t-2")
        voted = svc.toggle_vote("jwt", "u-lis", "ABCD2345", str(q2["id"]))
        self.assertEqual(voted["vote_count"], 1)
        ordered = svc.list_queue("jwt", "ABCD2345")
        self.assertEqual(ordered[0]["id"], q2["id"])
        self.assertEqual(ordered[1]["id"], q1["id"])
        unvoted = svc.toggle_vote("jwt", "u-lis", "ABCD2345", str(q2["id"]))
        self.assertEqual(unvoted["vote_count"], 0)


if __name__ == "__main__":
    unittest.main()
