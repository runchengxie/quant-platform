from __future__ import annotations

import json

import numpy as np
import pandas as pd
from alpha_research.style_replica import signal_generator
from alpha_research.style_replica.resvol import compute_resvol_factor
from alpha_research.style_replica.score_a import compute_score_a
from alpha_research.style_replica.score_b import compute_score_b
from research_contracts import ArtifactEnvelopeV2, file_sha256, read_artifact_envelope


def test_generate_daily_signals_decorates_and_ranks_scores(monkeypatch) -> None:
    dates = pd.to_datetime(["2025-01-02", "2025-01-03"])
    prices = pd.DataFrame(
        {"THEMED": [10.0, 10.5], "UNTHEMED": [20.0, 19.5]},
        index=dates,
    )
    factors = {"placeholder": prices}
    score_a = pd.DataFrame(
        {"THEMED": [0.8, 0.4], "UNTHEMED": [0.9, 0.2]},
        index=dates,
    )
    score_b = pd.DataFrame(
        {"THEMED": [0.3, 0.7], "UNTHEMED": [0.6, 0.9]},
        index=dates,
    )
    industry = pd.DataFrame(
        {
            "symbol": ["THEMED", "UNTHEMED"],
            "industry_name": ["集成电路", "白酒"],
        }
    )

    monkeypatch.setattr(
        signal_generator,
        "compute_all_style_factors",
        lambda *args, **kwargs: factors,
    )
    monkeypatch.setattr(signal_generator, "compute_score_a", lambda factor_map: score_a)
    monkeypatch.setattr(signal_generator, "compute_score_b", lambda factor_map: score_b)

    result = signal_generator.generate_daily_signals(prices, industry_frame=industry)

    first_day = result[result["signal_date"] == "20250102"].set_index("symbol")
    second_day = result[result["signal_date"] == "20250103"].set_index("symbol")
    assert first_day.loc["THEMED", "leg"] == "A"
    assert first_day.loc["UNTHEMED", "leg"] == "B"
    assert first_day.loc["UNTHEMED", "raw_pred"] == 0.9
    assert first_day.loc["UNTHEMED", "rank"] == 1
    assert second_day.loc["THEMED", "raw_pred"] == 0.7
    assert second_day.loc["UNTHEMED", "rank"] == 1
    assert result["model_version"].eq(signal_generator.MODEL_VERSION).all()
    assert not result["eligible_for_backtest"].any()
    assert not result["eligible_for_live"].any()


def test_dated_st_status_filters_each_signal_date(monkeypatch) -> None:
    dates = pd.bdate_range("2025-01-02", periods=122)
    prices = pd.DataFrame({"A": 10.0, "B": 20.0}, index=dates)
    scores = pd.DataFrame({"A": [0.8, 0.9], "B": [0.4, 0.5]}, index=dates[-2:])
    monkeypatch.setattr(signal_generator, "compute_all_style_factors", lambda *a, **k: {})
    monkeypatch.setattr(signal_generator, "compute_score_a", lambda factors: scores)
    monkeypatch.setattr(signal_generator, "compute_score_b", lambda factors: scores)
    instruments = pd.DataFrame(
        {
            "symbol": ["A", "B", "A", "B"],
            "trade_date": [dates[-2], dates[-2], dates[-1], dates[-1]],
            "is_st": [False, False, True, False],
            "st_available_from": [None, None, dates[-1], None],
            "is_suspended": [False] * 4,
            "list_date": ["20200101"] * 4,
            "name": ["ST 当前名称"] * 4,
        }
    )
    result = signal_generator.generate_daily_signals(prices, instruments=instruments)
    by_date = result.groupby("signal_date")["symbol"].apply(set).to_dict()
    assert by_date[dates[-2].strftime("%Y%m%d")] == {"A", "B"}
    assert by_date[dates[-1].strftime("%Y%m%d")] == {"B"}
    assert result["eligible_for_backtest"].all()


def test_scores_allow_optional_intraday_factors_to_be_absent() -> None:
    frame = pd.DataFrame(
        [[0.1, 0.2], [0.3, 0.4]],
        index=pd.date_range("2025-01-02", periods=2),
        columns=pd.Index(["A", "B"]),
    )
    common = {
        "resvol": frame,
        "liquidity": frame,
        "mom20": frame,
        "mom120": frame,
    }
    factors_a = {
        **common,
        "size": frame,
        "beta": frame,
        "industry_mom": frame,
    }
    factors_b = {**common, "vol_convergence": frame}

    assert compute_score_a(factors_a).notna().to_numpy().all()
    assert compute_score_b(factors_b).notna().to_numpy().all()


def test_resvol_uses_observation_level_regression_residuals() -> None:
    rng = np.random.default_rng(42)
    dates = pd.date_range("2025-01-02", periods=80)
    market = pd.Series(rng.normal(0.0, 0.01, len(dates)), index=dates)
    returns = pd.DataFrame(
        {
            "A": 1.2 * market + rng.normal(0.0, 0.004, len(dates)),
            "B": 0.8 * market + rng.normal(0.0, 0.006, len(dates)),
        },
        index=dates,
    )

    result = compute_resvol_factor(returns, market_returns=market)

    assert result.iloc[:39].isna().all().all()
    assert result.iloc[39:].notna().all().all()
    assert (result.iloc[39:] > 0.0).all().all()


def test_style_replica_write_attaches_readable_v2_envelope(tmp_path, monkeypatch) -> None:
    dates = pd.to_datetime(["2025-01-02", "2025-01-03"])
    prices = pd.DataFrame(
        {"THEMED": [10.0, 10.5], "UNTHEMED": [20.0, 19.5]},
        index=dates,
    )
    factors = {"placeholder": prices}
    score_a = pd.DataFrame(
        {"THEMED": [0.8, 0.4], "UNTHEMED": [0.9, 0.2]},
        index=dates,
    )
    score_b = pd.DataFrame(
        {"THEMED": [0.3, 0.7], "UNTHEMED": [0.6, 0.9]},
        index=dates,
    )
    monkeypatch.setattr(
        signal_generator,
        "compute_all_style_factors",
        lambda *args, **kwargs: factors,
    )
    monkeypatch.setattr(signal_generator, "compute_score_a", lambda factor_map: score_a)
    monkeypatch.setattr(signal_generator, "compute_score_b", lambda factor_map: score_b)

    gen = signal_generator.StyleReplicaSignalGenerator()
    signals = gen.generate(prices)
    canonical, _ = gen.write(
        signals,
        tmp_path,
        run_id="run-demo",
        lineage=[("signals.parquet", "c" * 64)],
    )

    meta_path = tmp_path / "signals_style_replica.meta.json"
    payload = json.loads(meta_path.read_text(encoding="utf-8"))
    envelope = read_artifact_envelope(payload, allow_legacy=False)

    assert isinstance(envelope, ArtifactEnvelopeV2)
    assert envelope.run_id == "run-demo"
    assert envelope.artifact_id == "signals_style_replica:run-demo"
    assert envelope.artifact_type == "signals_style_replica.parquet"
    assert envelope.created_at.utcoffset() is not None
    assert envelope.producer.repository == "alpha-research"
    assert envelope.producer.backend == "style_replica"
    assert envelope.content_sha256 == file_sha256(tmp_path / "signals_style_replica.parquet")
    assert len(envelope.lineage) == 1
    assert envelope.lineage[0].artifact_id == "signals.parquet"
    assert not canonical.empty


def test_later_first_close_cannot_change_prior_eligible_scores_or_ranks() -> None:
    dates = pd.bdate_range("2020-01-02", periods=128)
    rng = np.random.default_rng(4100)
    prices = pd.DataFrame(
        10 * np.exp(np.cumsum(rng.normal(0, 0.01, (128, 4)), axis=0)),
        columns=list("ABCD"),
        index=dates,
    )
    prices.loc[dates[:124], "D"] = np.nan
    status = pd.MultiIndex.from_product(
        [dates, prices.columns], names=["trade_date", "symbol"]
    ).to_frame(index=False)
    status = status.assign(
        list_date="20180101", is_st=False, st_available_from=None, is_suspended=False
    )
    short = signal_generator.generate_daily_signals(
        prices.iloc[:124, :3], instruments=status[status.trade_date < dates[124]]
    )
    full = signal_generator.generate_daily_signals(prices, instruments=status)
    assert len(short) == 15
    assert set(full.symbol) == {"A", "B", "C"}
    prior = full.loc[full.signal_date < dates[124].strftime("%Y%m%d")].reset_index(drop=True)
    pd.testing.assert_frame_equal(short, prior, check_exact=True)


def test_each_cross_section_matches_a_run_with_only_observed_columns() -> None:
    dates = pd.bdate_range("2023-01-02", periods=8)
    prices = pd.DataFrame(
        {
            "A": [np.nan, 7, 7, 8, 8, 9, 10, 11],
            "B": [np.nan, 8, 9, 8, np.nan, 7, 6, 7],
            "C": [np.nan, np.nan, np.nan, 5, 6, 5, 7, 7],
            "D": [np.nan, np.nan, np.nan, 8, 9, 7, 6, 6],
            "E": [np.nan] * 8,
        },
        index=dates,
    )
    market_cap = pd.DataFrame(
        np.tile([1.0, 3.0, 2.0, 4.0, 0.5], (8, 1)), index=dates, columns=prices.columns
    )
    full = signal_generator.generate_daily_signals(prices, market_cap_panel=market_cap)
    assert len(full) == 24
    assert not full.eligible_for_live.any()
    for date in dates[1:]:
        today = prices.loc[:date].dropna(axis=1, how="all")
        reference = signal_generator.generate_daily_signals(
            today, market_cap_panel=market_cap.loc[:date, today.columns]
        )
        day = date.strftime("%Y%m%d")
        pd.testing.assert_frame_equal(
            full.loc[full.signal_date == day].reset_index(drop=True),
            reference.loc[reference.signal_date == day].reset_index(drop=True),
            check_exact=True,
        )


def test_no_observed_closes_produces_no_signals() -> None:
    prices = pd.DataFrame({"A": [np.nan, np.nan]}, index=pd.bdate_range("2023-01-02", periods=2))
    assert signal_generator.generate_daily_signals(prices).empty
