"""Single-period, long-only research targets and independent fill diagnostics."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize

_TOL = 1e-7
_COLUMNS = [
    "current",
    "benchmark",
    "alpha",
    "lower",
    "upper",
    "buy_limit",
    "sell_limit",
    "buy_cost",
    "sell_cost",
]


@dataclass(frozen=True)
class RebalanceRequest:
    """All rates, covariance and risk limits use one common holding period."""

    assets: pd.DataFrame
    covariance: pd.DataFrame
    risk_aversion: float
    gross_trade_limit: float = 2.0
    tracking_error_limit: float | None = None
    active_bounds: pd.DataFrame | None = None
    exposures: pd.DataFrame | None = None
    active_risk: bool = False
    turnover_penalty: float = 0.0


def _values(frame, index, columns):
    if not frame.index.equals(index) or not frame.columns.is_unique:
        raise ValueError("expected aligned assets and unique columns")
    values = frame.loc[:, columns].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("nonfinite inputs")
    return values


def _validate(request):
    frame = request.assets
    index = frame.index
    if index.empty or not index.is_unique or index.hasnans:
        raise ValueError("expected unique nonmissing assets")
    data = _values(frame, index, _COLUMNS)
    if (np.delete(data, 2, axis=1) < 0).any() or (data[:, 4] > 1).any():
        raise ValueError("invalid weights, limits or costs")
    if data[:, 0].sum() > 1 + _TOL or abs(data[:, 1].sum() - 1) > _TOL:
        raise ValueError("current must be unlevered and benchmark fully invested")
    scalars = [request.risk_aversion, request.gross_trade_limit, request.turnover_penalty]
    if request.tracking_error_limit is not None:
        scalars.append(request.tracking_error_limit)
    if not np.isfinite(scalars).all() or min(scalars) < 0:
        raise ValueError("invalid risk or turnover settings")
    if not request.covariance.columns.equals(index):
        raise ValueError("covariance axes must match assets")
    cov = _values(request.covariance, index, index)
    if not np.allclose(cov, cov.T, atol=1e-12, rtol=0) or np.linalg.eigvalsh(cov).min() < -1e-12:
        raise ValueError("expected symmetric positive semidefinite covariance")
    return data.T, cov


def _factors(request):
    limits = request.active_bounds
    factors = request.exposures
    if factors is None and limits is None:
        return np.empty((0, len(request.assets))), np.empty((0, 2)), []
    if limits is None or factors is None or not factors.columns.equals(limits.index):
        raise ValueError("expected active bounds for each exposure")
    matrix = _values(factors, request.assets.index, limits.index).T
    return matrix, _values(limits, limits.index, ["lower", "upper"]), list(limits.index)


def _risk(vector, cov):
    return float(np.sqrt(max(float(vector @ cov @ vector), 0.0)))


def assess_rebalance(request: RebalanceRequest, weights: pd.Series) -> dict:
    """Reprice a target or observed holdings using the same decision-time assumptions."""
    (old, base, alpha, low, high, buy, sell, buy_rate, sell_rate), cov = _validate(request)
    factors, bounds, names = _factors(request)
    w = _values(weights.to_frame("weight"), request.assets.index, ["weight"]).ravel()
    delta = w - old
    active = w - base
    exposure = factors @ active
    gross = float(abs(delta).sum())
    cost = float(buy_rate @ delta.clip(min=0) + sell_rate @ (-delta).clip(min=0))
    te = _risk(active, cov)
    violations = {
        "budget": abs(float(w.sum()) - 1),
        "lower": float((low - w).max()),
        "upper": float((w - high).max()),
        "buy_limit": float((delta - buy).max()),
        "sell_limit": float((-delta - sell).max()),
        "gross_trade": gross - request.gross_trade_limit,
        "exposures": float(
            max((bounds[:, 0] - exposure).max(initial=0), (exposure - bounds[:, 1]).max(initial=0))
        ),
    }
    if request.tracking_error_limit is not None:
        violations["tracking_error"] = te - request.tracking_error_limit
    return {
        "gross_trade": gross,
        "estimated_cost": cost,
        "expected_return": float(alpha @ w),
        "net_expected_return": float(alpha @ w) - cost,
        "volatility": _risk(w, cov),
        "tracking_error": te,
        "active_exposures": dict(zip(names, exposure.tolist(), strict=True)),
        "violations": {key: max(value, 0.0) for key, value in violations.items()},
    }


def _linear_system(request, old, base):
    # Variables are final weights and absolute trades. Both sides have nonnegative costs.
    factors, bounds, _ = _factors(request)
    n = len(old)
    eye = np.eye(n)
    rows = np.block([[eye, -eye], [-eye, -eye]])
    rhs = np.r_[old, -old]
    extra = np.vstack([factors, -factors])
    shifted = bounds + (factors @ base)[:, None]
    rows = np.vstack(
        [rows, np.hstack([extra, np.zeros_like(extra)]), np.r_[np.zeros(n), np.ones(n)]]
    )
    rhs = np.r_[rhs, shifted[:, 1], -shifted[:, 0], request.gross_trade_limit]
    return rows, rhs, np.r_[np.ones(n), np.zeros(n)]


def optimize_rebalance(request: RebalanceRequest) -> pd.Series:
    """Return a verified, fully invested target. Never fall back to unconstrained weights."""
    (old, base, alpha, low, high, buy, sell, buy_cost, sell_cost), cov = _validate(request)
    n = len(old)
    lower = np.maximum(low, old - sell)
    upper = np.minimum(high, old + buy)
    if (lower > upper).any():
        raise ValueError("infeasible trade and holding bounds")
    box = list(zip(lower, upper, strict=True)) + [(0, 1)] * n
    a, b, budget = _linear_system(request, old, base)
    start = linprog(1 - budget, A_ub=a, b_ub=b, A_eq=budget[None], b_eq=[1], bounds=box)
    if start.status == 2:
        raise ValueError("infeasible linear rebalance constraints")
    if not start.success:
        raise RuntimeError(start.message)

    constraints = [
        {"type": "eq", "fun": lambda x: budget @ x - 1, "jac": lambda x: budget},
        {"type": "ineq", "fun": lambda x: b - a @ x, "jac": lambda x: -a},
    ]
    limit = request.tracking_error_limit
    if limit is not None:
        constraints.append(
            {
                "type": "ineq",
                "fun": lambda x: limit - _risk(x[:n] - base, cov),
                "jac": lambda x: np.r_[
                    -cov @ (x[:n] - base) / max(_risk(x[:n] - base, cov), 1e-15), np.zeros(n)
                ],
            }
        )
    linear = np.r_[
        (buy_cost - sell_cost) / 2 - alpha, (buy_cost + sell_cost) / 2 + request.turnover_penalty
    ]

    def objective(x):
        vector = x[:n] - base if request.active_risk else x[:n]
        gradient = request.risk_aversion * (cov @ vector)
        return linear @ x + vector @ gradient / 2, linear + np.r_[gradient, np.zeros(n)]

    result = minimize(
        objective,
        start.x,
        jac=True,
        method="SLSQP",
        bounds=box,
        constraints=constraints,
        options={"ftol": 1e-12, "maxiter": 1000},
    )
    if not result.success:
        raise RuntimeError(f"rebalance solve failed: {result.message}")
    weights = pd.Series(result.x[:n], index=request.assets.index, name="weight")
    if max(assess_rebalance(request, weights)["violations"].values()) > _TOL:
        raise RuntimeError("rebalance failed independent validation")
    return weights


def rebalance_report(
    request: RebalanceRequest,
    target: pd.Series,
    observed: pd.Series,
    *,
    realized_cost: float | None = None,
) -> dict:
    """Compare holdings at common marks. Realized fees are supplied by the caller."""
    if realized_cost is not None and (not np.isfinite(realized_cost) or realized_cost < 0):
        raise ValueError("invalid realized cost")
    return {
        "before": assess_rebalance(request, request.assets["current"]),
        "target": assess_rebalance(request, target),
        "observed": assess_rebalance(request, observed),
        "realized_cost": realized_cost,
        "target_gap_l1": float(abs(observed - target).sum()),
    }
