"""Check the published scores against the actual assignments and the seeded generator."""

import json
from pathlib import Path
import unittest

import numpy as np
from sklearn.metrics import adjusted_rand_score

from compare_seeds import SEEDS, SETTINGS, evaluate, make_points, make_problem, summarize

DATA = Path(__file__).resolve().parents[1] / "site" / "data"


class StudyTests(unittest.TestCase):
    def test_all_scores_and_positions(self):
        report = json.loads((DATA / "comparison.json").read_text(encoding="utf-8"))
        plots = json.loads((DATA / "partitions.json").read_text(encoding="utf-8"))
        self.assertEqual([row["seed"] for row in report["rows"]], list(SEEDS))
        self.assertEqual(set(plots), set(map(str, SEEDS)))
        self.assertEqual(report["settings"], SETTINGS)
        self.assertEqual(report["summary"], summarize(report["rows"]))
        for row in report["rows"]:
            seed = row["seed"]
            geometry = plots[str(seed)]
            points, truth = make_points(seed)
            np.testing.assert_allclose(geometry["xy"], points, atol=5.01e-6, rtol=0)
            self.assertEqual(len(points), 600)
            self.assertEqual(len(truth[truth == -1]), 60)
            for method in SETTINGS:
                with self.subTest(seed=seed, method=method):
                    record = row["scores"][method]
                    labels = np.array(geometry[method])
                    mask = truth != -1
                    self.assertEqual(labels.shape, (600,))
                    self.assertAlmostEqual(
                        adjusted_rand_score(truth, labels), record["ari"], places=12
                    )
                    self.assertAlmostEqual(
                        adjusted_rand_score(truth[mask], labels[mask]),
                        record["ari_signal_only"],
                        places=12,
                    )
                    self.assertEqual(len(set(labels) - {-1}), record["clusters"])
                    self.assertEqual(int((labels == -1).sum()), record["noise"])

    def test_seed_42_uses_the_historical_generator(self):
        distances, _ = make_problem(42)
        self.assertTrue(np.isinf(distances.diagonal()).all())
        self.assertFalse(np.allclose(distances, distances.T))
        expected = {"hodge_44": 0.8750, "hodge_15": 0.1268, "rbl": 0.8536, "hdbscan": 0.8457}
        row = evaluate(42)
        for name, score in expected.items():
            self.assertAlmostEqual(row["scores"][name]["ari"], score, places=4)

    def test_fresh_seed_matches_saved_labels_and_scores(self):
        plots = json.loads((DATA / "partitions.json").read_text(encoding="utf-8"))
        report = json.loads((DATA / "comparison.json").read_text(encoding="utf-8"))
        results = {}
        row = evaluate(SEEDS[0], results)
        for method in SETTINGS:
            # Label IDs may change under equivalent cluster permutations.
            a, b = results[str(SEEDS[0])][method], plots[str(SEEDS[0])][method]
            self.assertAlmostEqual(adjusted_rand_score(a, b), 1.0)
            self.assertAlmostEqual(
                row["scores"][method]["ari"], report["rows"][0]["scores"][method]["ari"], places=10
            )
