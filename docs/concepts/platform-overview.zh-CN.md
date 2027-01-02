# 平台概览

语言：简体中文 · [English](platform-overview.md)

`quant-platform` 提供可复用的量化研究和组合基础能力。它连接研究信号与组合结果，主要负责组合构造、回测、风险、成本、执行模拟和公开产物契约。

## 一次回测经过什么流程

```mermaid
flowchart LR
    Data[已发布数据资产] --> Signal[信号与分数]
    Signal --> Portfolio[组合构造]
    Portfolio --> Backtest[回测与账本]
    Backtest --> Results[持仓、收益与研究产物]
    Results --> Review[结果检查与交接]
```

最小调用路径如下。

```text
DataFrame
  → StrategySpec
  → ExecutionModel
  → BacktestSpec
  → run_backtest
  → stats / returns / periods
```

## 各项目负责什么

| 项目 | 主要职责 |
| --- | --- |
| `quant-market-data-platform` | 数据采集、清洗、质量检查、版本和发布 |
| `quant-research` | 策略、特征、模型、实验和研究结论 |
| `quant-platform` | 回测、组合构造、风险、成本、执行模拟和公开契约 |
| `quant-intel-platform` | 报告、看板和研究结果交付 |
| `quant-intel-deploy` | 研究结果发布和部署 |

研究项目通过已发布的数据资产和版本化产物与本仓库协作。平台代码保持策略无关，不保存真实策略输入、凭证或专有选股逻辑。

## 从组合回测到队列订单

```mermaid
flowchart TD
    D[quant-market-data-platform] -->|版本化数据| R[研究代码]
    R -->|评分和约束| P[quant-platform]
    P -->|Python Core 和 SDK| E[quant-backtest-engine]
    R -->|显式提交任务| Q[quant-backtest-runtime]
    Q -->|工作进程调用 Rust CLI| E
    O[quant-task-orchestrator] -. 协调任务 .-> R
```

[首次回测](../getting-started/first-backtest.zh-CN.md)使用合成评分。Platform 选出两只股票，等权分配资金。这个 Python 示例在 Platform 环境里运行，不会自动提交队列任务。研究代码决定何时提交。编排器跟踪任务依赖和审批进度，研究负责人决定是否采纳结果。

要单独核对成交，可以使用 [Runtime 的 v2 请求](https://github.com/runchengxie/quant-backtest-runtime/blob/main/examples/engine-request-v2.json)。将 Rust CLI 加入搜索路径，在 Runtime 仓库根目录运行以下命令。

```bash
quant-backtest-engine run examples/engine-request-v2.json
```

账户起初有 10,000 元。按每股 10 元买入 AAA 100 股，成交额为 1,000 元。手续费率为万分之十，扣除 1 元后剩余现金 8,999 元。按每股 11 元估值，持仓市值为 1,100 元，账户权益为 10,099 元，收益率为 0.99%。

再用同一份请求和同一个引擎程序，在新目录里执行 [Runtime 原生检查](https://github.com/runchengxie/quant-backtest-runtime/blob/main/scripts/smoke_native.py)。Go 工作进程把结果写入 `results/<job_id>/engine_result.json`。解析 JSON 后与直接运行的输出比较，再用 `receipt.json` 核对账户汇总。SQLite 记录任务状态。Platform 锁定的 Python 包对应 `63923d9`，Runtime CI 使用的 Rust 程序对应 `c65548a`。这次比较只覆盖同一个程序和这一份输入。

## 三个核心对象

### `StrategySpec`

描述如何从分数中选择证券和分配目标权重，例如 `top_k`、权重方式、持仓缓冲和分组上限。

### `ExecutionModel`

描述开仓、退出、成本、滑点、交易日历和可交易性约束。

### `BacktestSpec`

把策略、执行模型、调仓日期、持有期和年化口径组合成一个可序列化配置。

## 当前平台不覆盖的内容

- 数据供应商接入和凭证管理
- 私有策略和专有特征
- 模型训练和实验结论
- 券商下单和生产交易运行时

这些职责由调用方或其他项目承担。平台只提供可复用的机制和公开接口。
