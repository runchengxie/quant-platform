# quant-platform 工作规则

## PR review 豁免

由用户本人提交，或由用户明确委托 agent 完成的 PR，无需单独的人工 review。这是持续有效的授权，不需要逐个 PR 确认，并覆盖本文件中的一般 PR review 要求。必需检查仍须通过，合并冲突必须解决。不得绕过 GitHub 分支保护或 ruleset 强制要求的审批。

这是公开的可复用量化研究平台仓库。保留 `portfolio_backtester` Python 命名空间，直到完成兼容迁移。

Platform 0.3.0 消费已合并的 Engine core 0.3.0：分钟执行、会话、账户、预留、规划、确定性撮合、事件、冲击及基础成本证据仅保留同对象薄别名。Python 3.12/3.13 与提供方支持范围一致。统计风险、通用组合优化、因子分析和目标构建、研究统计与发布包装继续维护在本仓库。独立 Rust 引擎入口、版本化订单意图契约和 NautilusTrader 薄适配维护在 `quant-backtest-engine`。移除旧回测接口前必须完成调用方迁移和语义对照。`quant-market-data-platform` 独立负责数据接入、标准化、质量治理、版本和已发布数据资产，本仓库只消费其发布资产。`research-workspace`、旧 `portfolio-backtester` 和旧 `quant-execution-engine` 仅用于历史复现和兼容核对。

独立引擎的显式客户端位于 `quant_platform.backtest.engine_sessions`，只负责内容摘要固定的子进程调用、结果勾稽与规范化，不复制数量规划或撮合，不自动注册，也不代表完整统一执行结果包。

`portfolio_backtester` Python 命名空间暂时保持不变。本仓库只接收公开机制、合成数据、测试、契约和迁移证据，不接收数据供应商、凭证、真实数据、策略参数、任务编排、执行运行时或研究产物。

策略研究假设、专有特征和晋升规则属于私有研究层。本仓库只保留可复用的公开机制。

- 策略假设、现金流 ML、专有特征和模型选择留在 `quant-research`。
- 平台代码必须保持策略无关，不依赖私有策略模块、真实策略数据或凭证。
- 不要为了迁移方便复制策略实现。需要兼容时保留薄 adapter，并记录删除条件。
- 历史边界见 `docs/migration/research-workspace-sunset.md`。

可选原生源码与构建由 Engine 的 packages/microstructure-native/ 唯一维护。packages/microstructure/rust/ 只保留固定版本构建指引。显式选择 Rust 后端，并运行 TICKNET_REQUIRE_RUST=1 的旧接口集成测试。模型训练、generator 与 sqrt_law 仍属于 Platform。

## 并行开发流程

每个独立任务必须使用独立 worktree 和功能分支，以任务而非 agent 数量作为隔离单位。同一任务的多个 agent 可以共用任务 worktree，但必须先约定文件所有权并协调 Git 操作。先从工作区明确指定的机器配置或环境变量解析 `CODE_ROOT`。以下 Bash 示例假定已导出该变量，任务目录使用仓库名前缀以避免跨仓重名。推荐流程如下：

```bash
git fetch origin
git worktree add "${CODE_ROOT}/.worktrees/quant-platform-<任务名>" -b feat/<任务名> origin/main
cd "${CODE_ROOT}/.worktrees/quant-platform-<任务名>"
uv run pytest
git push -u origin feat/<任务名>
gh pr create --base main --head feat/<任务名>
```

PR 合并到 `main` 后，删除远端和本地旧分支以及对应 worktree：

```bash
git worktree remove "${CODE_ROOT}/.worktrees/quant-platform-<任务名>"
git branch -d feat/<任务名>
git push origin --delete feat/<任务名>
```

清理前确认 PR 已合并到 `main`，且任务 worktree 没有唯一未保存内容。只清理本任务资源。发现未提交或未合并改动时保留 worktree 和分支并报告。

不同任务不得共用工作树。同一任务协作时避免同时编辑同一文件，Git 写操作须串行执行。不要在 `main` 上直接提交。

Run `uv sync --locked --all-groups`, `uv run ruff check .`, and `uv run pytest` from this directory.

平台通用入口使用 `quant_platform.portfolio`、`quant_platform.analytics`、`quant_platform.backtest`。源码位于 `packages/platform/src`。`portfolio_backtester` 仅作兼容别名，生产代码不得新增直接导入。`quant_platform._portfolio` 是暂存的内部实现，不是公开 API。中立契约不得依赖执行模拟器。独立引擎原始字典 SDK 由 engine 仓库维护，平台仅保留标准分析结果转换。

The active consumer pins both core [minute,cost,scenario,planning,daily] and SDK to merged Engine revision `63923d940622c2a6f4536050e2f8af892570f129`. Snapshot/partial-capital adoption is recorded in `docs/migration/engine-daily-partial-capital.json`; planning-skip adoption is recorded in `docs/migration/engine-daily-planning-skip.json`; historical daily-intent v2 adoption is recorded in `docs/migration/engine-daily-intents.json`; historical v1 daily-policy adoption is recorded in `docs/migration/engine-daily-policy.json`; stock-allocation adoption is recorded in `docs/migration/engine-stock-allocation.json`; suspension-policy adoption remains recorded in `docs/migration/engine-suspension-policy.json`; the original provider C receipts remain historical. Never recreate migrated financial implementations here. Retain aliases for at least two minor-release cycles AND until all recorded supported consumers migrate. Historical v2 checkpoints stay with their original full Runtime/Go/Python release closure; never rebind them to a new source. Kernel test provenance and exact locale routes are in `docs/migration/engine-provider-c*.json`; A/B receipts remain historical.

Active C ownership is recorded in docs/migration/engine-provider-c.json. Preserve the A/B historical receipts. Preserve immutable provider A historical receipts. Pending standalone and solve entry points retain full sparse validation; daily/research tests remain required for future gates.

Daily/period financial loops, leg/state accounting, execution models, turnover and result classes belong to Core. Platform owns target selection, research statistics, provider calendar lookup and bundle publication. New product evidence must preserve unknown interval returns; raw historical marks do not establish complete valuation. Never publish a product with execution_aware=False as a full bundle.
