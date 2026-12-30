"""RLS-scoped repository for the caller's public.search_history rows."""

from typing import Any
from uuid import UUID

import httpx
from postgrest.exceptions import APIError

from backend.app.core.exceptions import NotFoundError, ValidationError
from backend.app.core.provider_exceptions import DatabaseError
from backend.app.repositories.supabase_client import SupabaseClientFactory

MAX_QUERY_LEN: int = 120
MAX_LIST: int = 50


class SearchHistoryRepository:
    """CRUD for search history using only the caller's JWT (never admin)."""

    def __init__(self, factory: SupabaseClientFactory) -> None:
        """Store the client factory (only for_user is ever used)."""
        self._factory = factory

    def list_recent(
        self, raw_jwt: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        """Return the caller's newest history rows (limit capped at 50)."""
        cap = max(1, min(limit, MAX_LIST))
        try:
            res = (self._factory.for_user(raw_jwt).table("search_history")
                   .select("id,query,created_at")
                   .order("created_at", desc=True).limit(cap).execute())
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Failed to load search history.") from exc
        rows = res.data if isinstance(res.data, list) else []
        return [row for row in rows if isinstance(row, dict)]

    def record_query(self, raw_jwt: str, user_id: UUID, query: str) -> None:
        """Trim, validate, de-duplicate, and insert one search query.

        Raises:
            ValidationError: If the trimmed query is empty or > 120 chars.
            DatabaseError: If PostgREST access fails.
        """
        text = query.strip()
        if not 1 <= len(text) <= MAX_QUERY_LEN:
            raise ValidationError("Search query must be 1-120 characters.")
        client, uid = self._factory.for_user(raw_jwt), str(user_id)
        try:
            client.table("search_history").delete().eq(
                "user_id", uid).eq("query", text).execute()
            client.table("search_history").insert(
                {"user_id": uid, "query": text}).execute()
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Failed to save search history.") from exc

    def delete_entry(self, raw_jwt: str, entry_id: UUID) -> None:
        """Delete one entry; RLS-hidden or missing rows raise NotFound."""
        try:
            res = (self._factory.for_user(raw_jwt).table("search_history")
                   .delete().eq("id", str(entry_id)).execute())
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Failed to delete search entry.") from exc
        if not res.data:
            raise NotFoundError("Search history entry not found.")

    def clear_all(self, raw_jwt: str, user_id: UUID) -> None:
        """Delete every history row belonging to the caller."""
        try:
            (self._factory.for_user(raw_jwt).table("search_history")
             .delete().eq("user_id", str(user_id)).execute())
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Failed to clear search history.") from exc
