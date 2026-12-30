"""RLS-scoped Supabase repository for jam_queue and jam_reactions."""

from typing import Any, cast

from backend.app.core.exceptions import NotFoundError
from backend.app.repositories.supabase_client import SupabaseClientFactory


class JamQueueRepository:
    """Persist collaborative Jam Queue items, votes, and emoji reactions."""

    def __init__(self, factory: SupabaseClientFactory) -> None:
        self._factory = factory

    def list_queue(self, raw_jwt: str, room_id: str) -> list[dict[str, Any]]:
        """List queue rows with joined track details for a Jam Room."""
        client = self._factory.for_user(raw_jwt)
        res = (
            client.table("jam_queue")
            .select("*,tracks(*)")
            .eq("room_id", room_id)
            .order("vote_count", desc=True)
            .order("position", desc=False)
            .execute()
        )
        return cast(list[dict[str, Any]], res.data or [])

    def add_item(
        self, raw_jwt: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Insert a new track item into jam_queue."""
        client = self._factory.for_user(raw_jwt)
        res = client.table("jam_queue").insert(payload).execute()
        rows = cast(list[dict[str, Any]], res.data or [])
        return rows[0]

    def update_votes(
        self, raw_jwt: str, item_id: str, voter_ids: list[str]
    ) -> dict[str, Any]:
        """Persist updated voter_ids array and matching vote_count."""
        client = self._factory.for_user(raw_jwt)
        res = (
            client.table("jam_queue")
            .update({"voter_ids": voter_ids, "vote_count": len(voter_ids)})
            .eq("id", item_id)
            .execute()
        )
        rows = cast(list[dict[str, Any]], res.data or [])
        if not rows:
            raise NotFoundError("Queue item not found.")
        return rows[0]

    def remove_item(self, raw_jwt: str, item_id: str) -> None:
        """Remove a track item from jam_queue."""
        client = self._factory.for_user(raw_jwt)
        client.table("jam_queue").delete().eq("id", item_id).execute()

    def add_reaction(
        self, raw_jwt: str, room_id: str, user_id: str, emoji: str
    ) -> dict[str, Any]:
        """Insert a live emoji reaction into jam_reactions."""
        client = self._factory.for_user(raw_jwt)
        row = {"room_id": room_id, "user_id": user_id, "emoji": emoji}
        res = client.table("jam_reactions").insert(row).execute()
        rows = cast(list[dict[str, Any]], res.data or [])
        return rows[0] if rows else row

    def list_recent_reactions(
        self, raw_jwt: str, room_id: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        """List recent reactions in a Jam Room."""
        client = self._factory.for_user(raw_jwt)
        res = (
            client.table("jam_reactions")
            .select("id,room_id,user_id,emoji,created_at")
            .eq("room_id", room_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return cast(list[dict[str, Any]], res.data or [])
