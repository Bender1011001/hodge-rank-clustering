"""Explore the original seed-42 training example without changing estimator defaults."""

import argparse
import json
from pathlib import Path
import random
import sys
import time

from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compare_seeds import SETTINGS, make_problem
from hodge_rank import TrueHodgeRankClustering

# Each offset is relative to the same candidate, including both directions.
OFFSETS = {
    "k": (5, 100, [-5, -2, -1, 1, 2, 5]),
    "min_core": (1, 30, [-2, -1, 1, 2]),
    "k_d": (1, 30, [-2, -1, 1, 2]),
    "tau": (0.001, 1.0, [-0.05, -0.01, 0.01, 0.05]),
    "pct": (30.0, 100.0, [-5.0, -1.0, 1.0, 5.0]),
    "pct_density": (30.0, 100.0, [-5.0, -2.0, 2.0, 5.0]),
    "beta": (0.01, 5.0, [-0.2, -0.05, 0.05, 0.2]),
}


def neighbors(params):
    for key, (low, high, offsets) in OFFSETS.items():
        seen = {params[key]}
        for delta in offsets:
            value = max(low, min(high, params[key] + delta))
            if value not in seen:
                seen.add(value)
                yield {**params, key: value}


def propose(rng):
    return {
        "k": rng.choice([20, 25, 30, 35, 40, 42, 44, 46, 48, 50, 55, 60, 70, 80]),
        "min_core": rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15]),
        "tau": rng.uniform(0.001, 0.6),
        "pct": rng.uniform(50.0, 100.0),
        "k_d": rng.choice([2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20]),
        "pct_density": rng.uniform(50.0, 100.0),
        "flow_type": rng.randrange(4),
        "beta": rng.uniform(0.1, 3.0),
        "saddle_type": rng.randrange(2),
    }


def search(trials, minutes, search_seed):
    distances, truth = make_problem(42)
    rng = random.Random(search_seed)
    deadline = time.monotonic() + 60 * minutes if minutes is not None else None

    def score(params):
        labels = TrueHodgeRankClustering(**params).fit_predict(D=distances)
        return float(adjusted_rand_score(truth, labels))

    best = dict(SETTINGS["hodge_44"], flow_type=0, beta=1.0, saddle_type=0)
    baseline = best_score = score(best)
    candidates = iter(())
    completed = 0
    improvements = []
    while trials is None or completed < trials:
        if deadline is not None and time.monotonic() >= deadline:
            break
        proposal = next(candidates, None)
        params = proposal if proposal is not None else propose(rng)
        actual = score(params)
        completed += 1
        if actual > best_score:
            best, best_score = params, actual
            improvements.append({"trial": completed, "ari": best_score, "settings": best})
            candidates = neighbors(best)
    return {
        "dataset_seed": 42,
        "search_seed": search_seed,
        "trials": completed,
        "baseline_ari": baseline,
        "best_ari": best_score,
        "parameters": best,
        "improvements": improvements,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("minutes", type=float, nargs="?", help="optional wall-time limit in minutes")
    p.add_argument(
        "--trials",
        type=int,
        help="proposal budget excluding baseline (default 20 without a time limit)",
    )
    p.add_argument("--search-seed", type=int, default=0, help="seed for parameter draws")
    p.add_argument(
        "--json", action="store_true", help="include each improvement, for redirection to a file"
    )
    args = p.parse_args()
    if args.minutes is not None and not 0 <= args.minutes < float("inf"):
        p.error("minutes must be finite and non-negative")
    if args.trials is not None and args.trials < 0:
        p.error("--trials must be non-negative")
    if args.minutes is None and args.trials is None:
        args.trials = 20
    result = search(args.trials, args.minutes, args.search_seed)
    if args.json:
        print(json.dumps(result, allow_nan=False))
    else:
        print(f"Seed 42 selection scores across {result['trials']} proposals")
        print(f"Baseline {result['baseline_ari']:.5f}, best {result['best_ari']:.5f}")
        print(json.dumps(result["parameters"]))
        print("No files changed. Use compare_seeds.py for the fixed experiment.")


if __name__ == "__main__":
    main()
