"""RLS-scoped repository for reading and updating public.profiles."""

from typing import Any
from uuid import UUID

import httpx
from postgrest.exceptions import APIError

from backend.app.core.exceptions import NotFoundError
from backend.app.core.provider_exceptions import DatabaseError
from backend.app.repositories.supabase_client import SupabaseClientFactory


_PROFILE_COLUMNS = (
    "id,email,display_name,avatar_url,created_at,updated_at"
)


class ProfileRepository:
    """Persists user profile reads/updates using caller-scoped JWT clients."""

    def __init__(self, factory: SupabaseClientFactory) -> None:
        """Initialize repository with SupabaseClientFactory.

        Args:
            factory (SupabaseClientFactory): Client factory enforcing RLS.
        """
        self._factory = factory

    def get_profile(self, raw_jwt: str, user_id: UUID) -> dict[str, Any]:
        """Fetch authenticated user's profile row under RLS.

        Args:
            raw_jwt (str): Caller Bearer JWT forwarded to PostgREST.
            user_id (UUID): Verified caller user ID from JWT claims.

        Returns:
            dict[str, Any]: Profile record dictionary.

        Raises:
            NotFoundError: If no profile row matches user_id.
            DatabaseError: If PostgREST or network access fails.
        """
        client = self._factory.for_user(raw_jwt)
        try:
            response = (
                client.table("profiles")
                .select(_PROFILE_COLUMNS)
                .eq("id", str(user_id))
                .limit(1)
                .execute()
            )
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Failed to load user profile.") from exc

        rows = response.data if isinstance(response.data, list) else []
        if not rows or not isinstance(rows[0], dict):
            raise NotFoundError("User profile not found.")
        return dict(rows[0])

    def update_profile(
        self,
        raw_jwt: str,
        user_id: UUID,
        updates: dict[str, Any],
    ) -> dict[str, Any]:
        """Update authenticated user's profile fields under RLS.

        Args:
            raw_jwt (str): Caller Bearer JWT forwarded to PostgREST.
            user_id (UUID): Verified caller user ID from JWT claims.
            updates (dict[str, Any]): Validated column updates.

        Returns:
            dict[str, Any]: Updated profile record dictionary.

        Raises:
            NotFoundError: If target profile does not exist.
            DatabaseError: If PostgREST update fails.
        """
        client = self._factory.for_user(raw_jwt)
        try:
            response = (
                client.table("profiles")
                .update(updates)
                .eq("id", str(user_id))
                .execute()
            )
        except (APIError, httpx.HTTPError, ValueError) as exc:
            raise DatabaseError("Failed to update user profile.") from exc

        rows = response.data if isinstance(response.data, list) else []
        if not rows or not isinstance(rows[0], dict):
            raise NotFoundError("User profile not found.")
        return dict(rows[0])
