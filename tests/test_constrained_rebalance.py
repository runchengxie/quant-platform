from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from quant_platform.portfolio.constrained_rebalance import (
    RebalanceRequest,
    assess_rebalance,
    optimize_rebalance,
    rebalance_report,
)


@pytest.fixture
def request_case():
    assets = pd.DataFrame(
        {
            "current": [0.4, 0.6, 0],
            "benchmark": [0, 0.5, 0.5],
            "alpha": [0, 0, 0.1],
            "lower": 0,
            "upper": 1,
            "buy_limit": [0, 1, 1],
            "sell_limit": 1.0,
            "buy_cost": 0.001,
            "sell_cost": 0.002,
        },
        index=list("ABC"),
    )
    covariance = pd.DataFrame(np.eye(3) * 0.01, index=assets.index, columns=assets.index)
    return RebalanceRequest(assets, covariance, 0)


@pytest.mark.parametrize("sell", [0.0, 0.1, 0.4])
def test_excluded_holding_and_partial_sale(request_case, sell):
    req = request_case
    req.assets.loc["A", "sell_limit"] = sell
    w = optimize_rebalance(req)
    assert w.tolist() == pytest.approx([0.4 - sell, 0, 0.6 + sell], abs=1e-7)
    report = rebalance_report(req, w, req.assets.current, realized_cost=0)
    assert report["target"]["estimated_cost"] == pytest.approx(0.003 * (0.6 + sell))
    assert report["observed"]["gross_trade"] == 0
    assert report["realized_cost"] == 0
    assert report["target_gap_l1"] == pytest.approx(2 * (0.6 + sell))


def test_budget_and_cost(request_case):
    req = replace(request_case, gross_trade_limit=0.2)
    assert optimize_rebalance(req)["C"] == pytest.approx(0.1)
    req.assets.loc["C", "buy_cost"] = 0.2
    assert optimize_rebalance(req).tolist() == pytest.approx([0.4, 0.6, 0], abs=1e-7)


def test_active_risk_and_exposures(request_case):
    req = replace(request_case, tracking_error_limit=0.01)
    w = optimize_rebalance(req)
    assert assess_rebalance(req, w)["tracking_error"] == pytest.approx(0.01)
    req = replace(
        req,
        exposures=pd.DataFrame({"sector": [0, 0, 1]}, index=w.index),
        active_bounds=pd.DataFrame({"lower": [-0.02], "upper": [0.02]}, index=["sector"]),
    )
    assert optimize_rebalance(req)["C"] == pytest.approx(0.52)
    assert assess_rebalance(req, w)["violations"]["exposures"] > 0


def test_infeasible_has_no_fallback(request_case):
    request_case.assets.loc["A", "upper"] = 0
    with pytest.raises(ValueError, match="infeasible"):
        optimize_rebalance(replace(request_case, gross_trade_limit=0.1))


def test_reject_invalid_covariance_and_misalignment(request_case):
    with pytest.raises(ValueError, match="aligned"):
        assess_rebalance(request_case, request_case.assets.current.iloc[::-1])
    request_case.covariance.iloc[0, 0] = -0.1
    with pytest.raises(ValueError, match="semidefinite"):
        optimize_rebalance(request_case)


def test_active_risk_and_turnover_penalty(request_case):
    assets = request_case.assets
    assets[["alpha", "buy_cost", "sell_cost"]] = 0.0
    req = replace(request_case, active_risk=True, risk_aversion=10)
    assert optimize_rebalance(req).tolist() == pytest.approx([0, 0.5, 0.5], abs=1e-6)
    frozen = replace(req, turnover_penalty=0.5)
    assert optimize_rebalance(frozen).tolist() == pytest.approx([0.4, 0.6, 0], abs=1e-7)


def test_buy_block_and_directional_costs(request_case):
    assets = request_case.assets
    assets.loc["C", "buy_limit"] = 0.0
    assert optimize_rebalance(request_case)["C"] == pytest.approx(0)
    assets.loc["A", "sell_cost"] = 0.02
    report = assess_rebalance(request_case, assets.benchmark)
    assert report["estimated_cost"] == pytest.approx(0.4 * 0.02 + 0.1 * 0.002 + 0.5 * 0.001)
    assert report["violations"]["buy_limit"] == pytest.approx(0.5)


def test_impossible_tracking_limit_fails_closed(request_case):
    req = replace(request_case, tracking_error_limit=0.001, gross_trade_limit=0)
    with pytest.raises(RuntimeError, match="rebalance"):
        optimize_rebalance(req)
