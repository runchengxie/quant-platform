# Run your first backtest

Language: English · [简体中文](first-backtest.zh-CN.md)

This guide uses a small synthetic dataset to demonstrate the full flow from scores and an execution model to backtest results. Prices and signals are for learning the API only; they do not express investment views.

## 1. Prepare data

The backtest input is a `pandas.DataFrame`. The smallest example uses these columns:

| Column | Meaning |
| --- | --- |
| `trade_date` | Trading date |
| `symbol` | Security identifier |
| `signal` | Score used to rank and select securities |
| `close` | Price used by the execution model |

The four synthetic securities below span three trading days and are ranked again each day:

```python
import pandas as pd

scores = pd.DataFrame(
    {
        "trade_date": pd.to_datetime(["2020-01-01"] * 4 + ["2020-01-02"] * 4 + ["2020-01-03"] * 4),
        "symbol": ["A", "B", "C", "D"] * 3,
        "signal": [4.0, 3.0, 2.0, 1.0, 3.0, 4.0, 2.0, 1.0, 3.0, 4.0, 2.0, 1.0],
        "close": [
            100.0,
            100.0,
            100.0,
            100.0,
            110.0,
            90.0,
            105.0,
            100.0,
            121.0,
            81.0,
            110.25,
            100.0,
        ],
    }
)
```

## 2. Configure the execution model

The execution model defines entry and exit prices, costs, and slippage. Explicit transaction costs are set to zero here to keep the example easy to follow:

```python
from portfolio_backtester.execution import build_execution_model

execution = build_execution_model(
    {"entry": {"price_col": "close"}, "exit": {"price_col": "close"}},
    default_cost_bps=0.0,
    default_exit_price_policy="strict",
    default_exit_fallback_policy="ffill",
    default_price_col="close",
)
```

## 3. Configure the strategy and backtest

`StrategySpec` describes security selection and target weighting. `BacktestSpec` combines the strategy, execution model, and backtest schedule:

```python
from portfolio_backtester import BacktestSpec, StrategySpec, run_backtest

spec = BacktestSpec(
    strategy=StrategySpec(
        name="topk-demo",
        type="topk_buffered_long_only",
        score_col="signal",
        top_k=2,
        weighting="equal",
    ),
    execution=execution,
    rebalance_dates=tuple(pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03"])),
    shift_days=0,
    trading_days_per_year=252,
)

result = run_backtest(scores, spec)
if result is None:
    raise RuntimeError("No replayable positions were formed")
```

## 4. Read the results

The default return value contains five parts:

```python
stats, net_returns, gross_returns, turnover, periods = result

print(stats["total_return"])
print(net_returns)
print(periods[0]["entry_date"], periods[0]["exit_date"])
```

- `stats` is a summary-statistics dictionary.
- `net_returns` contains holding-period returns after modeled costs.
- `gross_returns` contains holding-period returns before modeled costs.
- `turnover` contains turnover for each holding period.
- `periods` stores dates, positions, and return details for each holding period.

See [understanding backtest results](understanding-results.md) for field details. For costs, slippage, or tradability constraints, continue to [costs and execution assumptions](../concepts/execution-costs.md).

## What this example leaves out

Real research also needs to:

- Use published data assets with version information.
- Make signal formation and availability times explicit.
- Check price, liquidity, and trading-status fields.
- Set costs, slippage, and market rules.
- Save configuration, positions, pricing data, and run artifacts.

This page explains the call flow only. Before formal research, read the [composable backtest specification](../concepts/backtest-spec.md) and [interpreting backtest results](../concepts/backtest-interpretation.md).

## From a score to a fill

At the January 2 close, AAA scores 2 and BBB scores 1. Platform selects AAA. The next morning a synthetic CNY 10,000 account tries to buy 200 shares at 10. The closing mark is 11. A fixed order size leaves cash in reserve and isolates the effect of available liquidity. All scores and prices are synthetic.

| One-way fee (bps) | Shares offered | Shares filled | Fee (CNY) | Cash (CNY) | Closing equity (CNY) |
| --- | --- | --- | --- | --- | --- |
| 10 | 200 | 200 | 2 | 7998 | 10198 |
| 0 | 200 | 200 | 0 | 8000 | 10200 |
| 10 | 100 | 100 | 1 | 8999 | 10099 |

The last order ends with status `CANCELED`. Check `fills` to see the first 100 shares execute before the remaining 100 are canceled. The account still holds the shares at the close, so the table excludes exit fees. This one-session example checks execution and accounting only.

Run from the Platform root on Linux with uv, Rust and Go 1.27.5. Set `ENGINE_SRC` and `RUNTIME_SRC` to absolute paths to clean checkouts of [Engine](https://github.com/runchengxie/quant-backtest-engine/tree/dd31108181ba9f3f6973321fc2ae3db4bd1700bb) and [Runtime](https://github.com/runchengxie/quant-backtest-runtime/tree/44cd32ebc2643ba36e0b7769765949b8e207a42b). Set `DATA_ROOT` outside the repositories. Each case sends the same `engine_request.v2` directly to Engine and through the queue, then compares the complete JSON results.

```bash
set -eu
: "${ENGINE_SRC:?}" "${RUNTIME_SRC:?}" "${DATA_ROOT:?}"
mkdir -p "$DATA_ROOT/quant/quant-platform/tasks"
out=$(mktemp -d "$DATA_ROOT/quant/quant-platform/tasks/replay.XXXXXXXX")
uv sync --locked --all-groups --python 3.13
cargo build --locked --manifest-path "$ENGINE_SRC/Cargo.toml" --target-dir "$out/build"
engine="$out/build/debug/quant-backtest-engine"
digest=$(sha256sum "$engine" | cut -d' ' -f1)
revision=$(git -C "$RUNTIME_SRC" rev-parse HEAD)
(cd "$RUNTIME_SRC" && go build -trimpath \
  -ldflags "-X github.com/runchengxie/quant-backtest-runtime/internal/app.SourceRevision=$revision" \
  -o "$out/backtest-job" ./cmd/backtest-job)
for pair in 10-200 0-200 10-100; do
  run="$out/$pair"
  uv run --no-sync python scripts/examples/score_to_fill.py \
    --engine "$engine" --sha256 "$digest" --output "$run" \
    --fee-bps "${pair%-*}" --available "${pair#*-}"
  uv run --no-sync python "$RUNTIME_SRC/scripts/smoke_native.py" \
    --executable "$out/backtest-job" --engine-executable "$engine" \
    --expected-runtime-revision "$revision" --engine-request "$run/request.json" \
    --root "$run/queue"
  uv run --no-sync python - "$run" <<'PY'
import json
import sys
from pathlib import Path
root = Path(sys.argv[1])
job = json.loads((root / "queue/receipt.json").read_text())["job_id"]
queued = root / "queue/results" / job / "engine_result.json"
if json.loads(queued.read_text()) != json.loads((root / "direct.json").read_text()):
    raise SystemExit("Engine and queue results differ")
print("Matched", root)
PY
done
```
