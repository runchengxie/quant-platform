# Portfolio optimization backend boundary

Language: English · [简体中文](portfolio-optimization-backends.md)

`portfolio_backtester` defines a framework-neutral optimization request and result. Backends operate on this contract; third-party solver objects do not leak into caller code.

## Current native backends

The registry implementations include:

- `native.equal_weight`: equal weights across the requested assets.
- `native.hrp`: the existing hierarchical risk parity implementation, projected into requested long-only weight bounds.
- `native.inverse_vol`: inverse recent-volatility preferences, projected into the requested bounds. The default lookback is 252 observations and the default exponent is `0.5`.
- `native.qp_min_variance`: a native minimum-variance QP using SciPy SLSQP, with optional linear exposure bounds and penalties toward anchor or previous weights.

These are reusable portfolio mechanisms. They do not assign strategy-specific meaning to scores, sectors, styles, or other exposure vectors.

## Request contract

`PortfolioOptimizationRequest` carries a return matrix and optional expected returns, previous weights, benchmark weights, anchor weights, covariance matrix, and `LinearExposureConstraint` values. It also carries long-only weight bounds and a covariance-shrinkage parameter.

Asset identities must match across request inputs and remain unique after conversion to strings. Covariance must be finite, symmetric, and ordered to match the return columns. Linear constraints name an exposure vector and may define a lower bound, an upper bound, or both. The current native request contract requires `long_only=True`.

The request keeps common caller inputs available even when a particular baseline does not use them. Backend output still must honor the requested asset set and weight rules. Equal weight, HRP, and inverse volatility reject any nonempty `linear_constraints` before calculation, including constraints that their output would happen to satisfy. Use a backend that supports these constraints, such as `native.qp_min_variance`.

## Results and validation

`PortfolioOptimizationResult` contains the backend name, normalized weights, JSON-compatible diagnostics, and schema version `portfolio_optimization_result.v1`. Validation checks asset identity, finite weights, a sum of 1, long-only behavior, requested per-asset bounds, every linear exposure bound, and serializable diagnostics. Exposure vectors and weights are aligned by asset identity; exposure values and resulting exposures must be finite. Linear lower and upper bounds use an absolute tolerance of `1e-7`, matching QP feasibility checks. Equal lower and upper bounds enforce equality within that tolerance. These checks also apply to results returned by external backends through `OptimizerRegistry`; validation never adjusts weights to satisfy a constraint.

For `native.qp_min_variance`, `diagnostics.constraint_residuals` records signed slack by constraint name. A lower bound uses the constraint name; an upper bound uses `<name>.upper`. Negative residuals indicate a violated bound. If the solver fails, equal weights are used only when that fallback satisfies the requested bounds; otherwise the call raises an error listing the violated bounds. The result schema remains unchanged.

The contract does not report equality-constraint rank or solution uniqueness. Rank analysis alone would not establish uniqueness once the objective, box bounds, and exposure constraints interact.

## Adding a backend

Keep adapters behind the common request/result contract. A new backend should record its solver and version, pass fixed scenario tests, return validated weights and diagnostics, and leave the native backends usable when an optional dependency is unavailable. No third-party optimizer adapter is currently registered in this module.

## Constrained rebalancing

Use `quant_platform.portfolio.constrained_rebalance` for small, dense, single-period
long-only research problems. Create a `RebalanceRequest(assets, covariance, risk_aversion)`.
Index the assets table by the union of holdings, candidates and benchmark names.
Align both covariance axes and every input exactly. Supply these decimal columns.

- `current` includes unsold positions and may sum to less than one. `benchmark` sums to one.
- `alpha` is a calibrated expected return over the covariance horizon. Use zero for risk-only studies.
- `lower` and `upper` constrain final weights. For active limits intersect them with benchmark
  weight plus the allowed deviations.
- `buy_limit` and `sell_limit` cap changes as fractions of starting NAV. Set both to zero
  for suspensions. Block purchases of dropped names and cap sales at sellable inventory.
- `buy_cost` and `sell_cost` are nonnegative rates per unit traded.

`optimize_rebalance(request)` maximizes expected return less linear costs, a
`turnover_penalty` per unit traded and half risk aversion times variance. Set
`active_risk=True` for variance relative to the benchmark. `gross_trade_limit` counts
both buys and sales without halving. `tracking_error_limit` uses the covariance horizon.
For relative industry or style limits, pair an asset-by-factor `exposures` table with
`active_bounds` indexed by those factors with lower and upper columns.

The LP checks linear feasibility before SLSQP. Invalid inputs or proven linear infeasibility
raise ValueError. Solver or verification failure raises RuntimeError and does not establish
infeasibility. Targets sum to one before fees. No lot rounding, cash reserve or fills are modeled.
Use `rebalance_report(request, target, observed, realized_cost=fees_over_nav)` at common
marks to compare exposures, forecast costs and violations (absolute tolerance 1e-7).
Actual fees remain unknown when omitted. Observed net weight changes cannot capture round trips.
