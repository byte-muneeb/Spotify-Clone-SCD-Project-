"""Canonical immutable TrackEntity with dunder comparison operators."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from backend.app.core.exceptions import ValidationError

VALID_PROVIDERS: tuple[str, ...] = ("audius", "jamendo")
MAX_DURATION_MS: int = 3_600_000


@dataclass(frozen=True)
class TrackMeta:
    """Immutable descriptive metadata attached to a TrackEntity."""

    genre: str = "Electronic"
    mood: str = "Chill"
    album_title: str = "Single"
    artist_id: str = ""
    album_id: str = ""
    artwork_url: str | None = None
    play_count: int = 0


@dataclass(frozen=True, eq=False)
class TrackEntity:
    """Validated track entity supporting deduplication and ordering."""

    provider: str
    provider_track_id: str
    title: str
    artist_name: str
    duration_ms: int
    stream_url: str
    meta: TrackMeta = field(default_factory=TrackMeta)
    record_id: str | None = None

    def __post_init__(self) -> None:
        """Validate canonical track invariants upon creation."""
        t_len, a_len = len(self.title.strip()), len(self.artist_name.strip())
        bad_text = not (1 <= t_len <= 200 and 1 <= a_len <= 150)
        bad_id = (self.provider not in VALID_PROVIDERS
                  or not self.provider_track_id.strip())
        if (bad_id or bad_text or not 0 < self.duration_ms <= MAX_DURATION_MS
                or not self.stream_url.startswith("https://")
                or self.meta.play_count < 0):
            raise ValidationError("Invalid TrackEntity attribute value.")

    def __eq__(self, other: object) -> bool:
        """Compare tracks by canonical (provider, provider_track_id) key."""
        if not isinstance(other, TrackEntity):
            return NotImplemented
        return (self.provider, self.provider_track_id) == (
            other.provider, other.provider_track_id
        )

    def __hash__(self) -> int:
        """Hash by canonical (provider, provider_track_id) for dedup sets."""
        return hash((self.provider, self.provider_track_id))

    def __lt__(self, other: object) -> bool:
        """Order tracks deterministically by (play_count, title, track_id)."""
        if not isinstance(other, TrackEntity):
            return NotImplemented
        return (self.meta.play_count, self.title.lower(),
                self.provider_track_id) < (
            other.meta.play_count, other.title.lower(), other.provider_track_id
        )

    def __str__(self) -> str:
        """Return concise human-readable track summary."""
        return (f"{self.title} - {self.artist_name} "
                f"[{self.provider}:{self.provider_track_id}]")

    def to_record(self) -> dict[str, Any]:
        """Serialize entity into a Supabase public.tracks upsert dict."""
        return {
            **asdict(self.meta), "provider": self.provider,
            "provider_track_id": self.provider_track_id,
            "title": self.title.strip(), "duration_ms": self.duration_ms,
            "artist_name": self.artist_name.strip(),
            "stream_url": self.stream_url.strip()}

    @classmethod
    def from_record(cls, row: dict[str, Any]) -> TrackEntity:
        """Reconstruct TrackEntity from a Supabase public.tracks row dict."""
        g = row.get
        meta = TrackMeta(
            str(g("genre") or "Electronic"), str(g("mood") or "Chill"),
            str(g("album_title") or "Single"), str(g("artist_id") or ""),
            str(g("album_id") or ""),
            str(g("artwork_url")) if g("artwork_url") else None,
            max(0, int(g("play_count") or 0)))
        rid = str(g("id")) if g("id") else None
        return cls(
            str(row["provider"]), str(row["provider_track_id"]),
            str(row["title"]), str(row["artist_name"]),
            int(row["duration_ms"]), str(row["stream_url"]), meta, rid)
