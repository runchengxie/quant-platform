"""Select one synthetic name and save a raw v2 request for independent replay."""

import argparse
import json
from pathlib import Path

import pandas as pd
from quant_backtest_engine import EngineClient

from quant_platform.portfolio import StrategySpec, construct_positions_from_strategy


def request_for(scores: tuple[int, int], fee_bps: int, available: int) -> dict:
    if not 0 <= fee_bps <= 100 or available not in (100, 200):
        raise ValueError("Expected 0 to 100 basis points and 100 or 200 available shares")
    dates = pd.to_datetime(["2025-01-02", "2025-01-03"])
    frame = pd.DataFrame(
        {
            "trade_date": dates.repeat(2),
            "symbol": ["AAA", "BBB"] * 2,
            "signal": [*scores, 0, 0],
            "close": [10, 20, 11, 19],
        }
    )
    target = construct_positions_from_strategy(
        frame,
        strategy=StrategySpec(
            name="demo",
            type="topk_buffered_long_only",
            score_col="signal",
            top_k=1,
            weighting="equal",
        ),
        price_col="close",
        rebalance_dates=[dates[0]],
        shift_days=1,
    ).iloc[0]
    symbol = target["symbol"]
    opening = int(pd.Timestamp(target["entry_date"], tz="Asia/Shanghai").value) + 34200 * 10**9
    mark = opening + 19800 * 10**9
    prices = frame.loc[frame.symbol == symbol, "close"].tolist()
    quotes = [
        {
            "symbol": symbol,
            "ts_ns": clock,
            "bid": str(price),
            "ask": str(price),
            "bid_size": "200",
            "ask_size": str(available),
            "tradable": True,
            "limit_up": False,
            "limit_down": False,
        }
        for clock, price in zip((opening, mark), prices, strict=True)
    ]
    return {
        "schema_version": "engine_request.v2",
        "currency": "CNY",
        "price_basis": "raw",
        "initial_cash": "10000",
        "fee_bps": str(fee_bps),
        "enforce_t1": True,
        "instruments": [{"symbol": symbol, "price_precision": 2, "buy_lot": 100}],
        "required_capabilities": ["session_ledger"],
        "sessions": [
            {
                "session_date": dates[1].date().isoformat(),
                "open_ts_ns": opening,
                "valuation_ts_ns": mark,
                "quotes": quotes,
                "orders": [
                    {
                        "id": "buy",
                        "symbol": symbol,
                        "information_ts_ns": int(
                            pd.Timestamp("2025-01-02 15:00", tz="Asia/Shanghai").value
                        ),
                        "side": "buy",
                        "quantity": "200",
                    }
                ],
            }
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fee-bps", type=int, default=10)
    parser.add_argument("--available", type=int, choices=(100, 200), default=200)
    args = parser.parse_args()
    request = request_for((2, 1), args.fee_bps, args.available)
    result = EngineClient(args.engine, args.sha256).run_sessions(request)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, value in (("request", request), ("direct", result)):
        (args.output / f"{name}.json").write_text(json.dumps(value, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("orders", "fills", "daily_ledger")}))


if __name__ == "__main__":
    main()
