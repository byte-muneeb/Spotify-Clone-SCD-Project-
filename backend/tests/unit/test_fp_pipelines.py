"""Unit tests for pure functional models and pipelines (Lab 4)."""

import inspect
import unittest
from dataclasses import FrozenInstanceError

from backend.app.core.exceptions import ValidationError
from backend.app.domain.fp_models import (
    FilterSpec,
    HomeShelves,
    ScoredTrack,
    TrackMetrics,
)
from backend.app.domain.fp_pipelines import (
    apply_filters,
    compose,
    compose_predicates,
    compute_metrics,
    dedup_tracks,
    iter_track_chunks,
    rank_tracks,
)
from backend.tests.unit.factories import make_track


class TestFpModels(unittest.TestCase):
    """Verify frozen immutable value objects."""

    def test_value_objects_are_frozen(self) -> None:
        """Mutating any frozen dataclass raises FrozenInstanceError."""
        spec, scored = FilterSpec(genre="Rock"), ScoredTrack("a:1", 0.5)
        metrics, shelves = TrackMetrics(), HomeShelves()
        with self.assertRaises(FrozenInstanceError):
            spec.genre = "Pop"  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            scored.score = 1.0  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            metrics.total_plays = 9  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            shelves.genres = ("x",)  # type: ignore[misc]


class TestFpPipelines(unittest.TestCase):
    """Verify purity, composition, aggregation, and lazy chunking."""

    def setUp(self) -> None:
        """Create a small immutable catalog."""
        self.rock = make_track("r1", "Rock", "Energetic", plays=50)
        self.pop = make_track("p1", "Pop", "Happy", "jamendo", 240000, 900)
        self.long_jazz = make_track("j1", "Jazz", "Chill", dur=600000)
        self.catalog = (self.rock, self.pop, self.long_jazz)

    def test_apply_filters_is_pure_and_combines_constraints(self) -> None:
        """Filters never mutate input and AND all active constraints."""
        source = list(self.catalog)
        snapshot = list(source)
        by_genre = apply_filters(source, FilterSpec(genre="rock"))
        self.assertEqual(by_genre, (self.rock,))
        self.assertIsInstance(by_genre, tuple)
        self.assertEqual(
            apply_filters(source, FilterSpec(provider="jamendo")),
            (self.pop,),
        )
        self.assertEqual(
            apply_filters(source, FilterSpec(mood="CHILL")),
            (self.long_jazz,),
        )
        self.assertEqual(
            apply_filters(source, FilterSpec(max_duration_ms=240000)),
            (self.rock, self.pop),
        )
        self.assertEqual(
            apply_filters(source, FilterSpec(genre="Pop", mood="Sad")), ()
        )
        self.assertEqual(apply_filters(source, FilterSpec()), self.catalog)
        self.assertEqual(source, snapshot)

    def test_function_and_predicate_composition(self) -> None:
        """compose chains left-to-right; predicates AND together."""
        shout = compose(str.strip, str.upper, lambda s: f"{s}!")
        self.assertEqual(shout("  hi "), "HI!")
        both = compose_predicates(
            lambda t: t.meta.genre == "Rock", lambda t: t.meta.play_count > 10
        )
        self.assertTrue(both(self.rock))
        self.assertFalse(both(self.pop))
        self.assertTrue(compose_predicates()(self.pop))

    def test_dedup_and_rank_do_not_mutate_inputs(self) -> None:
        """Dedup keeps first-seen order; rank sorts by popularity desc."""
        dup = make_track("r1", "Rock", plays=1)
        source = [self.rock, dup, self.pop, self.pop]
        snapshot = list(source)
        self.assertEqual(dedup_tracks(source), (self.rock, self.pop))
        ranked = rank_tracks(self.catalog)
        self.assertEqual(ranked, (self.pop, self.rock, self.long_jazz))
        self.assertEqual(source, snapshot)

    def test_iter_track_chunks_is_lazy_generator(self) -> None:
        """Chunking yields tuples lazily and rejects invalid sizes."""
        gen = iter_track_chunks(self.catalog, 2)
        self.assertTrue(inspect.isgenerator(gen))
        self.assertEqual(next(gen), (self.rock, self.pop))
        self.assertEqual(list(gen), [(self.long_jazz,)])
        with self.assertRaises(ValidationError):
            next(iter_track_chunks(self.catalog, 0))

    def test_compute_metrics_uses_reduce_aggregation(self) -> None:
        """Totals and top genre/artist tallies aggregate immutably."""
        m = compute_metrics(self.catalog)
        self.assertEqual(m.total_plays, 950)
        self.assertEqual(m.total_minutes, 17.0)
        self.assertEqual(m.top_genres[0], ("Rock", 1))
        self.assertEqual(m.top_artists, (("Artist", 3),))
        empty = compute_metrics(())
        self.assertEqual(empty, TrackMetrics())


if __name__ == "__main__":
    unittest.main()
