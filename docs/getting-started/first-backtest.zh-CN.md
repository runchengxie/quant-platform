# 运行第一个回测

语言：简体中文 · [English](first-backtest.md)

本页使用一份很小的合成数据，演示从分数、执行模型到回测结果的完整流程。示例中的价格和信号仅供学习 API，投资观点不在示例范围内。

## 1. 准备数据

回测输入是一张 `pandas.DataFrame`。最小示例需要以下列。

| 列 | 含义 |
| --- | --- |
| `trade_date` | 交易日期 |
| `symbol` | 证券标识 |
| `signal` | 用于排序和选股的分数 |
| `close` | 执行模型使用的价格 |

下面的示例包含四只证券和三个交易日，每天重新排名。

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

## 2. 配置执行模型

执行模型负责开仓价格、退出价格、成本和滑点。这个示例先关闭显式交易成本，便于检查结果。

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

## 3. 配置策略和回测

`StrategySpec` 描述如何选股和分配权重。`BacktestSpec` 把策略、执行模型和回测区间组合在一起。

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
    raise RuntimeError("没有形成可回放的持仓")
```

## 4. 读取结果

默认返回值包含以下五部分。

```python
stats, net_returns, gross_returns, turnover, periods = result

print(stats["total_return"])
print(net_returns)
print(periods[0]["entry_date"], periods[0]["exit_date"])
```

这些结果分别用于以下检查。

- `stats` 是汇总统计字典
- `net_returns` 是扣除模型成本后的持有期收益
- `gross_returns` 是未扣成本的持有期收益
- `turnover` 是各持有期的换手率
- `periods` 保存每个持有期的日期、持仓和收益明细

完整字段说明见[读取回测结果](understanding-results.zh-CN.md)。需要成本、滑点或可交易性约束时，再阅读[成本与执行假设](../concepts/execution-costs.md)。

## 这个示例省略了什么

真实研究还需补充以下检查。

- 使用已发布、带版本信息的数据资产
- 明确信号的形成时间和可用时间
- 检查价格、流动性和交易状态字段
- 设置成本、滑点和市场规则
- 保存配置、持仓、定价数据和运行产物

这个页面只负责帮助你理解调用关系。正式研究前，请阅读[组合式回测规范](../concepts/backtest-spec.md)和[回测结果解读](../concepts/backtest-interpretation.md)。

## 从选股到成交

1 月 2 日收盘后，AAA 得 2 分，BBB 得 1 分。平台选出 AAA。次日开盘，用 1 万元模拟账户按每股 10 元买入 200 股，收盘按 11 元估值。为了单独观察成交限制，订单固定为 200 股，账户保留余款。价格和评分都是合成数据。

| 单边费率（基点） | 卖一可买股数 | 成交股数 | 手续费（元） | 现金（元） | 期末权益（元） |
| --- | --- | --- | --- | --- | --- |
| 10 | 200 | 200 | 2 | 7998 | 10198 |
| 0 | 200 | 200 | 0 | 8000 | 10200 |
| 10 | 100 | 100 | 1 | 8999 | 10099 |

最后一笔订单显示 `CANCELED`。查 `fills` 可以看到先成交了 100 股，撤掉的是剩下的 100 股。收盘时还持有股票，表中没有扣卖出费用。这一个交易日只用来核对成交和账户记录。

在 Linux 上从平台仓库根目录运行。把 `ENGINE_SRC` 和 `RUNTIME_SRC` 设为两个干净源码仓库的绝对路径，`DATA_ROOT` 指向仓库外。使用 uv、Rust 和 Go 1.27.5。核对版本为 [Engine](https://github.com/runchengxie/quant-backtest-engine/tree/dd31108181ba9f3f6973321fc2ae3db4bd1700bb) 和 [Runtime](https://github.com/runchengxie/quant-backtest-runtime/tree/44cd32ebc2643ba36e0b7769765949b8e207a42b)。每组都把同一份 `engine_request.v2` 交给引擎和队列，逐字段比较两份结果。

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
