"""Snapshot opt-in belongs to the owner; Platform preserves its result."""

from dataclasses import dataclass, fields

import numpy as np
import pandas as pd
import pytest
from quant_backtest_core.daily.execution_sim.results import ExecutionAdjustedNavResult

from quant_platform.backtest import engine_daily


@pytest.mark.parametrize("options", [{}, {"retain_daily_positions": False}])
def test_default_snapshot_option_preserves_request_only_owner_call(monkeypatch, options):
    request, result = object(), object()

    def owner(actual):
        assert actual is request
        return result

    monkeypatch.setattr(engine_daily, "_run_daily", owner)
    assert engine_daily.run_daily(request, **options) is result


@pytest.mark.parametrize("value", [0, 1, None, "true", np.bool_(True)])
def test_snapshot_option_requires_actual_bool_before_owner(monkeypatch, value):
    def owner(*args, **kwargs):
        pytest.fail("invalid flag reached owner")

    monkeypatch.setattr(engine_daily, "_run_daily", owner)
    with pytest.raises(ValueError, match="retain_daily_positions must be bool"):
        engine_daily.run_daily(object(), retain_daily_positions=value)


def test_snapshot_opt_in_forwards_and_preserves_owner_result_fields(monkeypatch):
    @dataclass(frozen=True)
    class FutureOwnerResult(ExecutionAdjustedNavResult):
        position_snapshots: pd.DataFrame | None = None

    snapshots = pd.DataFrame({"symbol": ["A"], "quantity": [1.0]})
    # Empty owner tables suffice: this checks result transport, not a second ledger.
    values = {field.name: pd.DataFrame() for field in fields(ExecutionAdjustedNavResult)}
    values["summary"] = {"valuation_complete": False}
    values.pop("position_snapshots", None)
    result = FutureOwnerResult(**values, position_snapshots=snapshots)
    request = object()

    def owner(actual, **kwargs):
        assert actual is request
        assert kwargs["retain_daily_positions"] is True
        return result

    monkeypatch.setattr(engine_daily, "_run_daily", owner)
    actual = engine_daily.run_daily(request, retain_daily_positions=True)
    assert actual.position_snapshots is snapshots
    assert actual.summary["valuation_complete"] is False
    assert "stats" in actual.summary
