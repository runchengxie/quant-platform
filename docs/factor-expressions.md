# Daily factor expressions

Use `alpha_research.factor_expression.evaluate_factors(panel, formulas, backend="polars")`
on a numeric pandas panel with unique non-null symbol/date index keys sorted within symbol.
Install Polars 1.44.2 or the locked dev group for the optional backend. Pandas is the default.
Only arithmetic, single comparisons and registered functions are accepted.
Identical AST subtrees share results within one call. Peak memory includes intermediates.

| Operation | Daily v1 definition |
|---|---|
| DELAY, RETURNS | n observed rows back per symbol, simple fractional return |
| TS_MEAN, TS_SUM, TS_MIN, TS_MAX, STDDEV | trailing n observations including today, sample standard deviation |
| TS_RANK, TS_QUANTILE(x,n,q) | average percentile of last value, linear quantile with literal q in [0,1] |
| TS_SLOPE, TS_RSQUARE, TS_RESI | OLS on 1..n with intercept, slope per observation, R² or final residual. Require n ≥ 2 |
| CORRELATION, COVARIANCE | Pearson or sample covariance of two series, window last |
| DECAY_LINEAR | weights 1..n normalized by their sum |
| RANK, CS_SCALE, CS_ZSCORE | within supplied date, average percentile, divide by absolute sum, sample z-score |
| CS_NEUTRALIZE(x,g) | subtract date and numeric group mean, missing group excluded |
| LOG, ABS, SIGN, POWER, WHERE | natural log, absolute, sign, real power, nonzero selects second argument. Missing condition stays missing |

Windows require every observation. Input and intermediate nonfinite values become missing.
Cross-sections exclude missing observations. Constant series have undefined correlation
and R². Lookback is a conservative history budget adding n for each nested window,
taking the maximum across siblings. Windows count rows, so supply explicit missing
sessions if gaps must break windows. Near ties can amplify floating point differences.

```python
from alpha_research.factor_dataset import FactorDataset

# read_asset(universe, frequency) returns the PIT panel and exchange DatetimeIndex
study = FactorDataset("sample", reader=read_asset)
study.add_feature("trend", "RANK(TS_SLOPE(CLOSE,20)/CLOSE)")
study.set_target("next_open_to_following_open")
panel = study.prepare(backend="polars")
daily_rank_ic = study.evaluate()
```

The reader owns asset versioning, point-in-time membership and close availability.
Only pass eligible inputs. Membership filters precede ranking. Missing T+1 or T+2
open gives a missing label. Persist study.specs with the asset receipt and purge
cross-split labels before training. The daily diagnostic makes no trading claim.

Run `uv run python scripts/benchmark_factor_batch.py pandas` and repeat with
`polars` in a fresh process for wall time and Linux peak RSS on synthetic inputs.
