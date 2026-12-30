"""Unit tests for TrackEntity, TrackDTO, and SSRF artwork URL validation."""

import unittest

from backend.app.core.exceptions import ValidationError
from backend.app.core.url_validator import SSRFUrlValidator
from backend.app.domain.track_entity import TrackEntity, TrackMeta
from backend.app.schemas.track import TrackDTO


class TestTrackEntityAndArtworkValidator(unittest.TestCase):
    """Verify TrackEntity value semantics, dunder ops, and artwork SSRF."""

    def setUp(self) -> None:
        """Create canonical sample tracks and validator."""
        self.validator = SSRFUrlValidator()
        self.track_a = TrackEntity(
            provider="audius",
            provider_track_id="tr_1",
            title="Alpha",
            artist_name="Artist A",
            duration_ms=180000,
            stream_url="https://api.audius.co/v1/tracks/tr_1/stream",
            meta=TrackMeta(
                genre="Electronic",
                mood="Energetic",
                artwork_url="https://audius-content-1.figment.io/a.jpg",
                play_count=100,
            ),
        )
        self.track_b = TrackEntity(
            provider="audius",
            provider_track_id="tr_2",
            title="Beta",
            artist_name="Artist B",
            duration_ms=210000,
            stream_url="https://api.audius.co/v1/tracks/tr_2/stream",
            meta=TrackMeta(genre="Rock", play_count=500),
        )

    def test_equality_hashing_and_deduplication(self) -> None:
        """Equal (provider, provider_track_id) deduplicate in sets."""
        duplicate = TrackEntity(
            provider="audius",
            provider_track_id="tr_1",
            title="Alpha Renamed",
            artist_name="Other",
            duration_ms=180000,
            stream_url="https://api.audius.co/v1/tracks/tr_1/stream",
        )
        self.assertEqual(self.track_a, duplicate)
        self.assertEqual(hash(self.track_a), hash(duplicate))
        self.assertEqual(len({self.track_a, duplicate, self.track_b}), 2)

    def test_ordering_str_and_round_trip_serialization(self) -> None:
        """__lt__ compares (play_count, title); to/from_record round-trips."""
        self.assertTrue(self.track_a < self.track_b)
        self.assertIn("Alpha - Artist A [audius:tr_1]", str(self.track_a))
        record = self.track_a.to_record()
        self.assertNotIn("id", record)
        self.assertNotIn("record_id", record)
        rebuilt = TrackEntity.from_record({**record, "id": "uuid-track-1"})
        self.assertEqual(rebuilt, self.track_a)
        self.assertEqual(rebuilt.record_id, "uuid-track-1")
        self.assertEqual(rebuilt.meta.play_count, 100)
        dto = TrackDTO.from_entity(rebuilt)
        self.assertEqual(dto.provider_track_id, "tr_1")
        self.assertEqual(dto.id, "uuid-track-1")
        with self.assertRaises(TypeError):
            _ = self.track_a < "not-a-track"  # type: ignore[operator]

    def test_validation_rejects_invalid_track_fields(self) -> None:
        """Invalid provider, duration, or non-HTTPS stream fails."""
        with self.assertRaises(ValidationError):
            TrackEntity(
                provider="spotify",
                provider_track_id="1",
                title="Bad",
                artist_name="Artist",
                duration_ms=120000,
                stream_url="https://api.audius.co/v1/tracks/1/s",
            )
        with self.assertRaises(ValidationError):
            TrackEntity(
                provider="audius",
                provider_track_id="1",
                title="Bad",
                artist_name="Artist",
                duration_ms=0,
                stream_url="https://api.audius.co/v1/tracks/1/s",
            )
        with self.assertRaises(ValidationError):
            TrackEntity(
                provider="audius",
                provider_track_id="1",
                title="Bad",
                artist_name="Artist",
                duration_ms=120000,
                stream_url="http://api.audius.co/v1/tracks/1/s",
            )

    def test_artwork_url_validator_coerces_unsafe_urls_to_none(self) -> None:
        """Public HTTPS content-node art passes; SSRF/IP/HTTP -> None."""
        valid = "https://audius-content-1.figment.io/content/x/480x480.jpg"
        self.assertEqual(self.validator.validate_artwork_url(valid), valid)
        self.assertEqual(
            self.validator.validate_artwork_url(
                "https://usercontent.jamendo.com/img.jpg"
            ),
            "https://usercontent.jamendo.com/img.jpg",
        )
        unsafe_urls = [
            None,
            "",
            "http://audius-content-1.figment.io/a.jpg",
            "file:///etc/passwd",
            "https://user:pass@audius-content-1.figment.io/a.jpg",
            "https://audius-content-1.figment.io:8443/a.jpg",
            "https://localhost/a.jpg",
            "https://127.0.0.1/a.jpg",
            "https://[::1]/a.jpg",
            "https://10.0.0.1/a.jpg",
            "https://172.16.0.5/a.jpg",
            "https://192.168.1.2/a.jpg",
            "https://169.254.169.254/latest/meta-data",
            "https://8.8.8.8/a.jpg",
            "https://intranet/a.jpg",
            "https://evil.localhost/a.jpg",
            "https://router.local/a.jpg",
            "https://audius-content-1.figment.io/a.jpg\nX:1",
        ]
        for bad in unsafe_urls:
            self.assertIsNone(self.validator.validate_artwork_url(bad))


if __name__ == "__main__":
    unittest.main()
