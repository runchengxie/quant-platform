# Daily execution consumers

[简体中文](engine-daily.zh-CN.md)

Platform 0.3.0 consumes Core 0.3.0 and SDK 0.3.0 from the same merged Engine revision `63923d940622c2a6f4536050e2f8af892570f129`. The daily financial owner, diagnostic leg/period accounting, legacy trade accounting, fee models and result classes live in Engine. Platform selects targets, resolves provider calendars at its existing consumer boundary, calculates research statistics and publishes bundles.

## Legacy research workflows

Existing native, sequenced, position and top-k arguments remain available. The direct daily and position wrappers return the original Engine-owned result classes. All raw financial tables and the eight `UnifiedLedger` fields come from that owner. Platform restores the original period-return research formulas, including distribution, drawdown timing, exit lag, yearly and H1/H2 statistics. It preserves the eight financial period aggregates and schema/config/period/skipped metadata.

These historical statistics describe historical owner returns. A carried mark may make those raw returns unsuitable as supported valuation evidence. They are not a substitute for the neutral product's conservative summary. Legacy APIs also retain their original partial enforcement of listing/capacity options; the strict neutral profile rejects unsupported combinations. Eligibility-window end is not an observed delayed-fill deadline.

## Explicit neutral requests

`quant_platform.backtest.engine_daily.build_daily_request` accepts already selected positions, pricing, an explicit `ExecutionCalendar`, research clocks and an owned `ExecutionSimConfig`. It translates dates and exact selectors without fetching calendars, generating targets or adding a default liquidity column. `run_daily` dispatches Engine and adds the separately scoped research statistics.

`quant_platform.backtest.engine_clocks.to_execution_clocks(value: ResearchClock | Mapping[str, Any]) -> ClockSet` uses exact string UTC nanoseconds. Entry is the later supplied eligibility bound. Available/effective/report times remain unknown when the research contract supplies no observation. Original native v1/v2 integer-clock contracts are unchanged.

## Optional sourced integer stock awards

`build_daily_request` accepts keyword-only `account_ref: str | None = None`
and `stock_allocations: Sequence[StockAllocation] = ()`, using the exact
`quant_backtest_core.daily.stock_allocations.StockAllocation` type. The adapter
passes the reference and a tuple of records to Engine's `DailyReplayRequest`;
it neither rounds entitlements nor implements another ledger or source validator.

Supply a nonsecret account reference matching every award. Engine checks the
synthetic/replayed record-date holdings, action/event identity, integer quantity
bounds and the caller-declared source reference/SHA256. Availability must be
before the ex-date session opens, with
`record_date < available_date <= effective_date == ex_date`. Only raw-price
`adjusted`/`sequenced` daily replay supports this profile. The caller supplies
the actual admissible award; Engine does not select floor versus ceiling or
infer cash in lieu. A reference/hash is a caller assertion, not authenticated
broker evidence. See the [merged provider contract](https://github.com/runchengxie/quant-backtest-engine/blob/0a14b4116aceae601e417aaa83ad3cb6a3177ac1/docs/product/daily-inputs.md#sourced-integer-stock-awards)
for exact timing, quantity and release rules.

The same pinned SDK accepts optional `settings.account_ref` and
`tapes.stock_allocations` in `daily-input.v1`; wire quantities are canonical
nonnegative integer decimal strings. Platform adds no serializer or alternate
validation. Calls without awards retain ratio-based accounting and the original
action columns; old wire manifests omit both optional keys. CorporateAction and
minute contracts remain unchanged. The existing receivable, valuation and
publication limits below still apply. No historical account, settlement rule or
strategy migration is certified by these synthetic adapter checks.

The [consumer receipt](https://github.com/runchengxie/quant-platform/blob/main/docs/migration/engine-stock-allocation.json) pins the provider
and records the synthetic scope. Historical pinned environments are untouched.

## Held-position mark evidence

The current Core result adds optional `valuation_marks` endpoint evidence without
changing the daily/orders/fills financial tables or the eight-field unified
ledger. The Platform adapter preserves that exact owner field. Engine records
actual held shares and outstanding stock rights at valuation, current versus
required marks, missing symbols, cash/receivable completeness and
`endpoint_complete`. A future target or fully exited symbol does not require a
quote merely because it appears elsewhere in the target history.

Missing current marks on actual holdings or stock rights remain incomplete even
when legacy NAV carries a prior price. Both interval endpoints must be complete;
the first recovery interval stays unknown. Cash receivables require finite owner
values but do not require an unrelated unheld share price. Missing owner endpoint
evidence fails closed. No target-derived reconstruction or alternative NAV is
computed by Platform.

The additive table survives raw product transport and verified artifact decoding.
It is not a normalized valuation-event ledger, full market-admission certificate
or proof of historical data availability. Existing receivable representation and
bundle-publication restrictions below continue to apply. Historical result
objects lacking the new field retain their original evidence scope.

## Canonical product results

```python
from quant_platform.backtest.engine_results import to_canonical_result

partial_view = to_canonical_result(product_result)
full_view = to_canonical_result(product_result, artifact_root=owned_output_directory)
```

The compatible signature is `to_canonical_result(result: ProductResult, *, artifact_root: Path | None = None) -> CanonicalBacktestResult`. The one-argument call consumes normalized evidence and does not invent a full ledger. An explicit trusted root allows relative raw-artifact URI, media type, SHA256 and schema validation before decoding the original eight owner tables. There is no current-directory lookup, network fetch, arbitrary import or evaluation of dtype text. Unknown schemas/dtypes and paths escaping the root fail closed.

A verified complete raw table set and complete valuation evidence are separate facts. `performance.net_return` comes from the conservative `daily_return`; incomplete opening or closing endpoints stay unknown. Original returns remain `raw_executed_return`, with explicit scope metadata. After a missing mark, the recovery interval remains unknown; the following fully observed interval can be supported again. The product summary is preserved, so unknown cumulative return never becomes zero or an old drop-na research statistic.

`metadata.product_result` preserves each available/unavailable table declaration and reason. An available empty table remains distinct from unavailable evidence. `metadata.full_owner_artifact_verified` records raw verification; `metadata.execution_aware` additionally requires supported complete valuation. Bundle publication rejects `execution_aware=False`. Multi-decision results still require a future per-decision clock bundle schema; the existing single-clock writer rejects them.

## Capabilities and compatibility

The raw Rust session adapter remains limited and is never given a fabricated unified ledger or a Python fallback. Explicit verified Rust conversion retains its original tables and `execution_aware=False`. Diagnostic period returns do not imply daily cash/fills or borrow/margin support. Corporate-action receivables remain available in raw owner tables; the historical cash-plus-position ledger representation does not establish full receivable reconciliation.

Aliases remain for at least two minor releases and until every recorded supported consumer migrates. Passing Platform and synthetic cohorts does not migrate pinned Runtime/Go/Python environments or old checkpoints. Those retain their entire original release closure. See the [C ownership map](https://github.com/runchengxie/quant-platform/blob/main/docs/migration/engine-provider-c.json), retained [A](https://github.com/runchengxie/quant-platform/blob/main/docs/migration/engine-provider-a.json) and [B](https://github.com/runchengxie/quant-platform/blob/main/docs/migration/engine-provider-b.json) receipts, and [Engine daily contract](https://runchengxie.github.io/quant-backtest-engine/product/daily-inputs/).

## Receivable representation limit

When owner daily rows contain unpaid cash or stock receivables, the historical eight-table representation cannot express their complete wealth. The converter retains the verified raw daily/actions/holdings and all eight tables in `metadata.owner_result`, but leaves canonical daily/unified ledgers unavailable and sets `execution_aware=False`. `canonical_ledger_limitation` distinguishes unpaid from unknown receivables. Unknown or nonfinite receivables never become zero. Payment transfers remain exactly as reported by the owner; conversion adds no balancing cash and changes no performance or summary. This is a representation limit, not a newly inferred loss or financial failure.

The [consumer migration contract](../migration/provider-c-consumer.md) records the implementation and acceptance scope.

See [explicit suspension valuation](suspension-valuation.md) for opt-in policy-valued endpoints.

## Local actual-holdings decision policies

`run_daily` forwards optional `decision_policy` and `decision_universe` unchanged
to the merged Core provider. Platform retains its research statistics and does
not copy holdings, order generation or accounting. Default static calls retain
the original path. Profile `local-asia-shanghai-regular-prior-close.v1` supports
only Asia/Shanghai regular-session previous-close decisions at 15:00 with next
session entry. Static rows declare the fixed schedule; the separate explicit
universe bounds returned symbols. All admission is delegated to Core.
The immutable observation supplies actual positive holdings, cash and pending
orders, without entry-day or future quotes. Sellable shares and receivables
remain unknown; the first observation represents cash-only initialization.

The policy returns complete target weights: omitted symbols target zero and an
empty mapping requests cash, rather than no action. Each rebalance retains the
owner's pending-order replacement policy. Per-symbol quantity preservation,
weight-deviation bands and no-op decisions are unsupported. Confirmed previous
completed-session marks and portfolio NAV would be necessary but insufficient
for those future semantics; entry quotes and target weights cannot substitute.
There is no restoration, external flow, JSON/CLI policy transport or original
strategy equivalence claim.

### Explicit v2 intents and owner valuation

Opt in with `decision_profile=DAILY_DECISION_INTENTS_PROFILE`, imported from
`quant_backtest_core.daily.decision_policy`. Platform forwards this profile and
`require_completed_valuation` / `allow_initial_cash_bootstrap` directly to Core;
it adds no target rules or financial state. The v1 limitations above remain v1
compatibility semantics.

Core v2 callbacks return `NoRebalance(reason_code)` or
`Rebalance(weights, no_order_symbols=frozenset())`. The first leaves strategy
orders and target cash alone; the second retains named native pending orders
while applying full targets to other symbols. Empty rebalance weights liquidate
unprotected holdings. Native fills, expiry, fees and corporate actions continue.
Protection preserves order action, not fixed shares that can never change.

The callback's frozen `valuation` describes the previous completed owner's
session and actual mark basis; initial valuation is `None`. Incomplete confirmation
leaves NAV unavailable. Current, policy-valued and unknown marks stay distinct;
date-only execution marks do not become confirmed closes. Set
`require_completed_valuation=True` to require this evidence before the callback;
`allow_initial_cash_bootstrap=True` explicitly admits the fresh cash-only start
without inventing a completed session. Core validates these options and mixed
protected-exposure/buy-obligation budgets. By default, native planning errors, including their
immutable incomplete-action context, propagate unchanged through Platform.

See the [provider contract](https://github.com/runchengxie/quant-backtest-engine/blob/63923d940622c2a6f4536050e2f8af892570f129/docs/product/daily-inputs.md#explicit-local-daily-intents-v2)
and [adoption receipt](../migration/engine-daily-intents.json). Strategy selection,
valuation reconstruction and interpretation of private policies remain outside
this adapter. Historical v1/provider receipts retain their original versions.

### Opt-in entry-planning skips

For adjusted native v2 replay, `planning_failure_policy="skip_rebalance"` forwards
an explicit runtime choice to Core. The default is `"raise"`; default static calls
still pass no additional owner kwargs. Core rejects invalid values and incompatible
profiles before processing the account.

Only Core's three declared valuation/protected-budget planning guards can skip a
new rebalance. The same owner ledger continues natural pending orders, original
deadlines, fees, T+1 and corporate actions; native entry actions are not rolled back.
Platform preserves `summary["planning_failures"]` (actual outcome, reason, entry
date and continuation flags) separately from the proposed prior-session decision
journal. It neither catches arbitrary financial errors nor reconstructs an account.
Missing marks and unknown interval returns retain Core's strict coverage. Legacy
Platform research `stats` remain separately scoped and do not certify complete
economic returns. See the [planning-skip adoption](../migration/engine-daily-planning-skip.json).

### Optional daily position snapshots

`run_daily(request, retain_daily_positions=True)` asks Core to retain its adjusted-mode
`position_snapshots` table. The flag accepts only Python `bool`; `0` and `1` are rejected.
The default `False` omits the owner keyword and retains the original request-only static
call. Platform preserves the owner snapshot object while adding research statistics;
it does not reconstruct positions, change valuation coverage or fill missing prices.

The merged provider also supplies `PartialCapitalRebalance` and
`DAILY_PARTIAL_CAPITAL_PROFILE`. Import them directly from Core; Platform forwards
the callback/profile without reconstructing intents or financial state. See the
[partial-capital contract](https://github.com/runchengxie/quant-backtest-engine/blob/63923d940622c2a6f4536050e2f8af892570f129/docs/product/partial-capital.md)
for current-only capital, exclusions, pending-order rejection and strict unknown returns.
