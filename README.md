# Hodge rank clustering

How well can a clustering algorithm recover four groups when the distance from A to B differs from the distance back? This project compares Hodge rank clustering, rank-based linkage and HDBSCAN on synthetic data with known labels.

**The ranking changed on fresh samples.** The selected Hodge configuration won on the original example. With settings held fixed, it led on one of 20 new datasets. Rank-based linkage had the highest average adjusted Rand index (ARI).

[Explore the 20 datasets](https://bender1011001.github.io/hodge-rank-clustering/) · [Inspect the lowest Hodge score](https://bender1011001.github.io/hodge-rank-clustering/?seed=1014&method=hodge_44) · [Browse the historical graph atlas](https://bender1011001.github.io/hodge-rank-clustering/atlas.html)

[![Seed 1000 compared with the generated groups. Hodge with 44 neighbors splits two of the four groups into smaller clusters.](docs/comparison.png)](https://bender1011001.github.io/hodge-rank-clustering/?seed=1000&method=hodge_44)

## Results

Each dataset has four groups of 135 points plus 60 uniformly placed noise points. A score of 1 means the predicted and reference partitions agree. The full score treats all noise points as one label. The last column excludes the 60 added points at scoring time, leaving the fit unchanged.

| Configuration | Original seed 42 | New mean | New range | Mean without added noise |
|---|---:|---:|---:|---:|
| Rank-based linkage, k = 50 | 0.8536 | 0.8510 | 0.8117–0.8711 | 0.9694 |
| HDBSCAN, minimum size 15 | 0.8457 | 0.8401 | 0.8182–0.8804 | 0.9507 |
| Hodge, k = 44 | 0.8750 | 0.7760 | 0.5134–0.8773 | 0.8806 |
| Hodge, k = 15 | 0.1268 | 0.1388 | 0.1159–0.1753 | 0.1466 |

The original example guided Hodge parameter selection and a 60-configuration linkage search. The new comparison uses seeds 1000–1019 with fixed parameters. HDBSCAN receives the larger distance of each directional pair. The other methods receive the directed distances. This comparison measures sensitivity to new draws from one generator. It does not establish a general advantage across real networks.

[Per-seed scores](site/data/comparison.json) · [Coordinates and assignments](site/data/partitions.json) · [Methods and limitations](docs/method.md)

## Reproduce

From the repository root using Python 3.11, run the tests, repeat the original example with fixed settings, then evaluate the 20 datasets. No network access is required after installation.

```sh
python -m pip install -r requirements-benchmark.txt
python -m unittest discover -s tests -v
python compare_seeds.py --seed 42
python compare_seeds.py
```

Add `--json` for every score and the exact settings. The [tests](tests) check the saved assignments, replay individual seeds, and verify that a three-node cycle and a four-node cycle have different flow decompositions.

## Use the estimator

Pass a square distance matrix as `D` or a feature matrix as `X`. Smaller distances mean closer neighbors. A positive infinity marks a missing connection. The output has one label per point, with `-1` for unassigned points.

```python
from compare_seeds import make_problem
from hodge_rank import TrueHodgeRankClustering

distances, truth = make_problem(1000)
model = TrueHodgeRankClustering()
labels = model.fit_predict(D=distances)
print(len(set(labels) - {-1}), (labels == -1).sum())  # 7 groups, 21 noise
```

The [estimator](hodge_rank.py) forms a graph of mutual neighbors and splits rank differences into a potential gradient, local circulation around triangles and a remaining harmonic flow. It clusters using the potential. The [linkage implementation](rbl_clustering.py) uses neighbor comparisons instead.

[Historical experiments](results_log.md) · [Rebuild and inspect the site](docs/method.md#website) · [MIT license](LICENSE)
