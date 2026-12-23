"""
Discrete Hodge Rank Clustering
===============================
Topological clustering of directed graphs via Discrete Hodge Decomposition
on asymmetric rank flows.
"""

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import lsqr
from sklearn.neighbors import NearestNeighbors


class TrueHodgeRankClustering:
    """
    Topological clustering via Discrete Hodge Decomposition on asymmetric
    rank flows.
    """

    def __init__(
        self,
        k=44,
        min_core=5,
        tau=0.22,
        pct=93.2,
        k_d=5,
        pct_density=80.0,
        flow_type=0,
        beta=1.0,
        saddle_type=0,
    ):
        self.k = k
        self.min_core = min_core
        self.tau = tau
        self.pct = pct
        self.k_d = k_d
        self.pct_density = pct_density
        self.flow_type = flow_type
        self.beta = beta
        self.saddle_type = saddle_type

    def fit_predict(self, X=None, D=None):
        """
        Compute Hodge decomposition and return cluster labels.
        Exactly one of X (features) or D (distance matrix) must be provided.
        """
        self.core_nodes = np.empty(0, dtype=int)
        self.edges = []
        self.num_triangles = 0
        self.potential = np.empty(0)
        self.F_grad, self.F_curl, self.F_harm = (np.empty(0) for _ in range(3))
        if (X is None) == (D is None):
            raise ValueError("Provide exactly one of X (features) or D (distances).")
        for key in ("k", "k_d", "min_core"):
            value = getattr(self, key)
            minimum = 0 if key == "min_core" else 1
            if not isinstance(value, (int, np.integer)) or value < minimum:
                raise ValueError(f"{key} must be an integer of at least {minimum}, got {value!r}.")
        for key in ("pct", "pct_density"):
            value = getattr(self, key)
            if not 0 <= value <= 100:
                raise ValueError(f"{key} must be between 0 and 100, got {value!r}.")

        if D is not None:
            D = np.asarray(D)
            if (
                D.ndim != 2
                or D.shape[0] < 2
                or D.shape[0] != D.shape[1]
                or np.isnan(D).any()
                or np.isneginf(D).any()
            ):
                raise ValueError(
                    "D must be a square matrix of size at least two with finite distances or +inf for missing edges."
                )
            n = D.shape[0]
        else:
            X = np.asarray(X)
            if X.ndim != 2 or X.shape[0] < 2 or X.shape[1] < 1 or not np.isfinite(X).all():
                raise ValueError(
                    "X must be a finite 2D feature matrix with at least two rows and one column."
                )
            n = X.shape[0]

        # A point cannot have more than n - 1 neighbors. Exclude self even at ties.
        k, k_d = min(self.k, n - 1), min(self.k_d, n - 1)
        ranks = {}
        if D is not None:
            core_dists = np.full(n, np.inf)
            for i in range(n):
                order = np.argsort(D[i])
                candidates = order[(order != i) & np.isfinite(D[i, order])]
                for rank, j in enumerate(candidates[:k]):
                    ranks[(i, j)] = rank + 1
                if len(candidates) >= k_d:
                    core_dists[i] = D[i, candidates[k_d - 1]]
        else:
            neighbors = NearestNeighbors(n_neighbors=max(k, k_d)).fit(X)
            # A query against the fitted data excludes each sample's own index.
            dists, indices = neighbors.kneighbors()
            for i in range(n):
                for rank, j in enumerate(indices[i, :k]):
                    ranks[(i, j)] = rank + 1
            core_dists = dists[:, k_d - 1]

        dense_mask = np.ones(n, dtype=bool)
        if self.pct_density < 100:
            finite = core_dists[np.isfinite(core_dists)]
            if not len(finite):
                return np.full(n, -1)
            dense_mask = core_dists <= np.percentile(finite, self.pct_density)

        deg = np.zeros(n, dtype=int)
        adj = {i: set() for i in range(n)}
        for i, j in ranks.keys():
            if dense_mask[i] and dense_mask[j]:
                if i < j and (j, i) in ranks:
                    adj[i].add(j)
                    adj[j].add(i)
                    deg[i] += 1
                    deg[j] += 1

        active = np.ones(n, dtype=bool)
        active[~dense_mask] = False
        while True:
            to_remove = (deg < self.min_core) & active
            if not np.any(to_remove):
                break
            for u in np.where(to_remove)[0]:
                active[u] = False
                for v in adj[u]:
                    if active[v]:
                        deg[v] -= 1
                        adj[v].remove(u)

        core_nodes = np.where(active)[0]
        if len(core_nodes) == 0:
            return np.full(n, -1)

        local_idx = {global_id: loc for loc, global_id in enumerate(core_nodes)}
        edges = [(u, v) for u in core_nodes for v in adj[u] if u < v]
        edge_to_idx = {e: i for i, e in enumerate(edges)}
        num_v, num_e = len(core_nodes), len(edges)

        # --- Hodge Decomposition ---
        # F = F_grad + F_curl + F_harm
        F = np.zeros(num_e)
        r1, c1, d1 = [], [], []
        for e_idx, (u, v) in enumerate(edges):
            r_vu = ranks[(v, u)]
            r_uv = ranks[(u, v)]
            if self.flow_type == 0:
                F[e_idx] = r_vu - r_uv
            elif self.flow_type == 1:
                F[e_idx] = np.log(r_vu) - np.log(r_uv)
            elif self.flow_type == 2:
                F[e_idx] = (r_vu - r_uv) / (r_vu + r_uv)
            elif self.flow_type == 3:
                diff = r_vu - r_uv
                F[e_idx] = np.sign(diff) * (np.abs(diff) ** self.beta)
            else:
                F[e_idx] = r_vu - r_uv
            u_loc, v_loc = local_idx[u], local_idx[v]
            r1.extend([u_loc, v_loc])
            c1.extend([e_idx, e_idx])
            d1.extend([-1.0, 1.0])

        B1 = sp.csr_matrix((d1, (r1, c1)), shape=(num_v, num_e))

        # B2 Triangle Enumeration
        r2, c2, d2 = [], [], []
        t_idx = 0
        nodes = sorted(list(core_nodes))
        for u in nodes:
            neighbors_u = sorted([v for v in adj[u] if v > u and active[v]])
            for i in range(len(neighbors_u)):
                v = neighbors_u[i]
                for j in range(i + 1, len(neighbors_u)):
                    w = neighbors_u[j]
                    if w in adj[v]:
                        r2.extend([edge_to_idx[(v, w)], edge_to_idx[(u, w)], edge_to_idx[(u, v)]])
                        c2.extend([t_idx, t_idx, t_idx])
                        d2.extend([1.0, -1.0, 1.0])
                        t_idx += 1
        B2 = sp.csr_matrix((d2, (r2, c2)), shape=(num_e, t_idx)) if t_idx > 0 else None

        p_raw = lsqr(B1.T, F, atol=1e-6, btol=1e-6)[0]
        self.F_grad = B1.T.dot(p_raw)
        F_res = F - self.F_grad
        if B2 is not None:
            c = lsqr(B2, F_res, atol=1e-6, btol=1e-6)[0]
            self.F_curl = B2.dot(c)
        else:
            self.F_curl = np.zeros(num_e)
        self.F_harm = F_res - self.F_curl

        # --- Persistence-based Clustering ---
        # Uses watershed-style Union-Find on the potential field Phi.
        adj_loc = {i: [] for i in range(num_v)}
        for u_loc, v_loc in [(local_idx[u], local_idx[v]) for u, v in edges]:
            adj_loc[u_loc].append(v_loc)
            adj_loc[v_loc].append(u_loc)

        p_min, p_max = np.min(p_raw), np.max(p_raw)
        p_norm = (p_raw - p_min) / (p_max - p_min) if p_max > p_min else p_raw

        parent = np.arange(num_v)
        sink_potential = p_norm.copy()

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        sorted_nodes = np.argsort(-p_norm)
        visited = np.zeros(num_v, dtype=bool)
        for u in sorted_nodes:
            visited[u] = True
            for v in adj_loc[u]:
                if visited[v]:
                    root_u, root_v = find(u), find(v)
                    if root_u != root_v:
                        p_saddle = p_norm[u]
                        low, high = (
                            (root_u, root_v)
                            if sink_potential[root_u] < sink_potential[root_v]
                            else (root_v, root_u)
                        )
                        diff_pot = sink_potential[low] - p_saddle
                        if self.saddle_type == 0:
                            merge = diff_pot < self.tau
                        elif self.saddle_type == 1:
                            merge = diff_pot < self.tau * sink_potential[low]
                        else:
                            merge = diff_pot < self.tau
                        if merge:
                            parent[low] = high

        cluster_labels_local = np.full(num_v, -1)
        unique_roots = {}
        cluster_id = 0
        for i in range(num_v):
            root = find(i)
            if root not in unique_roots:
                unique_roots[root] = cluster_id
                cluster_id += 1
            cluster_labels_local[i] = unique_roots[root]

        # --- Noise Reintegration ---
        labels = np.full(n, -1)
        for local_id, global_id in enumerate(core_nodes):
            labels[global_id] = cluster_labels_local[local_id]

        noise_idx = np.where(labels == -1)[0]

        # Calculate cluster-specific thresholds if self.pct < 100
        noise_to_core = {}
        cluster_dists = {}

        # Find the closest retained node, even if the original k neighbors were pruned.
        if D is None and len(noise_idx):
            closest = NearestNeighbors(n_neighbors=1).fit(X[core_nodes])
            distances, columns = closest.kneighbors(X[noise_idx])
        for row, i in enumerate(noise_idx):
            if D is not None:
                column = np.argmin(D[i, core_nodes])
                target = core_nodes[column]
                dist = D[i, target]
                if not np.isfinite(dist):
                    continue
            else:
                target = core_nodes[columns[row, 0]]
                dist = distances[row, 0]
            label = labels[target]
            noise_to_core[i] = (target, label, dist)
            cluster_dists.setdefault(label, []).append(dist)

        thresholds = {}
        for lbl, dists_list in cluster_dists.items():
            if self.pct < 100.0 and len(dists_list) > 0:
                thresholds[lbl] = np.percentile(dists_list, self.pct)
            else:
                thresholds[lbl] = np.inf

        for i in noise_idx:
            if i in noise_to_core:
                target, lbl, dist = noise_to_core[i]
                thresh = thresholds.get(lbl, np.inf)
                if dist <= thresh:
                    labels[i] = lbl

        self.potential = p_raw
        self.core_nodes, self.edges, self.num_triangles = core_nodes, edges, t_idx
        return labels
