"""Unit tests for AudiusProvider parsing, SSRF checks, and error mapping."""

import unittest
from unittest.mock import MagicMock

import httpx

from backend.app.core.exceptions import ValidationError
from backend.app.core.provider_exceptions import (
    ExternalProviderError,
    ProviderTimeoutError,
)
from backend.app.domain.music_provider import MusicProvider
from backend.app.services.audius_provider import AudiusProvider


class TestAudiusProvider(unittest.TestCase):
    """Verify Audius REST API v1 mapping and defensive security checks."""

    def setUp(self) -> None:
        """Create AudiusProvider wired to an offline mocked httpx.Client."""
        self.mock_http = MagicMock(spec=httpx.Client)
        self.provider = AudiusProvider(
            app_name="test-app", http_client=self.mock_http
        )

    def _mock_response(
        self, status: int, payload: object
    ) -> MagicMock:
        """Build mocked httpx.Response returning status and JSON payload."""
        req = httpx.Request("GET", "https://api.audius.co/v1/tracks/search")
        resp = MagicMock(spec=httpx.Response)
        resp.status_code = status
        resp.json.return_value = payload
        if status >= 400:
            resp.raise_for_status.side_effect = httpx.HTTPStatusError(
                "err", request=req, response=resp
            )
        return resp

    def test_inherits_music_provider_and_builds_canonical_stream_url(
        self,
    ) -> None:
        """AudiusProvider is a MusicProvider with canonical stream URLs."""
        self.assertIsInstance(self.provider, MusicProvider)
        self.assertEqual(self.provider.provider_name, "audius")
        stream = self.provider.resolve_stream_url("Zp6ZvE7")
        self.assertEqual(
            stream,
            "https://api.audius.co/v1/tracks/Zp6ZvE7/stream?app_name=test-app",
        )
        with self.assertRaises(ValidationError):
            self.provider.resolve_stream_url("..")

    def test_search_parses_valid_tracks_and_coerces_bad_artwork(self) -> None:
        """Unsafe artwork coerces to None; gated/too-long tracks skipped."""
        payload = {
            "data": [
                {
                    "id": "tr1",
                    "title": "Midnight Pulse",
                    "duration": 200,
                    "genre": "Electronic",
                    "mood": "Energetic",
                    "play_count": 4200,
                    "user": {"id": "u1", "name": "Synth Wave"},
                    "artwork": {
                        "480x480": "https://169.254.169.254/metadata.jpg"
                    },
                },
                {
                    "id": "tr2",
                    "title": "Gated Track",
                    "duration": 180,
                    "is_stream_gated": True,
                    "user": {"id": "u2", "name": "Locked"},
                },
                {
                    "id": "tr3",
                    "title": "Too Long Mix",
                    "duration": 4000,
                    "user": {"id": "u3", "name": "DJ"},
                },
                {
                    "id": "tr4",
                    "title": "Bad Dur",
                    "duration": "N/A",
                    "user": {"id": "u4", "name": "DJ"},
                },
                {
                    "id": "tr5",
                    "title": "Float Dur",
                    "duration": "180.5",
                    "user": {"id": "u5", "name": "DJ"},
                },
            ]
        }
        self.mock_http.get.return_value = self._mock_response(200, payload)
        tracks = self.provider.search_tracks("midnight", limit=5)
        self.assertEqual(len(tracks), 2)
        self.assertEqual(tracks[0].provider_track_id, "tr1")
        self.assertIsNone(tracks[0].meta.artwork_url)
        self.assertEqual(tracks[0].duration_ms, 200000)
        self.assertEqual(tracks[1].provider_track_id, "tr5")
        self.assertEqual(tracks[1].duration_ms, 180000)

    def test_rejects_redirects_and_maps_timeouts_to_provider_errors(
        self,
    ) -> None:
        """3xx redirect and httpx timeouts raise domain provider errors."""
        self.mock_http.get.return_value = self._mock_response(302, {})
        with self.assertRaises(ExternalProviderError):
            self.provider.fetch_trending("Electronic", limit=5)

        self.mock_http.get.side_effect = httpx.TimeoutException("timed out")
        with self.assertRaises(ProviderTimeoutError):
            self.provider.fetch_trending("Electronic", limit=5)


if __name__ == "__main__":
    unittest.main()
