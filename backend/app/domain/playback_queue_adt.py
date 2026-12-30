"""FIFO PlaybackQueueADT hiding internal list state (CSE-301 Lab 8)."""

from collections.abc import Iterable, Iterator

from backend.app.core.exceptions import ValidationError
from backend.app.domain.track_entity import TrackEntity


class PlaybackQueueADT:
    """Mutable FIFO playback queue ADT with explicit ADT operation roles.

    Rep Invariant:
        ``_items`` is a private list of validated ``TrackEntity`` objects
        ordered from next-to-play (index 0) to last-to-play (index N-1).
    """

    def __init__(self, initial: Iterable[TrackEntity] = ()) -> None:
        """Creator: construct a queue optionally seeded with tracks."""
        self._items: list[TrackEntity] = list(initial)

    def snapshot(self) -> tuple[TrackEntity, ...]:
        """Producer: return an immutable tuple copy of queued tracks."""
        return tuple(self._items)

    def __len__(self) -> int:
        """Observer: return the number of queued tracks."""
        return len(self._items)

    def __iter__(self) -> Iterator[TrackEntity]:
        """Observer: iterate over a safe snapshot without exposing rep."""
        return iter(tuple(self._items))

    def peek_next(self) -> TrackEntity | None:
        """Observer: return the head track without removing it, or None."""
        return self._items[0] if self._items else None

    def enqueue(self, track: TrackEntity) -> None:
        """Mutator: append a track to the back of the FIFO queue."""
        self._items.append(track)

    def enqueue_next(self, track: TrackEntity) -> None:
        """Mutator: insert a track at the head to play immediately next."""
        self._items.insert(0, track)

    def dequeue(self) -> TrackEntity:
        """Mutator: pop and return the head track, or raise ValidationError."""
        if not self._items:
            raise ValidationError("Playback queue is empty.")
        return self._items.pop(0)

    def remove_at(self, index: int) -> TrackEntity:
        """Mutator: remove and return track at index, validating bounds."""
        if index < 0 or index >= len(self._items):
            raise ValidationError("Queue index out of range.")
        return self._items.pop(index)

    def clear(self) -> None:
        """Mutator: remove all tracks from the queue."""
        self._items.clear()
