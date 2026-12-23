"""Historical hodge_clustering.py constructor. See hodge_rank.py for the shared estimator."""

from hodge_rank import TrueHodgeRankClustering as _Hodge


class TrueHodgeRankClustering(_Hodge):
    """Keep the original neighborhood and density defaults for older experiments."""

    def __init__(
        self,
        k=15,
        min_core=2,
        tau=0.1,
        pct=100.0,
        k_d=5,
        pct_density=100.0,
        flow_type=0,
        beta=1.0,
        saddle_type=0,
    ):
        super().__init__(
            k=k,
            min_core=min_core,
            tau=tau,
            pct=pct,
            k_d=k_d,
            pct_density=pct_density,
            flow_type=flow_type,
            beta=beta,
            saddle_type=saddle_type,
        )


def run_benchmark():
    """Run the original asymmetric example using the published configuration."""
    from benchmark import main

    main()


if __name__ == "__main__":
    run_benchmark()
