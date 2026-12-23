"""Compare four fixed clustering configurations on the asymmetric 600-point generator."""

import argparse
from importlib.metadata import version
import json
from statistics import mean, median
from pathlib import Path

import numpy as np
from sklearn.cluster import HDBSCAN
from sklearn.metrics import adjusted_rand_score

from hodge_rank import TrueHodgeRankClustering
from rbl_clustering import RankBasedLinkageClustering

SEEDS = tuple(range(1000, 1020))
SETTINGS = {
    "hodge_44": dict(k=44, min_core=5, tau=0.22, pct=93.2, k_d=5, pct_density=80.0),
    "hodge_15": dict(k=15, min_core=2, tau=0.1, pct=100.0, k_d=5, pct_density=100.0),
    "rbl": dict(k=50, max_cluster=150),
    "hdbscan": dict(min_cluster_size=15, metric="precomputed", copy=True),
}


def make_points(seed):
    """Match the draw order and distance formula in the original seed-42 example."""
    rng = np.random.RandomState(seed)
    x = rng.randn(600, 2)
    truth = np.full(600, -1)
    for label, center in enumerate(((5, 5), (-5, 5), (5, -5), (-5, -5))):
        rows = slice(label * 135, (label + 1) * 135)
        x[rows] = center + rng.randn(135, 2) * 1.5
        truth[rows] = label
    x[540:] = rng.uniform(-8, 8, size=(60, 2))
    return x, truth


def make_problem(seed):
    x, truth = make_points(seed)
    distances = np.empty((600, 600))
    for i, point in enumerate(x):
        offset = point[0] * x[:, 1] - point[1] * x[:, 0]
        distances[i] = np.linalg.norm(x - point, axis=1) * (1 + 0.8 * np.sin(offset))
    np.fill_diagonal(distances, np.inf)
    return distances, truth


def predict(name, distances):
    """No ground truth or parameter search is needed for a prediction."""
    config = SETTINGS[name]
    if name == "hdbscan":
        symmetric = np.maximum(distances, distances.T)
        return HDBSCAN(**config).fit_predict(symmetric)
    if name == "rbl":
        return RankBasedLinkageClustering(**config).fit_predict(distances)
    return TrueHodgeRankClustering(**config).fit_predict(D=distances)


def evaluate(seed, partitions=None):
    distances, truth = make_problem(seed)
    keep = truth != -1
    scores = {}
    for name in SETTINGS:
        labels = np.asarray(predict(name, distances))
        if labels.shape != truth.shape:
            raise ValueError(f"{name} produced {labels.shape} labels, expected {truth.shape}")
        if partitions is not None:
            partitions.setdefault(str(seed), {})[name] = labels.tolist()
        scores[name] = {
            "ari": float(adjusted_rand_score(truth, labels)),
            "ari_signal_only": float(adjusted_rand_score(truth[keep], labels[keep])),
            "clusters": len(set(labels) - {-1}),
            "noise": int((labels == -1).sum()),
        }
    if partitions is not None:
        points, _ = make_points(seed)
        partitions[str(seed)]["xy"] = points.round(5).tolist()
    return {"seed": seed, "scores": scores}


def summarize(rows):
    result = {}
    for name in SETTINGS:
        scores = [r["scores"][name] for r in rows]
        values = [s["ari"] for s in scores]
        result[name] = {
            "mean_ari": mean(values),
            "median_ari": median(values),
            "min_ari": min(values),
            "max_ari": max(values),
            "mean_ari_signal_only": mean(s["ari_signal_only"] for s in scores),
            "median_clusters": median(s["clusters"] for s in scores),
            "median_noise": median(s["noise"] for s in scores),
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--seed", type=int, help="evaluate a single seed, e.g. 42 (default 1000 through 1019)"
    )
    parser.add_argument(
        "--json", action="store_true", help="include per-seed scores and package versions"
    )
    parser.add_argument(
        "--write-site",
        action="store_true",
        help="regenerate the two public data files in site/data",
    )
    args = parser.parse_args()
    if args.write_site and args.seed is not None:
        parser.error("--write-site requires the complete seed set, omit --seed")
    if args.seed is not None and not 0 <= args.seed < 2**32:
        parser.error("--seed must be between 0 and 4294967295")
    seeds = [args.seed] if args.seed is not None else SEEDS
    partitions = {} if args.write_site else None
    rows = [evaluate(seed, partitions) for seed in seeds]
    summary = summarize(rows)
    report = {
        "packages": {n: version(n) for n in ("numpy", "scipy", "scikit-learn")},
        "settings": SETTINGS,
        "rows": rows,
        "summary": summary,
    }
    if args.write_site:
        out = Path(__file__).resolve().parent / "site" / "data"
        out.mkdir(exist_ok=True, parents=True)
        for filename, record in (("comparison.json", report), ("partitions.json", partitions)):
            content = json.dumps(record, indent=2 if record is report else None, allow_nan=False)
            (out / filename).write_text(content + "\n", encoding="utf-8", newline="\n")
    if args.json:
        print(json.dumps(report, allow_nan=False, indent=2))
    else:
        if len(rows) == 1:
            print(f"Fixed configurations on seed {seeds[0]}")
        else:
            print(f"Fixed configurations on {len(rows)} draws, seeds {seeds[0]} to {seeds[-1]}")
        print("Method       Mean ARI    Min    Max   Signal only   Median clusters / noise")
        for name, s in summary.items():
            print(
                f"{name:12} {s['mean_ari']:.4f}   {s['min_ari']:.3f}  {s['max_ari']:.3f}"
                f"      {s['mean_ari_signal_only']:.4f}             "
                f"{s['median_clusters']:g} / {s['median_noise']:g}"
            )
        print("Use --json for the full per-seed record and configurations.")


if __name__ == "__main__":
    main()
