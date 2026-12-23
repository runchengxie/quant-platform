"""Run once per backend on Linux to isolate peak RSS."""

import argparse
import resource
import time

import numpy as np
import pandas as pd
from alpha_research.factor_expression import evaluate_factors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("backend", choices=["pandas", "polars"])
    parser.add_argument("--symbols", type=int, default=200)
    parser.add_argument("--sessions", type=int, default=500)
    args = parser.parse_args()
    index = pd.MultiIndex.from_product(
        [range(args.symbols), range(args.sessions)], names=["symbol", "date"]
    )
    frame = pd.DataFrame(
        np.random.default_rng(7).uniform(1, 100, (len(index), 2)), index=index, columns=["X", "Y"]
    )
    batch = {
        f"{op}{n}": f"{op}(X,{n}) / TS_MEAN(Y,20)"
        for op in ("TS_MEAN", "TS_MAX", "TS_MIN", "STDDEV")
        for n in (5, 10, 20, 60)
    }
    start = time.perf_counter()
    result = evaluate_factors(frame, batch, backend=args.backend)
    print(
        args.backend,
        result.shape,
        time.perf_counter() - start,
        "seconds",
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "KiB",
        result.sum().sum(),
    )


if __name__ == "__main__":
    main()
