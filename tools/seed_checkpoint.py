"""Atomic JSON checkpoint manager for recoverable catalog seeding (Lab 6)."""

import json
from pathlib import Path
import threading

from backend.app.core.provider_exceptions import CheckpointError


DEFAULT_CHECKPOINT_PATH: Path = Path("tools") / ".seed_checkpoint.json"


class SeedCheckpointManager:
    """Persists completed genres atomically via temp-file replacement."""

    def __init__(
        self,
        checkpoint_path: Path = DEFAULT_CHECKPOINT_PATH,
    ) -> None:
        """Initialize manager with target checkpoint file path."""
        self._path = checkpoint_path
        self._lock = threading.Lock()

    def _read_state(self) -> dict[str, int]:
        """Read completed genre mapping from disk or raise CheckpointError."""
        if not self._path.exists():
            return {}
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CheckpointError(
                "Failed to parse seed checkpoint JSON."
            ) from exc
        completed = raw.get("completed") if isinstance(raw, dict) else None
        if not isinstance(completed, dict):
            raise CheckpointError("Invalid checkpoint structure.")
        try:
            return {str(k): int(v) for k, v in completed.items()}
        except (ValueError, TypeError) as exc:
            raise CheckpointError("Invalid checkpoint count.") from exc

    def _write_state(self, completed: dict[str, int]) -> None:
        """Write checkpoint atomically via sibling temp file and replace."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self._path.with_suffix(".tmp")
        payload = json.dumps(
            {"completed": completed}, indent=2, sort_keys=True
        )
        try:
            tmp_path.write_text(payload + "\n", encoding="utf-8")
            tmp_path.replace(self._path)
        except OSError as exc:
            raise CheckpointError("Failed to write seed checkpoint.") from exc

    def load_completed_genres(self) -> set[str]:
        """Return set of genres previously seeded to completion."""
        with self._lock:
            return set(self._read_state().keys())

    def mark_genre_completed(self, genre: str, count: int) -> None:
        """Record genre completion count atomically under thread lock."""
        with self._lock:
            state = self._read_state()
            state[genre] = max(0, int(count))
            self._write_state(state)

    def reset(self) -> None:
        """Delete the checkpoint file if present."""
        with self._lock:
            try:
                self._path.unlink(missing_ok=True)
            except OSError as exc:
                raise CheckpointError(
                    "Failed to reset seed checkpoint."
                ) from exc
