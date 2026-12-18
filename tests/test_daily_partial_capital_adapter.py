"""Neutral installed-owner partial-capital and snapshot transport."""

from dataclasses import replace

import pandas as pd
from quant_backtest_core.daily.decision_intents import PartialCapitalRebalance, Rebalance
from quant_backtest_core.daily.decision_policy import DAILY_PARTIAL_CAPITAL_PROFILE
from quant_backtest_core.daily.runner import run_daily as owner_run_daily
from test_daily_policy_adapter import DAYS, request

from quant_platform.backtest.engine_daily import run_daily


def test_actual_partial_capital_owner_snapshots_and_unknown_coverage_survive_platform():
    r = request()
    pricing = r.pricing.assign(buy=True, sell=True).copy()
    pricing.loc[pricing.symbol.eq("A") & pricing.trade_date.eq(DAYS[2]), "close"] = float("nan")
    pricing.loc[pricing.symbol.eq("A") & pricing.trade_date.eq(DAYS[3]), "close"] = 12.0
    r = replace(
        r,
        pricing=pricing,
        price_basis="adjusted",
        layout=replace(r.layout, quantity_unit="adjusted_share", price_unit="CNY/adjusted_share"),
    )
    intents = [
        Rebalance({"A": 0.4, "B": 0.4}),
        PartialCapitalRebalance({"B": 0.5}, frozenset({"A"}), frozenset({"A"})),
        PartialCapitalRebalance({"B": 1.0}, frozenset({"A"}), frozenset({"A"})),
    ]

    def execute(fn):
        remaining = iter(intents)
        return fn(
            r,
            decision_policy=lambda observation: next(remaining),
            decision_universe=("A", "B"),
            decision_profile=DAILY_PARTIAL_CAPITAL_PROFILE,
            retain_daily_positions=True,
        )

    actual, expected = execute(run_daily), execute(owner_run_daily)
    for name in ("daily", "orders", "fills", "valuation_marks", "position_snapshots"):
        pd.testing.assert_frame_equal(getattr(actual, name), getattr(expected, name))
    assert actual.summary["execution_summary"] == expected.summary["execution_summary"]
    assert actual.summary["partial_capital"] == expected.summary["partial_capital"]
    assert actual.summary["decision_policy"] == expected.summary["decision_policy"]
    assert actual.daily.cash.tolist() == [200.0, 300.0, 0.0]
    assert actual.position_snapshots.query("symbol == 'A'").shares.tolist() == [40.0] * 3
    assert actual.position_snapshots.query("symbol == 'B'").shares.tolist() == [20.0, 15.0, 30.0]
    assert actual.valuation_marks.endpoint_complete.tolist() == [True, False, True]
    assert actual.summary["execution_summary"]["cumulative_return"] is None
    assert [row["capital"] for row in actual.summary["partial_capital"]["records"]] == [600.0] * 2
    assert "stats" in actual.summary
