"""Selection runs stay separate from the published settings."""

from pathlib import Path
import unittest

from compare_seeds import SETTINGS
from scripts.autoresearch_loop import neighbors, search

ROOT = Path(__file__).resolve().parents[1]


class SearchTests(unittest.TestCase):
    def test_offsets_are_relative_to_same_candidate(self):
        params = dict(SETTINGS["hodge_44"], beta=1.0)
        choices = list(neighbors(params))
        ks = [candidate["k"] for candidate in choices if candidate["k"] != params["k"]]
        self.assertEqual(ks, [39, 42, 43, 45, 46, 49])
        for candidate in choices:
            self.assertEqual(sum(candidate[k] != value for k, value in params.items()), 1)

    def test_repeatable_search_does_not_change_source(self):
        paths = [ROOT / name for name in ("hodge_rank.py", "hodge_clustering.py", "results_log.md")]
        original = [p.read_bytes() for p in paths]
        first = search(2, None, 0)
        self.assertEqual(first["trials"], 2)
        self.assertAlmostEqual(first["baseline_ari"], 0.8750, places=4)
        self.assertEqual(first, search(2, None, 0))
        self.assertEqual(original, [p.read_bytes() for p in paths])
