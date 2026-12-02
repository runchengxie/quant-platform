"""Real synthetic Core v2 decisions through the public Platform bridge."""

from dataclasses import replace

import pandas as pd
import pytest
from quant_backtest_core.daily.decision_policy import (
    DAILY_DECISION_INTENTS_PROFILE,
    NoRebalance,
    Rebalance,
)
from quant_backtest_core.daily.runner import run_daily as owner_run_daily
from test_daily_policy_adapter import DAYS, request

from quant_platform.backtest.engine_daily import run_daily


def run(actions, req=None, **options):
    decisions = iter(actions)
    return run_daily(
        req or request(),
        decision_policy=lambda observation: next(decisions),
        decision_universe=("A", "B"),
        decision_profile=DAILY_DECISION_INTENTS_PROFILE,
        **options,
    )


def test_no_rebalance_and_empty_liquidation_reach_the_native_owner():
    skipped = run([Rebalance({"A": 0.5}), NoRebalance("hold"), NoRebalance("hold")])
    exited = run([Rebalance({"A": 0.5}), Rebalance({}), Rebalance({})])
    assert skipped.daily.iloc[-1].invested_value == 500
    assert exited.daily.iloc[-1].invested_value == 0
    assert len(skipped.orders) == 1
    assert skipped.summary["decision_policy"]["decisions"][1]["reason_code"] == "hold"
    assert "stats" in skipped.summary


def test_protected_pending_buy_retains_native_creation_and_deadline():
    r = request(block_buy=True)
    r = replace(r, config=replace(r.config, buy_max_days=3, zero_fill_abort_days_buy=None))
    result = run([Rebalance({"B": 0.4}), Rebalance({"A": 0.5}, {"B"}), NoRebalance("hold")], r)
    b = result.orders.loc[result.orders.symbol.eq("B")]
    assert len(b) == 1
    assert b.iloc[0].rebalance_date == DAYS[0].replace("-", "")
    assert b.iloc[0].requested_notional == 400
    assert b.iloc[0].status == "cancelled_buy_deadline"
    assert result.daily.iloc[-1].invested_value == 500


def test_completed_valuation_requirement_is_enforced_before_callback():
    calls = []
    with pytest.raises(ValueError, match="required completed-session"):
        run_daily(
            request(),
            decision_policy=lambda o: calls.append(o) or NoRebalance("hold"),
            decision_universe=("A", "B"),
            decision_profile=DAILY_DECISION_INTENTS_PROFILE,
            require_completed_valuation=True,
        )
    assert calls == []
    result = run(
        [NoRebalance("hold")] * 3,
        require_completed_valuation=True,
        allow_initial_cash_bootstrap=True,
    )
    assert result.daily.cash.tolist() == [1000, 1000, 1000]


def test_v2_native_evidence_and_default_financial_tables_are_unmodified():
    r = request()
    r = replace(r, positions=r.positions.assign(weight=0.5))
    expected = owner_run_daily(r)
    static = run_daily(r)
    typed = run([Rebalance({"A": 0.5})] * 3, r)
    for result in (static, typed):
        for field in (
            "daily",
            "orders",
            "fills",
            "valuation_marks",
            "symbol_attribution",
            "daily_attribution",
        ):
            pd.testing.assert_frame_equal(getattr(result, field), getattr(expected, field))


def test_nondefault_options_without_policy_are_rejected_by_owner():
    with pytest.raises(ValueError, match="decision options require"):
        run_daily(request(), decision_profile=DAILY_DECISION_INTENTS_PROFILE)


def test_native_protected_budget_rejection_context_propagates_unchanged():
    from quant_backtest_core.daily.decision_intents import DailyPlanningRejected

    r = request(block_buy=True)
    r = replace(r, config=replace(r.config, buy_max_days=3, zero_fill_abort_days_buy=None))
    with pytest.raises(DailyPlanningRejected) as failure:
        run([Rebalance({"B": 0.8}), Rebalance({"A": 0.5}, {"B"})], r)
    assert failure.value.context.reason_code == "protected_budget_exceeded"
    assert failure.value.context.account_complete is False
    assert failure.value.context.native_order_cancellations == ()


def test_false_like_nonbool_option_still_reaches_strict_owner_validation():
    with pytest.raises(ValueError, match="flags must be bool"):
        run_daily(request(), require_completed_valuation=0)
