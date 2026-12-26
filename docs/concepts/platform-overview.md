# Platform overview

Language: English · [简体中文](platform-overview.zh-CN.md)

`quant-platform` provides reusable quantitative research and portfolio capabilities. It connects research signals to portfolio results through portfolio construction, backtesting, risk analysis, costs, execution simulation, and public artifact contracts.

## What happens in a backtest

```mermaid
flowchart LR
    Data[Published data assets] --> Signal[Signals and scores]
    Signal --> Portfolio[Portfolio construction]
    Portfolio --> Backtest[Backtest and ledger]
    Backtest --> Results[Positions, returns, and research artifacts]
    Results --> Review[Review and handoff]
```

The minimal call path is:

```text
DataFrame
  → StrategySpec
  → ExecutionModel
  → BacktestSpec
  → run_backtest
  → stats / returns / periods
```

## Project responsibilities

| Project | Responsibility |
| --- | --- |
| `quant-market-data-platform` | Data ingestion, normalization, quality checks, versioning, and publication |
| `quant-research` | Strategies, features, models, experiments, and research conclusions |
| `quant-platform` | Backtesting, portfolio construction, risk, costs, execution simulation, and public contracts |
| `quant-intel-platform` | Reports, dashboards, and research-result delivery |
| `quant-intel-deploy` | Research-result publication and deployment |

Research projects collaborate with this repository through published, versioned data assets and artifacts. The platform remains strategy-agnostic and does not store real strategy inputs, credentials, or proprietary selection logic.

## From a portfolio to a queued order

```mermaid
flowchart TD
    D[quant-market-data-platform] -->|versioned data| R[Research code]
    R -->|scores and constraints| P[quant-platform]
    P -->|Python Core and SDK| E[quant-backtest-engine]
    R -->|explicit job submission| Q[quant-backtest-runtime]
    Q -->|worker runs Rust CLI| E
    O[quant-task-orchestrator] -. coordinates tasks .-> R
```

The [first backtest](../getting-started/first-backtest.md) uses synthetic scores. Platform selects two stocks and weights them equally. That Python call uses the Platform environment. It does not enqueue a job. Research code chooses when to submit work. The orchestrator tracks dependencies and approvals. Research owners decide whether to adopt a result.

To check execution separately, use the [Runtime v2 request](https://github.com/runchengxie/quant-backtest-runtime/blob/main/examples/engine-request-v2.json). Run this from the Runtime checkout with the Rust CLI on your path.

```bash
quant-backtest-engine run examples/engine-request-v2.json
```

The account starts with CNY 10,000. Buying 100 AAA at 10 costs 1,000 plus a 10 bp fee of 1. Cash falls to 8,999. At a mark of 11 the position is worth 1,100, so NAV reaches 10,099 and the return is 0.99%.

For the queued path, use [Runtime’s native smoke check](https://github.com/runchengxie/quant-backtest-runtime/blob/main/scripts/smoke_native.py) with the same request and binary in a fresh directory. The Go worker saves the result under `results/<job_id>/engine_result.json`. Compare the decoded JSON with the direct output and the account totals with `receipt.json`. SQLite tracks job state. Platform pins Python packages at `63923d9`. Runtime CI tests the Rust binary at `c65548a`. This comparison covers one binary and one input.

## Three core objects

### `StrategySpec`

Describes how securities are selected from scores and how target weights are assigned. Examples include `top_k`, weighting, holding buffers, and group limits.

### `ExecutionModel`

Describes entry and exit, costs, slippage, trading calendars, and tradability constraints.

### `BacktestSpec`

Combines the strategy, execution model, rebalance dates, holding period, and annualization convention into a serializable configuration.

## Out of scope

- Data-provider integration and credential management
- Private strategies and proprietary features
- Model training and research conclusions
- Broker order placement and production trading runtime

Callers or other projects own these responsibilities. The platform provides reusable mechanisms and public interfaces.
