# 组合优化后端边界

语言：简体中文 · [English](portfolio-optimization-backends.en.md)

`portfolio_backtester` 定义了与求解器框架无关的优化请求和结果。后端通过这套契约接入，不把第三方求解器对象暴露给调用方。

## 当前原生后端

- `native.equal_weight`：对请求中的资产等权分配。
- `native.hrp`：复用现有层次风险平价实现，并投影到请求的只做多权重边界内。
- `native.inverse_vol`：按近期波动率倒数生成偏好权重，再投影到请求边界。默认回看 252 个观察值，指数为 `0.5`。
- `native.qp_min_variance`：使用 SciPy SLSQP 求解最小方差 QP，支持线性暴露边界，以及向锚定权重或前期权重靠拢的惩罚项。

这些后端只提供通用组合机制，不解释分数、行业、风格或其他暴露向量的策略含义。

## 请求契约

`PortfolioOptimizationRequest` 接收收益矩阵，以及可选的预期收益、前期权重、基准权重、锚定权重、协方差矩阵和 `LinearExposureConstraint`。同时接收只做多权重边界和协方差收缩参数。

请求中的资产标识必须一致，转换为字符串后仍须唯一。协方差矩阵必须有限、对称，并按收益矩阵的列顺序排列。线性约束由名称和暴露向量组成，可设置下界、上界或两者。当前原生请求要求 `long_only=True`。

请求会保留常见的调用方输入，即使某个基线不需要其中部分字段。后端结果仍须符合请求中的资产集合和权重规则。等权、HRP 和波动率倒数后端会在计算前拒绝任何非空的 `linear_constraints`，即使计算结果恰好满足约束也不例外。需要线性约束时，应选择支持它们的后端，例如 `native.qp_min_variance`。

## 结果与校验

`PortfolioOptimizationResult` 包含后端名称、归一化权重、可 JSON 序列化的诊断信息，以及模式版本 `portfolio_optimization_result.v1`。校验会检查资产身份、权重有限性、权重和是否为 1、只做多语义、单资产上下界、每一项线性暴露边界和诊断信息格式。暴露向量与权重按资产标识对齐，暴露值和计算出的组合暴露都必须有限。线性上下界采用 `1e-7` 的绝对容差，与 QP 可行性检查一致。上下界相等时，组合暴露须在该容差内满足等式。这些检查也适用于通过 `OptimizerRegistry` 返回的外部后端结果。校验过程不会调整权重来满足约束。

`native.qp_min_variance` 的 `diagnostics.constraint_residuals` 按约束名记录有符号余量。下界使用约束名，上界使用 `<name>.upper`。负值表示违反约束。求解失败时，只有等权组合也满足权重和暴露边界，才会回退到等权，否则会抛出错误并列出违反的边界。结果模式保持不变。

契约不报告等式约束的秩或解的唯一性。目标函数、盒约束和暴露约束共同作用时，单独做秩分析无法判断解是否唯一。

## 新增后端

新增适配器应遵守统一请求与结果契约，记录求解器及版本，通过固定场景测试，返回经过校验的权重和诊断信息。可选依赖缺失时，原生后端仍须可用。目前本模块没有注册第三方组合优化适配器。

## 受约束调仓

小规模、单期、只做多研究可以使用 `quant_platform.portfolio.constrained_rebalance`。
调用 `RebalanceRequest(assets, covariance, risk_aversion)` 时，资产表取实际持仓、候选资产和基准成分的并集。
协方差矩阵的两个轴和所有输入均按相同资产顺序排列。以下各列都用小数表示。

- `current` 包含未卖出的旧持仓，合计可以小于 1。`benchmark` 合计为 1。
- `alpha` 是与协方差同期的预期收益。纯风险研究可设为零。
- `lower`、`upper` 限定最终权重。可将基准权重加允许偏离后的区间与原区间取交集。
- `buy_limit`、`sell_limit` 以期初净资产比例限制买卖量。停牌时两者设为零。调出资产禁止买入，卖出量受可卖库存限制。
- `buy_cost`、`sell_cost` 是每单位成交金额对应的非负费率。

`optimize_rebalance(request)` 最大化预期收益扣除线性交易成本、单位交易惩罚 `turnover_penalty`
和风险惩罚后的值。风险惩罚为风险厌恶系数乘以方差的一半，`active_risk=True` 时使用相对基准的方差。
`gross_trade_limit` 限制买卖合计，不除以二。`tracking_error_limit` 与协方差使用相同期限。
行业和风格相对偏离限制通过资产×因子的 `exposures` 和以因子为索引、含 lower 和 upper 列的 `active_bounds` 设置。

先用线性规划检查可行性，再用 SLSQP 优化。输入无效或线性约束已证实不可行时抛出 ValueError。
求解或复核失败时抛出 RuntimeError，此时不能断言约束无解。目标权重在扣费前合计为 1，未模拟整手、现金预留或实际成交。
按相同价格估值后，用 `rebalance_report(request, target, observed, realized_cost=fees_over_nav)`
比较暴露、成本估计和约束违反量（绝对容差 1e-7）。未提供实际费用时保留未知。持仓净变化无法反映日内往返交易。
