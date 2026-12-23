"""Regression tests for the public estimator and two historical import paths."""

import unittest

import numpy as np
from sklearn.metrics import adjusted_rand_score
from scipy.spatial.distance import cdist

from hodge_rank import TrueHodgeRankClustering as Hodge
from hodge_clustering import TrueHodgeRankClustering as Legacy
from hodge_clustering_best import TrueHodgeRankClustering as Snapshot


def sample():
    x = np.random.default_rng(789).normal(size=(27, 3))
    return x, cdist(x, x)


class EstimatorTests(unittest.TestCase):
    def test_single_input_only(self):
        x, d = sample()
        for kwargs in ({}, {"X": x, "D": d}):
            with (
                self.subTest(keys=tuple(kwargs)),
                self.assertRaisesRegex(ValueError, "exactly one"),
            ):
                Hodge().fit_predict(**kwargs)

    def test_invalid_matrix(self):
        _, d = sample()
        for item in (d[:, :18], d[:, 0], np.zeros((1, 1)), np.full((10, 10), np.nan)):
            with self.subTest(shape=item.shape), self.assertRaisesRegex(ValueError, "D must"):
                Hodge().fit_predict(D=item)

    def test_small_sample_clamps_neighborhood(self):
        x, d = sample()
        for args in ({"X": x[:4]}, {"D": d[:4, :4]}):
            with self.subTest(kind=tuple(args)):
                np.testing.assert_array_equal(Hodge().fit_predict(**args), [-1] * 4)

    def test_empty_core_clears_old_state(self):
        _, d = sample()
        for cls in (Hodge, Legacy, Snapshot):
            model = cls(k=9, min_core=2)
            model.fit_predict(D=d)
            self.assertGreater(len(model.edges), 0)
            model.min_core = 1000
            with self.subTest(cls=cls.__module__):
                np.testing.assert_array_equal(model.fit_predict(D=d), np.full(len(d), -1))
                for key in ("core_nodes", "edges", "potential", "F_grad", "F_curl", "F_harm"):
                    self.assertEqual(len(getattr(model, key)), 0, key)
                self.assertEqual(model.num_triangles, 0)

    def test_missing_distances_cannot_create_edges(self):
        d = np.full((9, 9), np.inf)
        d[:4, :4] = 1
        d[4:8, 4:8] = 1
        model = Hodge(k=8, k_d=2, min_core=2, pct_density=100)
        labels = model.fit_predict(D=d)
        self.assertEqual(labels[-1], -1)
        self.assertEqual(len(model.edges), 12)
        self.assertEqual(len(set(labels[:-1])), 2)

    def test_feature_and_distance_paths_agree(self):
        x, d = sample()
        for kwargs in (
            dict(k=12, min_core=2, pct_density=100),
            dict(k=6, min_core=2, pct_density=72),
        ):
            a, b = Hodge(**kwargs), Hodge(**kwargs)
            self.assertEqual(adjusted_rand_score(a.fit_predict(X=x), b.fit_predict(D=d)), 1.0)
            self.assertEqual(a.edges, b.edges)
            np.testing.assert_allclose(a.potential, b.potential, atol=1e-7)

    def test_triangle_cycle_has_only_curl(self):
        d = np.array([[0, 1, 2], [2, 0, 1], [1, 2, 0]], dtype=float)
        model = Hodge(k=2, k_d=2, min_core=2, pct_density=100)
        model.fit_predict(D=d)
        self.assertEqual(model.num_triangles, 1)
        np.testing.assert_allclose(model.F_grad, 0, atol=1e-9)
        np.testing.assert_allclose(model.F_harm, 0, atol=1e-9)
        np.testing.assert_allclose(abs(model.F_curl), 1, atol=1e-9)

    def test_four_cycle_has_only_harmonic_flow(self):
        d = np.array([[0, 1, 3, 2], [2, 0, 1, 3], [3, 2, 0, 1], [1, 3, 2, 0]])
        model = Hodge(k=2, k_d=2, min_core=2, pct_density=100)
        model.fit_predict(D=d)
        self.assertEqual(model.num_triangles, 0)
        np.testing.assert_allclose(model.F_grad, 0, atol=1e-9)
        np.testing.assert_allclose(model.F_curl, 0, atol=1e-9)
        np.testing.assert_allclose(abs(model.F_harm), 1, atol=1e-9)

    def test_reconstruction_and_orthogonality(self):
        _, d = sample()
        model = Hodge(k=10, min_core=2, pct_density=100)
        model.fit_predict(D=d)
        np.fill_diagonal(d, np.inf)
        ranks = np.argsort(np.argsort(d, axis=1), axis=1)
        actual = np.array([ranks[v, u] - ranks[u, v] for u, v in model.edges])
        fields = [model.F_grad, model.F_curl, model.F_harm]
        np.testing.assert_allclose(sum(fields), actual, atol=1e-8)
        for i, f in enumerate(fields):
            for g in fields[i + 1 :]:
                self.assertLess(abs(f @ g), 1e-5 * (actual @ actual))

    def test_historical_imports_preserve_labels(self):
        _, d = sample()
        legacy = Legacy()
        self.assertEqual(legacy.k, 15)
        self.assertEqual(Hodge().k, 44)
        expected = Hodge(k=15, min_core=2, tau=0.1, pct=100, k_d=5, pct_density=100)
        for cls in (Legacy, Snapshot):
            np.testing.assert_array_equal(cls().fit_predict(D=d), expected.fit_predict(D=d))


if __name__ == "__main__":
    unittest.main()
