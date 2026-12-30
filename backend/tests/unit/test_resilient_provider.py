"""Unit tests for Lab 6 bounded retries and Audius -> Jamendo failover."""

import json
import unittest
from unittest.mock import MagicMock

import httpx

from backend.app.core.provider_exceptions import (
    ExternalProviderError,
    ProviderTimeoutError,
)
from backend.app.core.retry_helper import execute_with_retry
from backend.app.domain.music_provider import MusicProvider
from backend.app.domain.track_entity import TrackEntity
from backend.app.services.resilient_provider import ResilientMusicProvider


class TestResilientProviderAndRetry(unittest.TestCase):
    """Verify 3x retries, backoff delays, failover, and degraded fallback."""

    def setUp(self) -> None:
        """Create mocked primary/fallback providers and sample tracks."""
        self.audius_track = TrackEntity(
            provider="audius",
            provider_track_id="a1",
            title="Audius Song",
            artist_name="DJ A",
            duration_ms=180000,
            stream_url="https://api.audius.co/v1/tracks/a1/stream",
        )
        self.jamendo_track = TrackEntity(
            provider="jamendo",
            provider_track_id="j1",
            title="Jamendo Song",
            artist_name="Band J",
            duration_ms=190000,
            stream_url="https://mp3d.jamendo.com/track/j1/mp32",
        )
        self.primary = MagicMock(spec=MusicProvider)
        self.primary.provider_name = "audius"
        self.fallback = MagicMock(spec=MusicProvider)
        self.fallback.provider_name = "jamendo"
        self.fallback.is_configured = True
        self.sleeps: list[float] = []

    def test_execute_with_retry_handles_transient_errors_and_backoff(
        self,
    ) -> None:
        """Retries Timeout, ConnectError, HTTPStatusError, JSONDecodeError."""
        req = httpx.Request("GET", "https://api.audius.co/v1/tracks/trending")
        resp = httpx.Response(503, request=req)
        errors: list[Exception] = [
            httpx.TimeoutException("t1"),
            httpx.ConnectError("c2"),
            httpx.HTTPStatusError("h3", request=req, response=resp),
        ]
        calls = {"n": 0}

        def _flaky() -> str:
            idx = calls["n"]
            calls["n"] += 1
            if idx < 2:
                raise errors[idx]
            return "recovered"

        out = execute_with_retry(
            _flaky, attempts=3, backoff_sec=0.5, sleeper=self.sleeps.append
        )
        self.assertEqual(out, "recovered")
        self.assertEqual(calls["n"], 3)
        self.assertEqual(self.sleeps, [0.5, 1.0])

        def _bad_json() -> str:
            raise json.JSONDecodeError("bad", "{", 0)

        with self.assertRaises(ExternalProviderError):
            execute_with_retry(
                _bad_json, attempts=3, backoff_sec=0.0
            )

    def test_failover_from_audius_to_jamendo_after_three_retries(
        self,
    ) -> None:
        """Primary failing 3x fails over cleanly to Jamendo fallback."""
        self.primary.search_tracks.side_effect = ProviderTimeoutError("slow")
        self.fallback.search_tracks.return_value = [self.jamendo_track]

        service = ResilientMusicProvider(
            primary=self.primary,
            fallback=self.fallback,
            max_attempts=3,
            backoff_sec=0.0,
        )
        tracks, source = service.search_with_failover("chill", limit=5)
        self.assertEqual(source, "jamendo")
        self.assertEqual(tracks, [self.jamendo_track])
        self.assertEqual(self.primary.search_tracks.call_count, 3)
        self.assertEqual(self.fallback.search_tracks.call_count, 1)

    def test_returns_degraded_fallback_when_all_providers_fail(self) -> None:
        """All providers failing returns ([], 'degraded') without crashing."""
        self.primary.fetch_trending.side_effect = ExternalProviderError("down")
        self.fallback.fetch_trending.side_effect = ProviderTimeoutError("down")

        service = ResilientMusicProvider(
            primary=self.primary,
            fallback=self.fallback,
            max_attempts=3,
            backoff_sec=0.0,
        )
        tracks, source = service.trending_with_failover("Rock", limit=5)
        self.assertEqual(tracks, [])
        self.assertEqual(source, "degraded")


if __name__ == "__main__":
    unittest.main()
