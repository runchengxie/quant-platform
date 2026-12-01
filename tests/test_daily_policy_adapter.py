"""Native synthetic owner feedback through the public Platform adapter."""

from dataclasses import replace
from itertools import pairwise

import numpy as np
import pandas as pd
import pytest
from quant_backtest_core.daily.contracts import ExecutionCalendar
from quant_backtest_core.daily.execution_sim import ExecutionSimConfig
from quant_backtest_core.daily.runner import run_daily as owner_run_daily

from quant_platform.backtest.engine_daily import build_daily_request, run_daily

DAYS = ("2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08")


def request(*, block_buy=False):
    positions = pd.DataFrame(
        [
            {"rebalance_date": d, "entry_date": e, "symbol": "A", "weight": 0.0}
            for d, e in pairwise(DAYS)
        ]
    )
    pricing = pd.DataFrame(
        [
            {
                "trade_date": d,
                "symbol": s,
                "close": 10.0 if s == "A" else 20.0,
                "amount": 1e6,
                "buy": not (block_buy and s == "B"),
                "sell": d != DAYS[2],
            }
            for d in DAYS[1:]
            for s in ("A", "B")
        ]
    )
    clocks = {
        d: {
            "schema_version": "research.clock.v1",
            "timezone": "Asia/Shanghai",
            "information_cutoff_at": f"{d}T15:00:00+08:00",
            "signal_at": f"{d}T15:00:01+08:00",
            "decision_at": f"{d}T15:00:02+08:00",
            "earliest_order_at": f"{e}T09:30:00+08:00",
            "execution_window_start_at": f"{e}T09:30:00+08:00",
            "execution_window_end_at": f"{e}T15:00:00+08:00",
            "valuation_at": f"{DAYS[-1]}T16:00:00+08:00",
            "timing_policy_id": "synthetic",
            "trading_calendar_ref": "synthetic",
        }
        for d, e in pairwise(DAYS)
    }
    return build_daily_request(
        positions=positions,
        pricing=pricing,
        calendar=ExecutionCalendar.from_dates("Asia/Shanghai", DAYS),
        decision_clocks=clocks,
        config=ExecutionSimConfig(
            enabled=True, portfolio_value=1000, participation_rate=1, liquidity_cols=("amount",)
        ),
        buy_tradable_col="buy",
        sell_tradable_col="sell",
    )


@pytest.mark.parametrize("block_buy", [False, True])
def test_native_feedback_and_owner_evidence_survive_platform(block_buy):
    seen = []

    def policy(observation):
        from quant_backtest_core.daily.decision_policy import DailyDecisionObservation

        assert type(observation) is DailyDecisionObservation
        seen.append(observation)
        with pytest.raises(TypeError):
            observation.shares["B"] = 999
        return {"B": 1.0} if len(seen) == 1 else {}

    r = request(block_buy=block_buy)
    assert set(r.positions.symbol) == {"A"}
    result = run_daily(r, decision_policy=policy, decision_universe=("A", "B"))
    assert len(seen) == 3
    expected = {} if block_buy else {"B": 50.0}
    assert dict(seen[1].shares) == expected
    assert dict(seen[2].shares) == expected  # Failed sale retains genuine residual.
    assert seen[1].completed_session == DAYS[1]
    assert seen[2].sellable_shares is None and seen[2].receivables is None
    assert result.summary["decision_policy"]["profile"] == (
        "local-asia-shanghai-regular-prior-close.v1"
    )
    assert "stats" in result.summary
    if block_buy:
        assert result.fills.empty
    else:
        assert result.fills.symbol.tolist() == ["B", "B"]
        assert result.fills.side.tolist() == ["buy", "sell"]
        assert result.fills.filled_notional.tolist() == [1000.0, 1000.0]
    assert result.daily.iloc[-1].cash == 1000


def test_default_static_financial_tables_remain_owned_and_unchanged():
    r = request()
    r = replace(r, positions=r.positions.assign(weight=0.5))
    actual, expected = run_daily(r), owner_run_daily(r)
    for field in (
        "daily",
        "orders",
        "fills",
        "valuation_marks",
        "symbol_attribution",
        "daily_attribution",
    ):
        pd.testing.assert_frame_equal(getattr(actual, field), getattr(expected, field))


def test_owner_rejects_invalid_policy_weight_through_platform():
    with pytest.raises(ValueError, match="invalid weight"):
        run_daily(
            request(), decision_policy=lambda o: {"B": np.bool_(True)}, decision_universe=("A", "B")
        )
