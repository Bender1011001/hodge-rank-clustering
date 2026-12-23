"""
Benchmark: TrueHodgeRankClustering vs HDBSCAN on asymmetric data.

4 dense clusters + ambient noise with deliberately warped asymmetric
distances: D(x, y) = ||x - y|| * (1 + 0.8 * sin(x cross y)).
HDBSCAN must symmetrize; Hodge works on the raw asymmetric matrix.
"""

import numpy as np
from sklearn.cluster import HDBSCAN
from sklearn.metrics import adjusted_rand_score
from hodge_rank import TrueHodgeRankClustering


def main():
    from compare_seeds import make_problem

    D, true_labels = make_problem(42)

    # Instantiating the optimized hyperparameters
    hodge = TrueHodgeRankClustering(k=44, min_core=5, tau=0.22, pct=93.2, k_d=5, pct_density=80.0)
    hodge_labels = hodge.fit_predict(D=D)

    D_sym = np.maximum(D, D.T)
    hdbscan = HDBSCAN(min_cluster_size=15, metric="precomputed", copy=True)
    hdbscan_labels = hdbscan.fit_predict(D_sym)

    print(f"Hodge ARI:   {adjusted_rand_score(true_labels, hodge_labels):.4f}")
    print(f"HDBSCAN ARI: {adjusted_rand_score(true_labels, hdbscan_labels):.4f}")
    print(f"Hodge clusters: {len(set(hodge_labels) - {-1})}")
    print(f"HDBSCAN clusters: {len(set(hdbscan_labels) - {-1})}")
    print(
        f"Core nodes: {len(hodge.core_nodes)}, Edges: {len(hodge.edges)}, Triangles: {hodge.num_triangles}"
    )
    print(
        f"|F_grad|: {np.linalg.norm(hodge.F_grad):.2f}, "
        f"|F_curl|: {np.linalg.norm(hodge.F_curl):.2f}, "
        f"|F_harm|: {np.linalg.norm(hodge.F_harm):.2f}"
    )


if __name__ == "__main__":
    main()
