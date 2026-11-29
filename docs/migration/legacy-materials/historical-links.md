# Historical link resolution

The November 2026 structural audit reported 67 missing local link occurrences in this repository, resolving to 43 distinct repository-relative targets. Repeated references are counted separately. This guide supplies source-aware navigation while retaining the legacy snapshot bytes.

Use the immutable source links below when reading an old snapshot. Access to private source repositories requires permission. A source path verified in a Git tree establishes file identity and availability at that revision. It does not establish that a current API or data contract has the same behavior.

## Evidence classes

- `exact-source` links to the original target at the recorded migration source commit.
- `exact-gitlink-source` follows a historical workspace gitlink at its recorded commit, without initializing submodules.
- `historical-root-document` corrects a document-relative reference that was already broken in the archived execution tree. The destination is the matching root document at the same source commit.
- `related-archive-only` offers the same path in a different retained historical snapshot. The original local-only commit is unavailable, so byte or semantic identity is unknown.
- `verified-local-relocation` repairs an editable HK note to its preserved configuration or historical documentation.
- `unresolved` retains an original reference because an exact destination has not been established.

## Target inventory

Paths in the first column are relative to the listed legacy family root. For HK reading copies, they retain the original link spelling. Counts cover the audit baseline, including links repaired since then.

| Family | Original target | Occurrences | Historical destination | Evidence |
| --- | --- | ---: | --- | --- |
| `alpha-research` | `docs/concepts/style-factor-cross-sections.md` | 2 | [source](https://github.com/runchengxie/alpha-research/blob/e9241fbabbdab41fbfa3b6647421dfc19827fd89/docs/concepts/style-factor-cross-sections.md) | `exact-source` |
| `alpha-research` | `docs/concepts/framework-backends.md` | 3 | [source](https://github.com/runchengxie/alpha-research/blob/e9241fbabbdab41fbfa3b6647421dfc19827fd89/docs/concepts/framework-backends.md) | `exact-source` |
| `alpha-research` | `docs/reference/signal-artifacts.md` | 2 | [source](https://github.com/runchengxie/alpha-research/blob/e9241fbabbdab41fbfa3b6647421dfc19827fd89/docs/reference/signal-artifacts.md) | `exact-source` |
| `alpha-research` | `docs/concepts/research-protocols.md` | 1 | [source](https://github.com/runchengxie/alpha-research/blob/e9241fbabbdab41fbfa3b6647421dfc19827fd89/docs/concepts/research-protocols.md) | `exact-source` |
| `alpha-research` | `docs/concepts/minute-factors.md` | 1 | [source](https://github.com/runchengxie/alpha-research/blob/e9241fbabbdab41fbfa3b6647421dfc19827fd89/docs/concepts/minute-factors.md) | `exact-source` |
| `alpha-research` | `docs/namespace-migration.md` | 1 | [source](https://github.com/runchengxie/alpha-research/blob/e9241fbabbdab41fbfa3b6647421dfc19827fd89/docs/namespace-migration.md) | `exact-source` |
| `portfolio-backtester` | `docs/guides/incumbent-requalification.md` | 3 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/guides/incumbent-requalification.md) | `exact-source` |
| `portfolio-backtester` | `docs/concepts/style-factor-portfolio-weighting.md` | 4 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/concepts/style-factor-portfolio-weighting.md) | `exact-source` |
| `portfolio-backtester` | `docs/concepts/backtest-spec.md` | 3 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/concepts/backtest-spec.md) | `exact-source` |
| `portfolio-backtester` | `docs/reference/outputs/positions.md` | 2 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/reference/outputs/positions.md) | `exact-source` |
| `portfolio-backtester` | `docs/framework-integration-ledger.yml` | 3 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/framework-integration-ledger.yml) | `exact-source` |
| `portfolio-backtester` | `docs/concepts/execution-costs.md` | 2 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/concepts/execution-costs.md) | `exact-source` |
| `portfolio-backtester` | `docs/concepts/turnover.md` | 2 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/concepts/turnover.md) | `exact-source` |
| `portfolio-backtester` | `docs/concepts/cost-breakdown.md` | 2 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/concepts/cost-breakdown.md) | `exact-source` |
| `portfolio-backtester` | `docs/guides/sleeve-portfolio.md` | 1 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/guides/sleeve-portfolio.md) | `exact-source` |
| `portfolio-backtester` | `docs/concepts/backtest-configuration.md` | 1 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/concepts/backtest-configuration.md) | `exact-source` |
| `portfolio-backtester` | `docs/reference/allocation-reference.md` | 1 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/reference/allocation-reference.md) | `exact-source` |
| `portfolio-backtester` | `docs/grid-support.md` | 1 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/grid-support.md) | `exact-source` |
| `portfolio-backtester` | `docs/namespace-migration.md` | 1 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/namespace-migration.md) | `exact-source` |
| `portfolio-backtester` | `docs/ownership-migration.md` | 1 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/ownership-migration.md) | `exact-source` |
| `portfolio-backtester` | `docs/guides/incumbent-requalification-oos-controls.md` | 1 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/guides/incumbent-requalification-oos-controls.md) | `exact-source` |
| `portfolio-backtester` | `docs/concepts/canonical-backtest-bundle.md` | 1 | [source](https://github.com/runchengxie/portfolio-backtester/blob/b84e79648df5ab73c2ca9e81cba790d2a2e87aa2/docs/concepts/canonical-backtest-bundle.md) | `exact-source` |
| `quant-execution-engine` | `docs/architecture/current-capabilities.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/current-capabilities.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/architecture/execution-foundation.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/execution-foundation.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/architecture/typed-execution-domain.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/typed-execution-domain.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/architecture/archive` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/archive) | `historical-root-document` |
| `quant-execution-engine` | `docs/operations/brokers/current-capabilities.md` | 4 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/current-capabilities.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/operations/current-capabilities.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/current-capabilities.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/operations/alpaca-paper-smoke.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/alpaca-paper-smoke.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/operations/ibkr-paper-smoke.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/ibkr-paper-smoke.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/operations/longport-paper-failure-smoke.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/longport-paper-failure-smoke.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/operations/longport-real-smoke.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/longport-real-smoke.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/reference/current-capabilities.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/current-capabilities.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/reference/evidence.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/evidence.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/reference/typed-execution-domain.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/typed-execution-domain.md) | `historical-root-document` |
| `quant-execution-engine` | `docs/reference/research-handoff-governance.md` | 1 | [source](https://github.com/runchengxie/quant-execution-engine/blob/cb3cf100c49f1210f2006ef6435cacc49e8ede20/docs/research-handoff-governance.md) | `historical-root-document` |
| `strategy-pipeline` | `docs/integrating-an-owner.md` | 2 | [source](https://github.com/runchengxie/strategy-pipeline/blob/f78b0e7ae8a4cfc4f32722bab370433bb4323ac9/docs/integrating-an-owner.md) | `exact-source` |
| `strategy-pipeline` | `docs/e2-promotion-receipt.md` | 1 | [source](https://github.com/runchengxie/strategy-pipeline/blob/f78b0e7ae8a4cfc4f32722bab370433bb4323ac9/docs/e2-promotion-receipt.md) | `exact-source` |
| `strategy-pipeline` | `docs/output-summary.md` | 1 | [source](https://github.com/runchengxie/strategy-pipeline/blob/f78b0e7ae8a4cfc4f32722bab370433bb4323ac9/docs/output-summary.md) | `exact-source` |
| `strategy-pipeline` | `docs/output-orchestration.md` | 1 | [source](https://github.com/runchengxie/strategy-pipeline/blob/f78b0e7ae8a4cfc4f32722bab370433bb4323ac9/docs/output-orchestration.md) | `exact-source` |
| `strategy-pipeline` | `docs/operations/quality-gates.md` | 2 | [source](https://github.com/runchengxie/strategy-pipeline/blob/f78b0e7ae8a4cfc4f32722bab370433bb4323ac9/docs/operations/quality-gates.md) | `exact-source` |
| `strategy-pipeline` | `docs/reference/configuration.md` | 2 | [source](https://github.com/runchengxie/strategy-pipeline/blob/f78b0e7ae8a4cfc4f32722bab370433bb4323ac9/docs/reference/configuration.md) | `exact-source` |
| `strategy-pipeline` | `docs/reference/cli-helpers.md` | 2 | [source](https://github.com/runchengxie/strategy-pipeline/blob/f78b0e7ae8a4cfc4f32722bab370433bb4323ac9/docs/reference/cli-helpers.md) | `exact-source` |

## Provenance and limits

Source revisions follow the historical-materials manifest and repository inventory. Each source target was checked against the complete Git tree at the recorded immutable revision. Historical workspace destinations additionally use the gitlink recorded in the workspace tree. The original local-only data snapshot remains unavailable. Unresolved rows need source history or retained artifact evidence before further correction.
