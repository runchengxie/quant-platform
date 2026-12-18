import numpy as np
import pytest
from ticknet.eventstream.ofi import best_quote_ofi


@pytest.mark.parametrize("bid,ask,expected", [(10, 12, 3), (11, 13, 12), (9, 11, -9)])
def test_price_moves(bid, ask, expected):
    result = best_quote_ofi([10, bid], [5, 7], [12, ask], [5, 4])
    assert np.isnan(result[0])
    assert result[1] == expected


@pytest.mark.parametrize("bid,ask,expected", [(11, 12, 8), (9, 12, -4), (10, 13, 7), (10, 11, -2)])
def test_independent_sides(bid, ask, expected):
    assert best_quote_ofi([10, bid], [5, 7], [12, ask], [5, 4])[1] == expected


def test_boundaries_and_zero_depth():
    result = best_quote_ofi(
        [10] * 4, [0, 2, 0, 3], [12] * 4, [0] * 4, reset=[False, False, True, False]
    )
    np.testing.assert_allclose(result, [np.nan, 2, np.nan, 3], equal_nan=True)
    assert best_quote_ofi([], [], [], []).size == 0
    assert np.isnan(best_quote_ofi([1], [0], [1], [0])[0])


@pytest.mark.parametrize(
    "args",
    [
        ([0], [1], [2], [1]),
        ([3], [1], [2], [1]),
        ([1], [-1], [2], [1]),
        ([np.nan], [1], [2], [1]),
        ([1], [1], [np.inf], [1]),
        ([1, 1], [1], [2], [1]),
        ([[1]], [1], [2], [1]),
    ],
)
def test_invalid_quotes(args):
    with pytest.raises(ValueError):
        best_quote_ofi(*args)


@pytest.mark.parametrize("reset", [[0], [True, False], [[True]]])
def test_invalid_boundaries(reset):
    with pytest.raises(ValueError):
        best_quote_ofi([1], [0], [2], [0], reset=reset)


def test_causal_prefix_and_no_mutation():
    bid = np.array([10.0, 10.0, 11.0])
    original = bid.copy()
    full = best_quote_ofi(bid, [5, 6, 7], [12, 12, 13], [4, 3, 2])
    prefix = best_quote_ofi(bid[:2], [5, 6], [12, 12], [4, 3])
    np.testing.assert_allclose(full[:2], prefix, equal_nan=True)
    np.testing.assert_array_equal(bid, original)
