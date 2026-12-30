"""RLS-scoped Supabase repository for jam_rooms and jam_participants."""

from typing import Any, cast

from backend.app.core.exceptions import NotFoundError
from backend.app.repositories.supabase_client import SupabaseClientFactory

Row = dict[str, Any]
_COLS = (
    "room_id,user_id,role,joined_at,last_seen_at,"
    "profiles(display_name,avatar_url)"
)


def _rows(res: Any) -> list[Row]:
    """Return typed list of dict rows from a Supabase response."""
    return cast(list[Row], res.data or [])


def _first_or_404(res: Any, msg: str) -> Row:
    """Return the first row from a Supabase response or raise NotFoundError."""
    rows = _rows(res)
    if not rows:
        raise NotFoundError(msg)
    return rows[0]


def _attach_profile(row: Row) -> Row:
    """Flatten joined profile fields onto a participant row."""
    prof = row.pop("profiles", None)
    prof = prof[0] if isinstance(prof, list) and prof else prof
    if isinstance(prof, dict):
        row["display_name"] = prof.get("display_name")
        row["avatar_url"] = prof.get("avatar_url")
    return row


class JamRoomRepository:
    """Persist and query Jam Rooms and participants under caller JWT."""

    def __init__(self, factory: SupabaseClientFactory) -> None:
        self._factory = factory

    def _tbl(self, raw_jwt: str, name: str) -> Any:
        return self._factory.for_user(raw_jwt).table(name)

    def create_room(self, raw_jwt: str, payload: Row) -> Row:
        """Insert a new Jam Room owned by the authenticated host."""
        res = self._tbl(raw_jwt, "jam_rooms").insert(payload).execute()
        return _rows(res)[0]

    def get_by_code(self, raw_jwt: str, code: str) -> Row | None:
        """Fetch a Jam Room by its 8-char code."""
        q = self._tbl(raw_jwt, "jam_rooms").select("*").eq("room_code", code)
        rows = _rows(q.limit(1).execute())
        return rows[0] if rows else None

    def upsert_participant(
        self, raw_jwt: str, room_id: str, user_id: str, role: str
    ) -> Row:
        """Insert or update a participant record in jam_participants."""
        row = {"room_id": room_id, "user_id": user_id, "role": role}
        tbl = self._tbl(raw_jwt, "jam_participants")
        rows = _rows(tbl.upsert(row, on_conflict="room_id,user_id").execute())
        return rows[0] if rows else row

    def list_participants(self, raw_jwt: str, room_id: str) -> list[Row]:
        """List room participants with display names ordered by join time."""
        q = self._tbl(raw_jwt, "jam_participants").select(_COLS)
        rows = _rows(q.eq("room_id", room_id).order("joined_at").execute())
        return [_attach_profile(dict(r)) for r in rows]

    def update_playback(self, raw_jwt: str, room_id: str, fields: Row) -> Row:
        """Update playback or settings columns on a Jam Room."""
        q = self._tbl(raw_jwt, "jam_rooms").update(fields).eq("id", room_id)
        return _first_or_404(q.execute(), "Jam room not found.")

    def update_role(
        self, raw_jwt: str, room_id: str, target_user_id: str, role: str
    ) -> Row:
        """Update an existing participant's role."""
        q = self._tbl(raw_jwt, "jam_participants").update({"role": role})
        q = q.eq("room_id", room_id).eq("user_id", target_user_id)
        return _first_or_404(q.execute(), "Participant not found.")

    def remove_participant(
        self, raw_jwt: str, room_id: str, target_user_id: str
    ) -> None:
        """Delete a participant from a Jam Room."""
        tbl = self._tbl(raw_jwt, "jam_participants").delete()
        tbl.eq("room_id", room_id).eq("user_id", target_user_id).execute()

    def transfer_host(
        self, raw_jwt: str, room_id: str, new_host_id: str | None
    ) -> Row:
        """Transfer host ownership or deactivate an empty Jam Room."""
        if new_host_id is None:
            return self.update_playback(raw_jwt, room_id, {"is_active": False})
        self.update_role(raw_jwt, room_id, new_host_id, "host")
        return self.update_playback(raw_jwt, room_id, {"host_id": new_host_id})
