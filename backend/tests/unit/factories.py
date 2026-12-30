"""Shared deterministic factories for Sprint 3 unit tests."""

from backend.app.domain.track_entity import TrackEntity, TrackMeta


def make_track(
    pid: str, genre: str = "Rock", mood: str = "Chill",
    provider: str = "audius", dur: int = 180000, plays: int = 0,
    artist: str = "Artist", album_id: str = "",
) -> TrackEntity:
    """Build a valid TrackEntity for pipeline and service tests."""
    meta = TrackMeta(
        genre=genre, mood=mood, play_count=plays, album_id=album_id
    )
    return TrackEntity(
        provider, pid, f"Song {pid}", artist, dur,
        f"https://api.audius.co/v1/tracks/{pid}/stream", meta,
    )
