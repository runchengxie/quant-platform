# quant-platform

`quant-platform` is a reusable quantitative research framework for backtesting, portfolio construction, risk analysis, execution simulation, and public research artifact contracts. It is designed for research code and tools. It does not store real strategy data, proprietary features, credentials, or research conclusions.

[中文 README](README.zh-CN.md) · [English language policy](docs/LANGUAGE_POLICY.md) · [中文语言政策](docs/LANGUAGE_POLICY.zh-CN.md)

Platform 0.3.0 supports Python 3.12 and 3.13 with Engine Core 0.3.0 and SDK 0.3.0 at merged revision `63923d940622c2a6f4536050e2f8af892570f129`. Core and SDK use the same exact VCS pin; no PyPI publication is required. Engine owns daily execution, diagnostic leg/period accounting, minute execution, paper accounts, reservations, execution planning and deterministic matching/replay/impact. Compatibility modules expose the identical Core objects; the pending adapter preserves Platform's full sparse validation and actual optimizer result. OSQP, statistical risk, research calibration, `pool_sleeves`, target construction, research statistics, publication and model training remain Platform responsibilities. Aliases stay for at least two minor-release cycles and until all recorded supported consumers migrate.

Check the [manifest](pyproject.toml) and [lock](uv.lock) for the current pin. Revision `3e0514ee` identifies the historical [suspension policy receipt](docs/migration/engine-suspension-policy.json).



[Online documentation](https://runchengxie.github.io/quant-platform/)

## Quick start

Use Python 3.12 or 3.13 with `uv`.

```bash
uv sync --locked --all-groups
```

Then run the [first backtest example](docs/getting-started/first-backtest.md). It uses synthetic data and does not require real market data or provider credentials.

## Read next

- [Platform overview](docs/concepts/platform-overview.md)
- [Installation and environments](docs/getting-started/installation.md)
- [First backtest](docs/getting-started/first-backtest.md)
- [Understanding results](docs/getting-started/understanding-results.md)
- [Framework backends](docs/alpha/concepts/framework-backends.md)
- [Execution simulation](docs/guides/execution-simulation.md)
- [Documentation index](docs/README.md)

## Project boundary

This repository maintains strategy-agnostic quantitative mechanisms. Strategy assumptions, proprietary features, and promotion rules belong to the private research layer. Market data production belongs to [quant-market-data-platform](https://github.com/runchengxie/quant-market-data-platform), strategy-specific research belongs to private `quant-research`, and persistent execution of submitted jobs belongs to [quant-backtest-runtime](https://github.com/runchengxie/quant-backtest-runtime).

The Alpha module boundary is documented in [framework backends](docs/alpha/concepts/framework-backends.md).

The existing `portfolio_backtester` Python import namespace remains for compatibility.

## Independent Rust engine

[quant-backtest-engine](https://github.com/runchengxie/quant-backtest-engine) provides
an independent Rust library and CLI backed by NautilusTrader. Existing Python backends
remain supported. See [engine ownership and migration limits](docs/concepts/backend-architecture.en.md#independent-rust-engine)
for the new boundary and verified capabilities.
