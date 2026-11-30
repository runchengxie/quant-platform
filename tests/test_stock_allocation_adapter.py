"""Synthetic Platform pass-through checks; Engine owns award accounting."""

import json
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal
from quant_backtest_core.daily.contracts import ExecutionCalendar
from quant_backtest_core.daily.execution_sim import (
    CorporateAction,
    ExecutionSimConfig,
    simulate_execution_adjusted_nav,
)
from quant_backtest_core.daily.stock_allocations import StockAllocation

from quant_platform.backtest.engine_daily import build_daily_request, run_daily

DAYS = ["2020-01-03", "2020-01-06", "2020-01-07", "2020-01-08"]


def inputs():
    positions = pd.DataFrame(
        {
            "rebalance_date": ["2020-01-02", "2020-01-07"],
            "entry_date": [DAYS[0], DAYS[-1]],
            "symbol": ["A", "A"],
            "weight": [1.0, 0.0],
        }
    )
    prices = pd.DataFrame(
        {
            "trade_date": DAYS,
            "symbol": ["A"] * 4,
            "close": [10.0] + [10 / 1.45] * 3,
            "amount": [1e6] * 4,
        }
    )
    clocks = {}
    for decision, entry in zip(positions.rebalance_date, positions.entry_date, strict=True):
        clocks[decision] = {
            "schema_version": "research.clock.v1",
            "timezone": "Asia/Shanghai",
            "information_cutoff_at": f"{decision}T15:00:00+08:00",
            "signal_at": f"{decision}T15:00:01+08:00",
            "decision_at": f"{decision}T15:00:02+08:00",
            "earliest_order_at": f"{entry}T09:30:00+08:00",
            "execution_window_start_at": f"{entry}T09:30:00+08:00",
            "execution_window_end_at": f"{entry}T15:00:00+08:00",
            "valuation_at": f"{DAYS[-1]}T16:00:00+08:00",
            "timing_policy_id": "synthetic",
            "trading_calendar_ref": "synthetic",
        }
    return {
        "positions": positions,
        "pricing": prices,
        "calendar": ExecutionCalendar.from_dates("Asia/Shanghai", DAYS),
        "decision_clocks": clocks,
        "config": ExecutionSimConfig(
            enabled=True,
            portfolio_value=1010,
            participation_rate=1,
            liquidity_cols=("amount",),
            enforce_t1=True,
            sell_round_lot=100,
        ),
        "corporate_actions": (
            CorporateAction(
                event_id="synthetic-stock",
                symbol="A",
                available_date="2020-01-02",
                record_date=DAYS[0],
                ex_date=DAYS[1],
                cash_per_share=0,
                stock_per_share=0.45,
                stock_tradable_date=DAYS[2],
            ),
        ),
    }


def award(quantity):
    return StockAllocation(
        event_id="synthetic-stock",
        symbol="A",
        account_ref="synthetic-account",
        record_shares=101,
        allocated_shares=quantity,
        available_date=DAYS[1],
        effective_date=DAYS[1],
        source_ref="synthetic:account-award",
        source_sha256="a" * 64,
    )


@pytest.mark.parametrize("quantity", [45, 46])
def test_builder_preserves_integer_award_and_owner_financial_tables(quantity):
    values = inputs()
    allocation = award(quantity)
    request = build_daily_request(
        **values, account_ref="synthetic-account", stock_allocations=[allocation]
    )
    assert request.account_ref == "synthetic-account"
    assert request.stock_allocations == (allocation,)
    assert request.stock_allocations[0] is allocation
    actual = run_daily(request)
    owned = simulate_execution_adjusted_nav(
        values["positions"],
        values["pricing"],
        values["config"],
        price_col="close",
        price_basis="raw",
        corporate_actions=values["corporate_actions"],
        account_ref="synthetic-account",
        stock_allocations=(allocation,),
    )
    for table in ("daily", "orders", "fills", "holdings", "actions"):
        assert_frame_equal(getattr(actual, table), getattr(owned, table), check_exact=True)
    from quant_backtest_core.daily.runner import run_daily as run_owner

    assert_frame_equal(actual.valuation_marks, run_owner(request).valuation_marks, check_exact=True)
    assert actual.actions.allocated_stock_shares.dropna().tolist() == [quantity, quantity]
    assert actual.actions.allocation_source_ref.dropna().tolist() == ["synthetic:account-award"] * 2
    assert actual.daily.invested_value.iloc[-1] == 0


@pytest.mark.parametrize("account", [None, "another-account"])
def test_builder_leaves_account_binding_rejection_with_engine(account):
    with pytest.raises(ValueError, match=r"account_ref|account"):
        build_daily_request(**inputs(), account_ref=account, stock_allocations=(award(45),))


def test_default_request_and_sdk_wire_keep_legacy_shape():
    values = inputs()
    values["config"] = replace(values["config"], sell_round_lot=None)
    request = build_daily_request(**values)
    assert request.account_ref is None and request.stock_allocations == ()
    assert "allocation_source_ref" not in run_daily(request).actions.columns
    from quant_backtest_engine.product import manifest_to_json, parse_manifest

    wire = json.loads((Path(__file__).parent / "fixtures/engine_daily/daily.json").read_text())
    assert "account_ref" not in wire["settings"]
    assert "stock_allocations" not in wire["tapes"]
    assert manifest_to_json(parse_manifest(wire)) == wire


def test_sdk_wire_uses_same_engine_allocation_record(tmp_path):
    from quant_backtest_core.backends.daily import DailyBackend
    from quant_backtest_core.backends.protocol import BackendContext
    from quant_backtest_engine.product import manifest_to_json, parse_manifest

    fixtures = Path(__file__).parent / "fixtures/engine_daily"
    wire = json.loads((fixtures / "daily.json").read_text())
    (tmp_path / "daily-calendar.json").write_bytes((fixtures / "daily-calendar.json").read_bytes())
    wire["inline_inputs"]["positions"] = wire["inline_inputs"]["positions"][:1]
    wire["settings"]["decision_clocks"].pop("2020-01-06")
    wire["settings"]["config"]["portfolio_value"] = "1010"
    wire["initial_account"]["cash"] = "1010"
    wire["settings"]["account_ref"] = "synthetic-account"
    wire["tapes"]["corporate_actions"] = [
        {
            "event_id": "synthetic-stock",
            "symbol": "A",
            "available_date": "2020-01-02",
            "record_date": DAYS[0],
            "ex_date": DAYS[1],
            "cash_per_share": "0",
            "cash_pay_date": None,
            "stock_per_share": "0.45",
            "stock_tradable_date": DAYS[2],
            "withholding_rate": "0",
        }
    ]
    wire["tapes"]["stock_allocations"] = [
        {
            "event_id": "synthetic-stock",
            "symbol": "A",
            "account_ref": "synthetic-account",
            "record_shares": "101",
            "allocated_shares": "45",
            "available_date": DAYS[1],
            "effective_date": DAYS[1],
            "source_ref": "synthetic:wire-award",
            "source_sha256": "b" * 64,
        }
    ]
    manifest = parse_manifest(wire)
    assert manifest_to_json(manifest) == wire
    context = BackendContext(tmp_path, tmp_path)
    request = DailyBackend(context)._prepare(manifest, context)
    assert request.stock_allocations[0].record_shares == 101
    result = run_daily(request)
    assert result.actions.allocated_stock_shares.dropna().tolist() == [45, 45]
    assert result.actions.allocation_source_ref.dropna().tolist() == ["synthetic:wire-award"] * 2
