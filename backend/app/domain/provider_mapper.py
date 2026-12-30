"""Pure payload mappers from Audius and Jamendo JSON to TrackEntity."""

from typing import Any
from urllib.parse import quote

from backend.app.core.exceptions import ValidationError
from backend.app.core.url_validator import UrlValidator
from backend.app.domain.track_entity import (
    MAX_DURATION_MS, TrackEntity, TrackMeta)


def _txt(row: dict[str, Any], key: str, cap: int = 200) -> str:
    """Return stripped string field truncated to cap characters."""
    return str(row.get(key) or "").strip()[:cap]


def _dur_ms(raw_dur: Any) -> int:
    """Parse duration seconds safely into milliseconds or 0 on bad input."""
    try:
        return int(float(raw_dur or 0)) * 1000
    except (ValueError, TypeError):
        return 0


def _first_tag(raw_tags: Any, key: str, default: str) -> str:
    """Extract first non-empty title-cased tag from a tags dict."""
    items = raw_tags.get(key) if isinstance(raw_tags, dict) else None
    val = str(items[0]).strip() if isinstance(items, list) and items else ""
    return (val.title() if val else default)[:80]


def build_audius_stream_url(
        track_id: str, app_name: str, validator: UrlValidator) -> str:
    """Build and SSRF-validate canonical Audius v1 stream endpoint URL."""
    safe_id = quote(track_id.strip(), safe="")
    if not safe_id or safe_id in (".", ".."):
        raise ValidationError("Invalid Audius track ID.")
    safe_app = quote(app_name.strip() or "cse301-spotify-clone", safe="")
    url = f"https://api.audius.co/v1/tracks/{safe_id}/stream"
    return validator.validate_https_url(f"{url}?app_name={safe_app}")


def _pick_artwork(raw_art: Any, validator: UrlValidator) -> str | None:
    """Select Audius artwork URL and coerce unsafe hosts to None."""
    if isinstance(raw_art, str):
        return validator.validate_artwork_url(raw_art)
    src = raw_art if isinstance(raw_art, dict) else {}
    cands = (src.get(k) for k in ("480x480", "1000x1000", "150x150"))
    hit = next((c for c in cands if isinstance(c, str) and c.strip()), None)
    return validator.validate_artwork_url(hit)


def map_audius_track(
    raw: dict[str, Any], app_name: str, validator: UrlValidator
) -> TrackEntity | None:
    """Map an Audius v1 track JSON dict to TrackEntity or None if unusable."""
    if raw.get("is_stream_gated") or raw.get("is_delete"):
        return None
    tid, title = _txt(raw, "id", 80), _txt(raw, "title", 200)
    user = raw["user"] if isinstance(raw.get("user"), dict) else {}
    artist, dur_ms = _txt(user, "name", 150), _dur_ms(raw.get("duration"))
    if not (tid and title and artist and 0 < dur_ms <= MAX_DURATION_MS):
        return None
    try:
        stream = build_audius_stream_url(tid, app_name, validator)
        meta = TrackMeta(
            genre=_txt(raw, "genre", 80) or "Electronic",
            mood=_txt(raw, "mood", 80) or "Chill",
            artist_id=_txt(user, "id", 80),
            artwork_url=_pick_artwork(raw.get("artwork"), validator),
            play_count=max(0, int(raw.get("play_count") or 0)))
        return TrackEntity("audius", tid, title, artist, dur_ms, stream, meta)
    except (ValidationError, ValueError, TypeError):
        return None


def map_jamendo_track(
        raw: dict[str, Any], validator: UrlValidator) -> TrackEntity | None:
    """Map a Jamendo v3 track JSON dict to TrackEntity or None if unusable."""
    tid, title = _txt(raw, "id", 80), _txt(raw, "name", 200)
    artist, audio = _txt(raw, "artist_name", 150), _txt(raw, "audio", 500)
    dur_ms = _dur_ms(raw.get("duration"))
    if not (tid and title and artist and audio
            and 0 < dur_ms <= MAX_DURATION_MS):
        return None
    mi = raw.get("musicinfo")
    tags = mi.get("tags") if isinstance(mi, dict) else None
    try:
        stream = validator.validate_https_url(audio)
        art = validator.validate_artwork_url(
            _txt(raw, "album_image", 500) or _txt(raw, "image", 500))
        meta = TrackMeta(
            _first_tag(tags, "genres", "Electronic"),
            _first_tag(tags, "vartags", "Chill"),
            _txt(raw, "album_name", 150) or "Single",
            _txt(raw, "artist_id", 80), _txt(raw, "album_id", 80), art)
        return TrackEntity("jamendo", tid, title, artist, dur_ms, stream, meta)
    except (ValidationError, ValueError, TypeError):
        return None
