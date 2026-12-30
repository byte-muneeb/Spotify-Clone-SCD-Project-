"""Unit tests for the multiprocessing similarity scorer (Lab 7)."""

import multiprocessing
import pickle
import unittest
from unittest.mock import patch

from backend.app.domain.similarity_worker import score_candidate_batch
from backend.app.services.recommendation_service import RecommendationService
from backend.tests.unit.factories import make_track


def _rows() -> tuple[dict[str, str], ...]:
    """Return primitive candidate rows for the worker."""
    return (
        {"id": "audius:a", "genre": "Rock", "artist": "Band"},
        {"id": "audius:b", "genre": "Pop", "artist": "Star"},
        {"id": "audius:c", "genre": "Jazz", "artist": "Cat"},
    )


class TestSimilarityWorker(unittest.TestCase):
    """Verify deterministic cosine scoring and picklability."""

    def test_scores_are_deterministic_cosine(self) -> None:
        """Matching genre+artist outranks genre-only; unrelated is zero."""
        genres, artists = ("rock", "rock", "pop"), ("band",)
        first = score_candidate_batch(genres, artists, _rows())
        again = score_candidate_batch(genres, artists, _rows())
        self.assertEqual(first, again)
        scores = dict(first)
        self.assertGreater(scores["audius:a"], scores["audius:b"])
        self.assertGreater(scores["audius:b"], 0.0)
        self.assertEqual(scores["audius:c"], 0.0)
        self.assertTrue(all(0.0 <= s <= 1.0 for s in scores.values()))

    def test_empty_inputs_and_pickle_round_trip(self) -> None:
        """Empty target/candidates are safe; worker is top-level picklable."""
        self.assertEqual(score_candidate_batch((), (), _rows())[0][1], 0.0)
        self.assertEqual(score_candidate_batch(("rock",), (), ()), [])
        restored = pickle.loads(pickle.dumps(score_candidate_batch))
        self.assertIs(restored, score_candidate_batch)


class TestRecommendationService(unittest.TestCase):
    """Verify ranking, thresholds, and genuine spawn IPC execution."""

    def setUp(self) -> None:
        """Create candidate tracks."""
        self.tracks = [
            make_track("a", "Rock", artist="Band"),
            make_track("b", "Pop", artist="Star"),
            make_track("c", "Jazz", artist="Cat"),
            make_track("d", "Rock", artist="Other"),
        ]

    def test_inline_ranking_limits_and_edge_catalogs(self) -> None:
        """Best match first, zero scores dropped, empty/single handled."""
        svc = RecommendationService(parallel_threshold=1000)
        ranked = svc.rank_for_user(("Rock",), ("Band",), self.tracks, 2)
        self.assertEqual([t.provider_track_id for t in ranked], ["a", "d"])
        self.assertEqual(svc.rank_for_user(("Rock",), (), [], 5), [])
        single = svc.rank_for_user(("Rock",), (), self.tracks[:1], 5)
        self.assertEqual(len(single), 1)
        self.assertEqual(svc.rank_for_user((), (), self.tracks, 5), [])

    def test_small_batches_skip_process_pool(self) -> None:
        """Below the threshold no spawn context is ever created."""
        svc = RecommendationService(parallel_threshold=100)
        with patch(
            "backend.app.services.recommendation_service.mp.get_context"
        ) as ctx:
            svc.rank_for_user(("Rock",), (), self.tracks, 3)
        ctx.assert_not_called()

    def test_spawn_pool_matches_inline_and_cleans_up(self) -> None:
        """Forced multiprocessing equals inline output; no leaked workers."""
        inline = RecommendationService(parallel_threshold=1000)
        forced = RecommendationService(parallel_threshold=1, max_workers=2)
        args = (("Rock", "Rock", "Pop"), ("Band",), self.tracks, 4)
        expected = inline.rank_for_user(*args)
        actual = forced.rank_for_user(*args)
        self.assertEqual(actual, expected)
        self.assertEqual(multiprocessing.active_children(), [])


if __name__ == "__main__":
    unittest.main()
