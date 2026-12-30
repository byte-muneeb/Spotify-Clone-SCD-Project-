"""Unit tests for JamendoProvider fallback parsing and unset-key safety."""

import unittest
from unittest.mock import MagicMock

import httpx

from backend.app.core.provider_exceptions import (
    ExternalProviderError,
    ProviderTimeoutError,
)
from backend.app.domain.music_provider import MusicProvider
from backend.app.services.jamendo_provider import JamendoProvider


class TestJamendoProvider(unittest.TestCase):
    """Verify Jamendo v3 mapping and graceful unset JAMENDO_CLIENT_ID."""

    def setUp(self) -> None:
        """Create configured and unconfigured offline Jamendo providers."""
        self.mock_http = MagicMock(spec=httpx.Client)
        self.provider = JamendoProvider(
            client_id="jam-demo-id", http_client=self.mock_http
        )
        self.unconfigured = JamendoProvider(
            client_id="", http_client=self.mock_http
        )

    def test_unset_client_id_degrades_gracefully_with_warning(self) -> None:
        """Empty JAMENDO_CLIENT_ID logs warning and returns [] without HTTP."""
        self.assertIsInstance(self.unconfigured, MusicProvider)
        self.assertEqual(self.unconfigured.provider_name, "jamendo")
        self.assertFalse(self.unconfigured.is_configured)
        with self.assertLogs("spotify_clone", level="WARNING") as logs:
            res_search = self.unconfigured.search_tracks("jazz", limit=5)
            res_trend = self.unconfigured.fetch_trending("Jazz", limit=5)
        self.assertEqual(res_search, [])
        self.assertEqual(res_trend, [])
        self.assertTrue(any("JAMENDO_CLIENT_ID" in msg for msg in logs.output))
        self.mock_http.get.assert_not_called()

    def test_parses_valid_jamendo_mp32_results(self) -> None:
        """Valid Jamendo v3 payload maps stream, artwork, tags, and ms."""
        resp = MagicMock(spec=httpx.Response)
        resp.status_code = 200
        resp.json.return_value = {
            "headers": {"status": "success"},
            "results": [
                {
                    "id": "9981",
                    "name": "Sunset Breeze",
                    "artist_name": "Indie Band",
                    "artist_id": "44",
                    "album_name": "Golden Hour",
                    "album_id": "88",
                    "duration": 195,
                    "audio": (
                        "https://mp3d.jamendo.com/download/track/9981/mp32"
                    ),
                    "album_image": "https://usercontent.jamendo.com/88.jpg",
                    "musicinfo": {
                        "tags": {
                            "genres": ["indie"],
                            "vartags": ["relaxing"],
                        }
                    },
                },
                {
                    "id": "9982",
                    "name": "Bad Duration",
                    "artist_name": "Indie Band",
                    "duration": "bad",
                    "audio": "https://mp3d.jamendo.com/track/9982/mp32",
                },
                {
                    "id": "9983",
                    "name": "Dict Tags",
                    "artist_name": "Indie Band",
                    "duration": "120.4",
                    "audio": "https://mp3d.jamendo.com/track/9983/mp32",
                    "musicinfo": {"tags": {"genres": {"bad": 1}}},
                },
            ],
        }
        self.mock_http.get.return_value = resp
        tracks = self.provider.search_tracks("sunset", limit=5)
        self.assertEqual(len(tracks), 2)
        self.assertEqual(tracks[0].provider, "jamendo")
        self.assertEqual(tracks[0].duration_ms, 195000)
        self.assertEqual(tracks[0].meta.genre, "Indie")
        self.assertEqual(tracks[0].meta.mood, "Relaxing")
        self.assertEqual(tracks[1].provider_track_id, "9983")
        self.assertEqual(tracks[1].meta.genre, "Electronic")

    def test_maps_envelope_error_and_timeout_to_provider_errors(self) -> None:
        """Jamendo failed status or timeout raises External/Timeout error."""
        resp = MagicMock(spec=httpx.Response)
        resp.status_code = 200
        resp.json.return_value = {
            "headers": {"status": "failed", "error_message": "bad key"},
            "results": [],
        }
        self.mock_http.get.return_value = resp
        with self.assertRaises(ExternalProviderError):
            self.provider.fetch_trending("Rock", limit=5)

        self.mock_http.get.side_effect = httpx.TimeoutException("timeout")
        with self.assertRaises(ProviderTimeoutError):
            self.provider.fetch_trending("Rock", limit=5)


if __name__ == "__main__":
    unittest.main()
