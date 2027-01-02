"""Reference kernels for the validated factor language."""

import numpy as np
import pandas as pd


def _rolling(name, group, n, args):
    x = group.iloc[:, 0]
    roll = x.rolling(n)
    simple = {
        "TS_MEAN": roll.mean,
        "TS_SUM": roll.sum,
        "TS_MIN": roll.min,
        "TS_MAX": roll.max,
        "STDDEV": roll.std,
    }
    if name in simple:
        return simple[name]()
    if name == "TS_RANK":
        return roll.rank(pct=True)
    if name == "TS_QUANTILE":
        return roll.quantile(args[2].value)
    if name in {"CORRELATION", "COVARIANCE"}:
        y = group.iloc[:, 1]
        if name == "COVARIANCE":
            return roll.cov(y)
        valid = (roll.max() > roll.min()) & (y.rolling(n).max() > y.rolling(n).min())
        return roll.corr(y).where(valid).clip(-1, 1)
    if n > len(x) or (n == 1 and name != "DECAY_LINEAR"):
        return x * np.nan
    weights = np.arange(1, n + 1, dtype=float)
    if name == "DECAY_LINEAR":
        return roll.apply(lambda y: y @ weights / weights.sum(), raw=True)
    weights -= weights.mean()
    ss = weights @ weights
    slope = roll.apply(lambda y: (y - y.mean()) @ weights / ss, raw=True)
    if name == "TS_SLOPE":
        return slope
    if name == "TS_RESI":
        return x - roll.mean() - slope * weights[-1]
    return (slope**2 * ss / (roll.var(ddof=0) * n)).where(roll.max() > roll.min()).clip(0, 1)


def pandas_call(name, values, args):
    x = values[0]
    point = {
        "LOG": lambda: np.log(x),
        "ABS": x.abs,
        "SIGN": lambda: np.sign(x),
        "POWER": lambda: x ** values[1],
        "WHERE": lambda: values[1].where(x != 0, values[2]).where(x.notna()),
    }
    if name in point:
        return point[name]()
    cs = x.groupby(level="date", sort=False)
    if name == "RANK":
        return cs.rank(pct=True)
    if name == "CS_SCALE":
        return x / x.abs().groupby(level="date").transform("sum")
    if name == "CS_ZSCORE":
        return (x - cs.transform("mean")) / cs.transform("std")
    if name == "CS_NEUTRALIZE":
        return x - x.groupby([x.index.get_level_values("date"), values[1]]).transform("mean")
    n = args[2 if name in {"CORRELATION", "COVARIANCE"} else 1].value
    if n > len(x):
        return x * np.nan
    if name in {"DELAY", "RETURNS"}:
        lag = x.groupby(level="symbol").shift(n)
        return lag if name == "DELAY" else x / lag - 1
    result = pd.Series(np.nan, index=x.index)
    for _, group in pd.concat(values[:2], axis=1).groupby(level="symbol", sort=False):
        result.loc[group.index] = _rolling(name, group, n, args).to_numpy()
    return result
