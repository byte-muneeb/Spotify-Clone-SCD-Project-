"""Unit tests for search/discovery router API contracts."""

import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.core.dependencies import get_current_user, get_rate_limiter
from backend.app.core.exceptions import NotFoundError
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.core.rate_limiter import RateLimiter
from backend.app.domain.fp_models import HomeShelves, TrackMetrics
from backend.app.main import create_app
from backend.app.routers.wiring import (
    get_catalog_facade,
    get_history_repo,
    get_search_service,
)
from backend.tests.unit.factories import make_track

API = "/api/v1"
CACHE_BODY = {
    "provider": "audius", "provider_track_id": "t1", "title": "Song",
    "artist_name": "Artist", "duration_ms": 180000,
    "stream_url": "https://api.audius.co/v1/tracks/t1/stream",
}


class TestDiscoveryRouters(unittest.TestCase):
    """Verify status codes, strict validation, auth, and rate limits."""

    def setUp(self) -> None:
        """Build the app with mocked services and a fresh limiter."""
        self.user = AuthenticatedUser(
            user_id=uuid4(), email="a@b.co", raw_jwt="caller.jwt"
        )
        self.search, self.history = MagicMock(), MagicMock()
        self.facade = MagicMock()
        self.track = make_track("t1", plays=7)
        self.app = create_app(settings=Settings(
            supabase_url="https://demo.supabase.co", supabase_anon_key="k"
        ))
        over = self.app.dependency_overrides
        limiter = RateLimiter()
        over[get_rate_limiter] = lambda: limiter
        over[get_search_service] = lambda: self.search
        over[get_history_repo] = lambda: self.history
        over[get_catalog_facade] = lambda: self.facade
        self.client = TestClient(self.app)

    def _login(self) -> None:
        """Authenticate requests as the sample user."""
        self.app.dependency_overrides[get_current_user] = lambda: self.user

    def test_routes_require_verified_jwt(self) -> None:
        """Every user-scoped route answers 401 without a Bearer token."""
        for path in ("/search?q=x", "/search/history", "/discovery/home",
                     "/discovery/browse?genre=Rock", "/discovery/artists/a"):
            self.assertEqual(self.client.get(API + path).status_code, 401)
        self.assertEqual(self.client.delete(API + "/search/history")
                         .status_code, 401)

    def test_search_validates_strict_query_bounds(self) -> None:
        """Unknown, empty, or oversized query params fail with 422."""
        self._login()
        for qs in ("q=x&evil=1", "q=", "q=x&limit=51", f"q={'x' * 121}",
                   "q=x&provider=spotify", "limit=5"):
            resp = self.client.get(f"{API}/search?{qs}")
            self.assertEqual(resp.status_code, 422, qs)
        self.search.search.assert_not_called()

    def test_search_returns_dto_and_passes_user_and_spec(self) -> None:
        """Valid search delegates with the verified user and FilterSpec."""
        self._login()
        self.search.search.return_value = ([self.track], "audius", False)
        resp = self.client.get(f"{API}/search?q=lofi&genre=Rock&limit=5")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["provider_used"], "audius")
        self.assertEqual(body["tracks"][0]["provider_track_id"], "t1")
        user, spec, limit = self.search.search.call_args.args
        self.assertEqual((user, spec.query, spec.genre, limit),
                         (self.user, "lofi", "Rock", 5))

    def test_live_search_is_rate_limited(self) -> None:
        """The 31st search within a minute returns 429 + Retry-After."""
        self._login()
        self.search.search.return_value = ([], "cache", False)
        codes = [self.client.get(f"{API}/search?q=x").status_code
                 for _ in range(31)]
        self.assertEqual(codes[:30], [200] * 30)
        last = self.client.get(f"{API}/search?q=x")
        self.assertEqual(codes[30], 429)
        self.assertIn("retry-after", last.headers)

    def test_lazy_cache_validates_payload(self) -> None:
        """Lazy cache rejects extras, bad providers, and insecure URLs."""
        self._login()
        self.search.lazy_cache_track.side_effect = lambda t: t
        ok = self.client.post(f"{API}/tracks/lazy-cache", json=CACHE_BODY)
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["provider_track_id"], "t1")
        bad_bodies = (
            {**CACHE_BODY, "user_id": "x"},
            {**CACHE_BODY, "provider": "spotify"},
            {**CACHE_BODY, "stream_url": "http://api.audius.co/x"},
            {**CACHE_BODY, "stream_url": "https://evil.example.com/x.mp3"},
            {**CACHE_BODY, "stream_url": "https://169.254.169.254/x"},
            {**CACHE_BODY, "duration_ms": 0},
        )
        for body in bad_bodies:
            resp = self.client.post(f"{API}/tracks/lazy-cache", json=body)
            self.assertEqual(resp.status_code, 422, body)

    def test_search_history_crud_scoped_to_caller(self) -> None:
        """History list/delete/clear forward the JWT and token user id."""
        self._login()
        entry = uuid4()
        self.history.list_recent.return_value = [{
            "id": str(entry), "query": "lofi",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }]
        listed = self.client.get(f"{API}/search/history?limit=5")
        self.assertEqual(listed.json()[0]["query"], "lofi")
        self.history.list_recent.assert_called_once_with("caller.jwt", 5)
        gone = self.client.delete(f"{API}/search/history/{entry}")
        self.assertEqual(gone.status_code, 204)
        self.history.delete_entry.assert_called_once_with("caller.jwt", entry)
        bad = self.client.delete(f"{API}/search/history/not-a-uuid")
        self.assertEqual(bad.status_code, 422)
        self.assertEqual(
            self.client.delete(f"{API}/search/history").status_code, 204
        )
        self.history.clear_all.assert_called_once_with(
            "caller.jwt", self.user.user_id
        )

    def test_discovery_endpoints_contract(self) -> None:
        """Home, browse, artist, album, similar return typed payloads."""
        self._login()
        self.facade.get_home_shelves.return_value = HomeShelves(
            trending=(self.track,), genres=("Rock",)
        )
        home = self.client.get(f"{API}/discovery/home").json()
        self.assertEqual(home["genres"], ["Rock"])
        self.assertEqual(len(home["trending"]), 1)
        self.facade.browse.return_value = ((self.track,), "cache")
        browse = self.client.get(f"{API}/discovery/browse?genre=Rock")
        self.assertEqual(browse.json()["provider_used"], "cache")
        self.assertEqual(self.client.get(f"{API}/discovery/browse")
                         .status_code, 422)
        self.assertEqual(self.client.get(
            f"{API}/discovery/browse?genre=Rock&offset=-1").status_code, 422)
        metrics = TrackMetrics(7, 3.0, (("Rock", 1),), (("Artist", 1),))
        self.facade.get_artist_page.return_value = ((self.track,), metrics)
        artist = self.client.get(f"{API}/discovery/artists/Artist").json()
        self.assertEqual(artist["metrics"]["total_plays"], 7)
        self.facade.get_album_page.return_value = ((self.track,), metrics)
        album = self.client.get(f"{API}/discovery/albums/al1").json()
        self.assertEqual(album["album_id"], "al1")
        self.facade.similar_tracks.return_value = (self.track,)
        sim = self.client.get(f"{API}/discovery/tracks/audius/t1/similar")
        self.assertEqual(len(sim.json()["tracks"]), 1)
        self.assertEqual(self.client.get(
            f"{API}/discovery/tracks/spotify/t1/similar").status_code, 422)

    def test_not_found_maps_to_404_and_openapi_registers_routes(self) -> None:
        """Facade NotFoundError becomes 404; OpenAPI lists new routes."""
        self._login()
        self.facade.get_artist_page.side_effect = NotFoundError("nope")
        self.assertEqual(
            self.client.get(f"{API}/discovery/artists/x").status_code, 404
        )
        paths = self.client.get("/openapi.json").json()["paths"]
        for route in ("/api/v1/search", "/api/v1/search/history",
                      "/api/v1/tracks/lazy-cache", "/api/v1/discovery/home",
                      "/api/v1/discovery/browse"):
            self.assertIn(route, paths)


if __name__ == "__main__":
    unittest.main()
