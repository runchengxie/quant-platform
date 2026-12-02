# 日频执行消费接口

[English](engine-daily.md)

Platform 0.3.0 使用同一已合并 Engine 提交 `63923d940622c2a6f4536050e2f8af892570f129` 的 Core 0.3.0 和 SDK 0.3.0。日频金融计算、诊断腿与区间核算、旧交易核算、费用模型及结果类由 Engine 统一维护。Platform 负责目标选择、在原消费边界获取供应方日历、研究统计和结果包发布。

## 旧研究工作流

native、sequenced、position 和 top-k 的既有参数继续可用。日频和持仓包装函数返回原来的 Engine 结果类。原始金融表及 `UnifiedLedger` 的八张表均来自该计算所有者。Platform 按原公式恢复区间收益的分布、回撤时长、退出延迟、年度及上下半年统计，同时保留八个金融区间汇总字段和 schema/config/period/skipped 元数据。

这些历史统计描述旧计算路径的原始收益。沿用旧价格估值时，原始收益未必具有完整估值证据，不能代替中立产品的保守汇总。旧接口仍保留原有的上市状态和容量选项执行限制。新的严格配置会拒绝不支持的组合。执行资格窗口的结束时间并不代表延迟成交的实际截止时间。

## 显式中立请求

`quant_platform.backtest.engine_daily.build_daily_request` 接收已经选定的持仓、价格、显式 `ExecutionCalendar`、研究时钟和 Engine 的 `ExecutionSimConfig`。它转换日期并保留明确指定的列，不获取日历、不构造目标，也不额外加入默认流动性列。`run_daily` 调用 Engine，再添加作用范围明确的研究统计。

`quant_platform.backtest.engine_clocks.to_execution_clocks(value: ResearchClock | Mapping[str, Any]) -> ClockSet` 使用精确的 UTC 纳秒字符串。entry 取已提供资格边界中的较晚时间。研究契约没有提供观测证据时，available/effective/report 保持未知。原 native v1/v2 整数时钟契约不变。

## 可选的有来源整股分配

`build_daily_request` 增加仅限关键字参数 `account_ref: str | None = None`
和 `stock_allocations: Sequence[StockAllocation] = ()`，直接使用
`quant_backtest_core.daily.stock_allocations.StockAllocation` 类型。适配器只把
账户引用和记录元组传给 Engine 的 `DailyReplayRequest`，不舍入权益、不另建
账本，也不复制来源校验。

账户引用须为非秘密标识，并与每条分配记录一致。Engine 核对合成／回放中的
登记日实际持仓、公司行为及事件身份、整数数量界限和调用方声明的来源引用／
SHA256。分配证据须在除权日开盘前已知，日期满足
`record_date < available_date <= effective_date == ex_date`。该配置仅支持
原始价格的 `adjusted`／`sequenced` 日级回放。调用方提供实际且合规的分配量。
Engine 不替调用方选择向下或向上取整，也不推定零股折现。引用和哈希是调用方
声明，不能证明券商来源已经认证。精确时点、数量与释放规则见
[已合并提供方契约](https://github.com/runchengxie/quant-backtest-engine/blob/0a14b4116aceae601e417aaa83ad3cb6a3177ac1/docs/product/daily-inputs.zh-CN.md#有来源的整股分配)。

同一固定版本的 SDK 在 `daily-input.v1` 接受可选的 `settings.account_ref`
及 `tapes.stock_allocations`。线协议数量使用规范的非负十进制整数字符串。
Platform 不增加序列化器或替代校验。未提供分配记录时，继续使用原比例计算和
公司行为列，旧线协议不添加这两个可选键。`CorporateAction` 与分钟契约均不变。
下述应收权益、估值和发布限制仍然适用。合成适配测试不认证历史账户、结算规则
或策略迁移。

[消费层收据](https://github.com/runchengxie/quant-platform/blob/main/docs/migration/engine-stock-allocation.json) 固定提供方版本并记录合成
验收范围。历史固定版本环境保持不变。

## 实际持仓的报价证据

当前 Core 结果新增可选的 `valuation_marks` 期末证据表，不改变 daily/orders/fills
金融表或八字段统一账本。Platform 原样保留该字段。Engine 在实际估值时记录持仓
与股票应收权益、所需和已获得报价数、缺失股票、现金及应收项目完整性，以及
`endpoint_complete`。尚未持有的未来目标或已经退出的股票，不会仅因曾进入目标
列表就被要求每天都有报价。

实际持仓或股票应收权益缺少当前报价时，即使旧净值沿用前价，证据仍不完整。
收益区间的两个端点都必须完整，价格恢复后的第一个区间继续为未知。
现金应收项目必须有有限的所有者数值，但不要求无持仓股票的报价。
缺少所有者端点证据时不会推定完整。Platform 不从目标重建持仓，也不另算净值。

新增表可通过原始产品产物传输并在校验后解码。它不等于规范化估值事件账本、
完整市场交易准入证明或历史数据可得性证明。下述应收权益表示和发布限制仍然
适用。没有新字段的历史结果继续保留其原证据范围。

## 规范化产品结果

```python
from quant_platform.backtest.engine_results import to_canonical_result

partial_view = to_canonical_result(product_result)
full_view = to_canonical_result(product_result, artifact_root=owned_output_directory)
```

兼容签名为 `to_canonical_result(result: ProductResult, *, artifact_root: Path | None = None) -> CanonicalBacktestResult`。单参数调用只消费已提供的规范化证据，不补造完整账本。显式可信根目录允许校验原始产物的相对 URI、媒体类型、SHA256 和 schema，然后解码原有八张账本表。不会猜测当前目录、联网获取、任意导入模块或执行 dtype 文本。未知 schema/dtype 和越界路径均会失败。

原始表齐全与估值证据完整是两个独立事实。`performance.net_return` 来自保守的 `daily_return`，期初或期末缺少估值时仍为未知。原收益保留为 `raw_executed_return`，并附作用范围说明。缺失价格后的恢复区间仍是未知，下一完整观测区间才可重新得到支持。产品汇总原样保留，不会将未知累计收益替换成零或旧研究统计中丢弃缺失值后的结果。

`metadata.product_result` 保留每张表的 available/unavailable 声明和原因。可用的空表与不可用证据不同。`metadata.full_owner_artifact_verified` 表示原始产物已验证。`metadata.execution_aware` 还要求估值证据完整。结果包发布拒绝 `execution_aware=False`。多决策结果仍需要后续支持逐决策时钟的结果包 schema，现有单时钟发布接口会拒绝它。

## 能力和兼容边界

原始 Rust 会话适配器仍有既定限制，不会补造统一账本，也不会自动改走 Python。显式验证后的 Rust 转换保留原表及 `execution_aware=False`。区间诊断收益不代表具备日频现金、成交或借券保证金能力。公司行为应收项目仍可从原始表读取。旧现金加持仓账本的表示方式不证明完整应收项目勾稽。

别名至少保留两个次版本周期，并等待每个登记使用方完成迁移。Platform 和合成样例通过，不等于固定版本的 Runtime/Go/Python 环境或旧检查点已迁移。它们仍须保留完整原发布依赖闭包。参阅 [C 所有权映射](https://github.com/runchengxie/quant-platform/blob/main/docs/migration/engine-provider-c.json)、历史 [A](https://github.com/runchengxie/quant-platform/blob/main/docs/migration/engine-provider-a.json) 与 [B](https://github.com/runchengxie/quant-platform/blob/main/docs/migration/engine-provider-b.json) 记录，以及 [Engine 日频契约](https://runchengxie.github.io/quant-backtest-engine/product/daily-inputs.zh-CN/)。

## 应收权益的表示范围

当所有者日表含未支付现金或股票应收权益时，历史八表无法表示其完整财富。转换器在 `metadata.owner_result` 保留已验证的原始 daily/actions/holdings 和全部八表，但将 canonical 日账本及统一账本标为不可用，并设置 `execution_aware=False`。`canonical_ledger_limitation` 区分未支付与未知应收权益。未知或非有限数值绝不按零处理。实际支付转移完全保留所有者输出，不补造现金、不修改绩效或摘要。这是表示范围限制，不是新增的市场损失或金融失败。

[消费层迁移契约](../migration/provider-c-consumer.zh-CN.md) 记录实现与验收范围。

选择按声明政策认定估值端点时，参阅[显式停牌估值](suspension-valuation.zh-CN.md)。

## 本地实际持仓决策回调

`run_daily` 的可选 `decision_policy` 与 `decision_universe` 原样转发到已合并的
Core 提供方。Platform 只保留既有研究统计，不复制持仓、订单或账本实现。
默认静态调用保持原路径。配置档为 `local-asia-shanghai-regular-prior-close.v1`，
仅支持上海时区常规交易日的前一交易日 15:00 收盘决策与次交易日执行。
静态目标行声明固定日程，显式候选集合独立约束可返回的股票。提供方执行所有校验。
不可变 observation 提供真实正持股、现金与未完成订单，不提供当日或未来报价。
可卖数量与应收权益仍为未知，首次 observation 是全现金初始化。

回调返回完整目标权重，省略股票等于目标零权重，空映射表示现金目标，并非不下单。
每次调仓沿用提供方替换未完成订单的政策。逐票保留股数、权重偏差 band 和 no-op 语义
均不受支持。前一完成交易日的已确认估值与组合 NAV 也只是未来实现的必要条件。
不能用执行日报价或目标权重替代。此接口不提供状态恢复、外部现金流、JSON/CLI
策略传输或任何原策略等价复现承诺。

### 显式 v2 决策与所有者估值

设置 `decision_profile=DAILY_DECISION_INTENTS_PROFILE` 显式选择 v2。常量从
`quant_backtest_core.daily.decision_policy` 导入。Platform 将该配置档及
`require_completed_valuation`、`allow_initial_cash_bootstrap` 直接交给 Core，
不添加目标规则或财务状态。上节的 v1 限制仍属于原有兼容语义。

Core v2 回调返回 `NoRebalance(reason_code)` 或
`Rebalance(weights, no_order_symbols=frozenset())`。前者不改策略订单和目标现金。
后者保留指定证券的原生挂单，并对其他证券应用完整目标。空权重清理未保护持仓。
原生成交、到期、费用和公司行动继续执行。保护的是订单动作，不代表股数永远不变。

回调中不可变的 `valuation` 描述所有者上一完成交易日及实际估值口径。首次估值为
`None`，确认依据不足时 NAV 不可用。当前、策略估值及未知行情保持区分，只有日期的
执行价不会变成已确认收盘价。`require_completed_valuation=True` 要求在回调前具备
该证据。`allow_initial_cash_bootstrap=True` 显式放行全新现金账户，不虚构完成交易日。
Core 校验这些选项，以及保护敞口、剩余买单义务与主动目标的预算。默认情况下，原生计划错误及其
不可变、未完成账户的行动上下文经 Platform 原样抛出。

详见[提供方契约](https://github.com/runchengxie/quant-backtest-engine/blob/63923d940622c2a6f4536050e2f8af892570f129/docs/product/daily-inputs.zh-CN.md)
和[接入记录](../migration/engine-daily-intents.json)。选股、估值重建和私有策略解释仍不属于
此适配层。历史 v1 及提供方记录继续保留原版本。

### 显式跳过执行日计划

对于 adjusted 原生 v2 回放，`planning_failure_policy="skip_rebalance"` 将明确的运行时
选择交给 Core。默认值仍为 `"raise"`，默认静态调用不新增所有者关键字参数。非法值和
不兼容配置档由 Core 在账户处理前拒绝。

只有 Core 声明的三类估值或保护预算门禁可以跳过本次新调仓。同一所有者账本继续自然
挂单、原始期限、费用、T+1 和公司行动，原生执行日行动不回滚。Platform 保留
`summary["planning_failures"]` 中的实际结果、原因、执行日期及继续标志，与前一交易日
提出的决策日志分开。不捕获任意财务错误，也不重建账户。缺失行情和未知区间收益继续
遵循 Core 的严格覆盖规则。旧 Platform 研究 `stats` 仍有独立口径，不认证经济收益完整。
详见[计划跳过接入记录](../migration/engine-daily-planning-skip.json)。

### 可选每日持仓快照

`run_daily(request, retain_daily_positions=True)` 请求 Core 保留 adjusted 模式的
`position_snapshots` 表。参数只接受 Python `bool`，`0` 和 `1` 会被拒绝。
默认 `False` 不向 owner 传入该参数，静态调用仍仅传 request。Platform 添加研究
统计时保留 owner 的同一快照对象，不重建持仓、不改变估值覆盖状态，也不补齐缺价。

已合并 provider 同时提供 `PartialCapitalRebalance` 与 `DAILY_PARTIAL_CAPITAL_PROFILE`。
直接从 Core 导入。Platform 原样转发回调和 profile，不重建 intent 或金融状态。
当前价格资金分母、排除持仓、挂单拒绝和严格未知收益的边界见
[部分资金契约](https://github.com/runchengxie/quant-backtest-engine/blob/63923d940622c2a6f4536050e2f8af892570f129/docs/product/partial-capital.zh-CN.md)。
