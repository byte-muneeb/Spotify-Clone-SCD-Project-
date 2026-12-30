"""Supabase client factory with per-JWT connection pooling and RLS."""

from collections import OrderedDict
from collections.abc import Callable
import hashlib
from threading import Lock
import time

from supabase import Client, ClientOptions, create_client

from backend.app.core.config import Settings
from backend.app.core.provider_exceptions import DatabaseError

_CACHE_MAX = 64
_CACHE_TTL_SEC = 180.0
_CLIENT_CACHE: OrderedDict[str, tuple[float, Client]] = OrderedDict()
_CACHE_LOCK = Lock()


def _cached_client(key: str, builder: Callable[[], Client]) -> Client:
    """Return a cached keep-alive client or build and store a new one."""
    now = time.monotonic()
    with _CACHE_LOCK:
        entry = _CLIENT_CACHE.get(key)
        if entry is not None and (now - entry[0]) < _CACHE_TTL_SEC:
            _CLIENT_CACHE.move_to_end(key)
            return entry[1]
    client = builder()
    with _CACHE_LOCK:
        _CLIENT_CACHE[key] = (now, client)
        _CLIENT_CACHE.move_to_end(key)
        while len(_CLIENT_CACHE) > _CACHE_MAX:
            _CLIENT_CACHE.popitem(last=False)
    return client


class SupabaseClientFactory:
    """Creates RLS-isolated Supabase clients reusing keep-alive pools."""

    def __init__(self, settings: Settings) -> None:
        """Store runtime Settings for client construction."""
        self._settings = settings

    def for_anon(self) -> Client:
        """Build a stateless anon-key client for public read-only catalog."""
        url = self._settings.supabase_url.strip()
        anon_key = self._settings.supabase_anon_key.strip()
        if not url or not anon_key:
            raise DatabaseError("Anon Supabase client configuration missing.")
        opts = ClientOptions(auto_refresh_token=False, persist_session=False)
        return _cached_client(
            f"anon:{url}", lambda: create_client(url, anon_key, options=opts)
        )

    def for_user(self, raw_jwt: str) -> Client:
        """Build an RLS-enforced client forwarding the caller's Bearer JWT."""
        url = self._settings.supabase_url.strip()
        anon_key = self._settings.supabase_anon_key.strip()
        token = raw_jwt.strip()
        if not url or not anon_key or not token:
            raise DatabaseError("User Supabase client configuration missing.")
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()[:24]
        opts = ClientOptions(
            headers={"Authorization": f"Bearer {token}"},
            auto_refresh_token=False,
            persist_session=False,
        )
        return _cached_client(
            f"user:{url}:{digest}",
            lambda: create_client(url, anon_key, options=opts),
        )

    def for_catalog_admin(self) -> Client:
        """Build isolated service_role client strictly for catalog upserts."""
        url = self._settings.supabase_url.strip()
        service_key = self._settings.supabase_service_role_key.strip()
        if not url or not service_key:
            raise DatabaseError("Admin Supabase client configuration missing.")
        opts = ClientOptions(auto_refresh_token=False, persist_session=False)
        return _cached_client(
            f"admin:{url}",
            lambda: create_client(url, service_key, options=opts),
        )
