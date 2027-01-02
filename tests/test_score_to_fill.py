"""Selection and execution assumptions for the public replay."""

import runpy
from pathlib import Path

import pytest

request_for = runpy.run_path(str(Path(__file__).parents[1] / "scripts/examples/score_to_fill.py"))[
    "request_for"
]


def test_selection_uses_previous_session_scores():
    for scores, name in [((2, 1), "AAA"), ((1, 2), "BBB")]:
        request = request_for(scores, 10, 100)
        session = request["sessions"][0]
        order = session["orders"][0]
        assert order["symbol"] == name == request["instruments"][0]["symbol"]
        assert order["information_ts_ns"] < session["open_ts_ns"] < session["valuation_ts_ns"]
        assert session["session_date"] == "2025-01-03"
        assert session["quotes"][0]["ask_size"] == "100"
        assert order["quantity"] == "200"
        assert request["fee_bps"] == "10"


def test_replay_rejects_invalid_assumptions():
    with pytest.raises(ValueError):
        request_for((2, 1), -1, 200)
    with pytest.raises(ValueError):
        request_for((2, 1), 10, 0)
