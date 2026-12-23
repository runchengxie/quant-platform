"""Optional Polars kernels. Materialize each DAG node before nesting windows."""

import ast

import pandas as pd
import polars as pl


def _trend(name, x, n):
    if n == 1:
        return x if name == "DECAY_LINEAR" else pl.lit(None, dtype=pl.Float64)
    # Use unweighted windows to mask incomplete samples, including interior nulls.
    mean = x.rolling_mean(n)
    weights = [float(i + 1) for i in range(n)]
    if name == "DECAY_LINEAR":
        weighted = x.fill_null(0).rolling_sum(n, weights=weights)
        return pl.when(mean.is_not_null()).then(weighted / sum(weights))
    centered = [w - (n + 1) / 2 for w in weights]
    ss = sum(w * w for w in centered)
    slope = pl.when(mean.is_not_null()).then(x.fill_null(0).rolling_sum(n, weights=centered) / ss)
    if name == "TS_SLOPE":
        return slope
    if name == "TS_RESI":
        return x - mean - slope * centered[-1]
    return pl.when(x.rolling_max(n) > x.rolling_min(n)).then(
        (slope**2 * ss / (x.rolling_var(n, ddof=0) * n)).clip(0, 1)
    )


def _window(name, x, y, n, args):
    ops = {
        "TS_MIN": x.rolling_min,
        "TS_MAX": x.rolling_max,
        "TS_MEAN": x.rolling_mean,
        "TS_SUM": x.rolling_sum,
        "STDDEV": x.rolling_std,
        "DELAY": x.shift,
    }
    if name in ops:
        return ops[name](n)
    if name == "RETURNS":
        return x / x.shift(n) - 1
    if name == "TS_RANK":
        return x.rolling_rank(n) / n
    if name == "TS_QUANTILE":
        return x.rolling_quantile(args[2].value, window_size=n, interpolation="linear")
    if name == "CORRELATION":
        valid = (x.rolling_max(n) > x.rolling_min(n)) & (y.rolling_max(n) > y.rolling_min(n))
        return pl.when(valid).then(pl.rolling_corr(x, y, window_size=n).clip(-1, 1))
    if name == "COVARIANCE":
        return pl.rolling_cov(x, y, window_size=n)
    return _trend(name, x, n)


def _call(name, values, args):
    x = values[0]
    point = {
        "ABS": x.abs,
        "SIGN": x.sign,
        "LOG": x.log,
        "POWER": lambda: x.pow(values[1]),
        "WHERE": lambda: (
            pl.when(x.is_null()).then(None).when(x != 0).then(values[1]).otherwise(values[2])
        ),
        "RANK": lambda: (x.rank("average") / x.count()).over("_date"),
        "CS_SCALE": lambda: x / x.abs().sum().over("_date"),
        "CS_ZSCORE": lambda: ((x - x.mean()) / x.std()).over("_date"),
        "CS_NEUTRALIZE": lambda: pl.when(values[1].is_not_null()).then(
            x - x.mean().over("_date", values[1])
        ),
    }
    if name in point:
        return point[name]()
    n = args[2 if name in {"CORRELATION", "COVARIANCE"} else 1].value
    return _window(name, x, values[1], n, args).over("_symbol")


def run(data, roots, compute):
    inputs = {c: f"input{i}" for i, c in enumerate(data)}
    table = pl.DataFrame(
        {k: pl.Series(data[c].to_numpy(), nan_to_null=True) for c, k in inputs.items()}
        | {"_row": range(len(data))}
    )
    if isinstance(data.index, pd.MultiIndex):
        for level in ("date", "symbol"):
            if level in data.index.names:
                table = table.with_columns(
                    pl.Series("_" + level, data.index.codes[data.index.names.index(level)])
                )
    cache = {}

    def visit(node):
        nonlocal table
        if isinstance(node, ast.Name):
            return pl.col(inputs[node.id])
        key = ast.dump(node)
        if key not in cache:
            expr = compute(node, visit, _call, pl.lit).cast(pl.Float64)
            label = f"v{len(cache)}"
            table = table.with_columns(expr.alias(label))
            table = table.with_columns(
                pl.when(pl.col(label).is_finite()).then(pl.col(label)).alias(label)
            )
            cache[key] = label
        return pl.col(cache[key])

    outputs = {k: visit(node) for k, node in roots.items()}
    return pd.DataFrame(
        {k: table.select(expr).to_series().to_numpy() for k, expr in outputs.items()},
        index=data.index,
    )
