# Experiment design

## Synthetic samples

[The generator](../compare_seeds.py) matches the draw sequence of the original seed-42 experiment. Four Gaussian groups have centers at the four combinations of ±5 on each axis and standard deviation 1.5. The noise sample is uniform on the square from −8 to 8 on each axis. A noise point can land inside a dense group, so its source label need not be recoverable from its location.

The directed distance is

$$
D(x,y)=\|x-y\|_2\left[1+0.8\sin(x_1y_2-x_2y_1)\right].
$$

The diagonal is infinite. HDBSCAN receives the elementwise maximum of the two directions. This gives it symmetric dissimilarities but does not guarantee the triangle inequality. Rank-based linkage uses `k=50` and `max_cluster=150`, selected in the [original grid search](../scripts/compare_rbl_hodge.py). No predictor receives the generated labels.

[The recorded settings](../site/data/comparison.json) include the two Hodge configurations. The defaults in [hodge_rank.py](../hodge_rank.py) use 44 neighbors. The older imports [hodge_clustering](../hodge_clustering.py) and [hodge_clustering_best](../hodge_clustering_best.py) keep their 15-neighbor defaults for compatibility. All use one implementation.

## Interpreting Hodge output

The retained graph includes mutual neighbors that pass density filtering and iterative degree pruning. Each oriented edge carries a difference in neighbor ranks. Least squares separates the part explained by vertex potentials, a component on triangles and a harmonic remainder. The watershed step merges peaks whose difference from a connecting saddle falls below the configured threshold. Pruned points may rejoin a nearby cluster.

| Attribute or option | Meaning |
|---|---|
| `core_nodes`, `potential` | Original row indices and their corresponding potentials |
| `edges`, `F_grad`, `F_curl`, `F_harm` | Ordered edges and the three flow arrays in that edge order |
| `k`, `k_d` | Neighbor count for ranking and for density. Each is capped at sample size minus one. |
| `pct_density`, `min_core` | Retain points at or below this percentile of neighbor distance, then prune low-degree vertices |
| `tau`, `saddle_type` | Persistence threshold. Type 0 uses the normalized potential range. Type 1 scales by the lower peak. |
| `pct` | Within each destination cluster, percentile of candidate reintegration distances to accept |
| `flow_type`, `beta` | Rank difference, log-rank difference, normalized difference or signed power with exponent `beta`, indexed from 0 |

An empty core returns only `-1` labels and empty diagnostics. A triangle can support a local circulation. A four-cycle without triangles has no triangle component, so its cyclic flow remains in the harmonic component. [The tests](../tests/test_hodge.py) cover both cases.

## Selection and evaluation

The [historical parameter search](../scripts/autoresearch_loop.py) scores seed 42 repeatedly. Use `python scripts/autoresearch_loop.py --trials 20 --search-seed 0 --json` to explore that example without overwriting the model or experiment log. Its best score is a selection result.

Use `python compare_seeds.py --json` for the separate fixed comparison. The same 20 seeds are shared by all methods. Scores are arithmetic means of the individual runs. ARI compares pairs of points with a correction for agreement expected by chance. It is invariant to renaming clusters. Cluster counts exclude unassigned points. The mean over 540 signal points still counts any of those points predicted as noise.

## Website

The [interactive comparison](https://bender1011001.github.io/hodge-rank-clustering/) reads saved JSON. `python compare_seeds.py --write-site` regenerates `site/data/comparison.json` and `site/data/partitions.json`. Coordinates are rounded to five decimals for drawing only. Reference labels follow generator order, with four 135-point blocks followed by the 60 added points. The display matches colors by largest overlap first and gives additional groups other colors. This assignment has no effect on scoring. The README image is a browser capture of the seed-1000 view.

Preview with `python -m http.server 8000 --bind 127.0.0.1 --directory site`. The separate [graph atlas](https://bender1011001.github.io/hodge-rank-clustering/atlas.html) displays precomputed case studies. It uses historical records outside the 20-dataset comparison. Co-mentions mean that terms occur in the same file. They supply no evidence of a relationship or wrongdoing.

## Background

- Jiang, Lim, Yao and Ye, *Statistical ranking and combinatorial Hodge theory* (2011).
- Darling, Grilliette and Logan, [*Rank-based linkage I*](https://arxiv.org/abs/2302.02200).
