import numpy as np
import pandas as pd
import pytest
from alpha_research.factor_expression import evaluate_factors, parse_factor

FORMULAS = [
    f"{name}(X,3)"
    for name in [
        "TS_MEAN",
        "TS_SUM",
        "TS_MAX",
        "TS_MIN",
        "TS_RANK",
        "TS_SLOPE",
        "TS_RSQUARE",
        "TS_RESI",
        "DECAY_LINEAR",
        "STDDEV",
        "RETURNS",
        "DELAY",
    ]
] + [
    "TS_QUANTILE(X,3,0.25)",
    "LOG(X)",
    "ABS(X)",
    "SIGN(X)",
    "POWER(X,2)",
    "WHERE(X>1,X,Y)",
    "CS_ZSCORE(X)",
    "CS_NEUTRALIZE(X,G)",
    "CS_SCALE(X)",
    "COVARIANCE(X,Y,3)",
    "CORRELATION(X,Y,3)",
    "RANK(TS_SLOPE(X,3)/X)",
    "-RANK(CORRELATION(RETURNS(X,1),Y,3))",
    "X/TS_MEAN(X,3)",
]


def panel():
    idx = pd.MultiIndex.from_product([range(8), list("abcd")], names=["date", "symbol"])
    return pd.DataFrame(
        {
            "X": [10, 20, 20, 30, 11, 20, 1, np.nan, 12, 20, 2, 0, 13, 20, 3, -1, *range(16)],
            "Y": np.arange(32) ** 2,
            "G": [1, 1, 2, 2] * 8,
        },
        index=idx,
    )


def test_batch_parity_and_causality():
    pytest.importorskip("polars")
    frame = panel()
    formulas = {f: f for f in FORMULAS}
    expected = evaluate_factors(frame, formulas)
    actual = evaluate_factors(frame, formulas, backend="polars")
    pd.testing.assert_frame_equal(actual, expected, atol=1e-9)
    pd.testing.assert_frame_equal(
        actual.iloc[:24], evaluate_factors(frame.iloc[:24], formulas, backend="polars")
    )


def test_reference():
    frame = panel()
    assert parse_factor("RANK(X)").evaluate(frame).iloc[:4].tolist() == [0.25, 0.625, 0.625, 1]
    assert parse_factor("TS_MEAN(RETURNS(X,2),3)").lookback() == 5
    for name, value in zip(
        ("TS_RANK", "TS_SLOPE", "TS_RSQUARE", "TS_RESI", "DECAY_LINEAR"),
        (1, 1, 1, 0, 68 / 6),
        strict=True,
    ):
        assert parse_factor(f"{name}(X,3)").evaluate(frame).iloc[8] == pytest.approx(value)
    for text in ("TS_MEAN(X,-1)", "TS_QUANTILE(X,2,1.1)", "WHERE(X>0,X,Y[1])", "TS_SUM(X,Y)"):
        with pytest.raises(ValueError):
            parse_factor(text)


def test_shared(monkeypatch):
    import alpha_research.factor_expression as module

    calls = []
    original = module.pandas_call

    def count(name, *args):
        calls.append(name)
        return original(name, *args)

    monkeypatch.setattr(module, "pandas_call", count)
    evaluate_factors(panel(), {"a": "TS_MEAN(X,3)", "b": "X / TS_MEAN(X, 3)"})
    assert calls == ["TS_MEAN"]


def test_dataset_does_not_bridge_suspension():
    from alpha_research.factor_dataset import FactorDataset

    dates = pd.date_range("2025-01-01", periods=5)
    frame = pd.DataFrame(
        {"OPEN": [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]},
        index=pd.MultiIndex.from_product([dates, ["a", "b"]], names=["date", "symbol"]),
    )
    dataset = FactorDataset("sample", reader=lambda u, f: (frame.drop((dates[1], "a")), dates))
    dataset.add_feature("rank", "RANK(OPEN)")
    dataset.set_target("next_open_to_following_open")
    result = dataset.prepare()
    assert np.isnan(result.loc[(dates[0], "a"), "target"])
    assert result.loc[(dates[0], "b"), "target"] == 3
    assert dataset.evaluate().shape == (5, 1)
    assert dataset.specs["rank"].dependencies == ("OPEN",)
