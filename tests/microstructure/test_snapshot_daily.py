import json

import numpy as np
import pytest
from ticknet.eventstream.snapshot_daily import aggregate_snapshot_daily_ofi


def run(t, sizes=None, **kw):
    n = len(t)
    return aggregate_snapshot_daily_ofi(
        t,
        [1] * n,
        sizes if sizes is not None else list(range(n)),
        [2] * n,
        [0] * n,
        session_intervals_ms=kw.pop("sessions", [[0, 10], [20, 30]]),
        max_gap_ms=kw.pop("gap", 3),
        **kw,
    )


def test_statistics():
    s = run([0, 1, 2], [0, 2, 6])
    assert (s.ofi_sum, s.ofi_mean, s.ofi_std) == (6, 3, 1)
    assert s.valid_increment_count == 2
    json.dumps(s.to_mapping(), allow_nan=False)


@pytest.mark.parametrize("t", [[], [1]])
def test_unknown(t):
    s = run(t)
    assert s.ofi_sum is s.ofi_mean is s.ofi_std is None


def test_boundaries():
    s = run([0, 3, 7, 20, 21], reset=[False, False, False, False, True])
    assert s.valid_increment_count == 1
    assert s.segment_count == 4
    assert s.ofi_std == 0
    assert "coverage" not in str(s.to_mapping())


@pytest.mark.parametrize("t", [[1, 1], [2, 1], [10], [30], [True], [1.0]])
def test_bad_times(t):
    with pytest.raises(ValueError):
        run(t)


@pytest.mark.parametrize(
    "kw",
    [
        {"gap": 0},
        {"gap": True},
        {"gap": 1.0},
        {"reset": [0]},
        {"sessions": [[0, 3], [2, 4]]},
        {"sessions": []},
    ],
)
def test_bad_policy(kw):
    with pytest.raises(ValueError):
        run([1], **kw)


def test_invalid_not_bridged():
    with pytest.raises(ValueError):
        run([0, 1, 2], [1, np.nan, 2], reset=[True, True, True])


def test_reset_extreme():
    s = aggregate_snapshot_daily_ofi(
        [0, 1],
        [1, 1],
        [1e308, 0],
        [2, 2],
        [0, 1e308],
        session_intervals_ms=[[0, 3]],
        max_gap_ms=2,
        reset=[True, True],
    )
    assert s.ofi_sum is None


def test_zero_and_immutable():
    t = np.array([0, 1])
    original = t.copy()
    assert run(t, [0, 0]).ofi_sum == 0
    np.testing.assert_array_equal(t, original)


def test_clock_extremes():
    lo, hi = -(2**63), 2**63 - 1
    s = run(np.array([lo, hi - 1], dtype=np.int64), sessions=[[lo, hi]], gap=hi)
    assert s.segment_count == 2
    with pytest.raises(ValueError):
        run(np.array([2**63], dtype=np.uint64))


@pytest.mark.parametrize("sizes", [[1, 2], [-1], [np.inf]])
def test_invalid_sizes(sizes):
    with pytest.raises(ValueError):
        run([1], sizes)


def test_counts_and_no_coverage_claim():
    empty = run([])
    one = run([1])
    morning = run([1, 2, 3])
    assert (empty.segment_count, empty.valid_increment_count, empty.adjacent_pair_count) == (
        0,
        0,
        0,
    )
    assert (one.segment_count, one.valid_increment_count, one.adjacent_pair_count) == (1, 0, 0)
    assert one.observed_pair_valid_fraction is None
    assert morning.observed_pair_valid_fraction == 1
    assert all("coverage" not in k for k in morning.to_mapping())


def test_reset_immutable():
    reset = np.array([False, False])
    original = reset.copy()
    run([1, 2], reset=reset)
    np.testing.assert_array_equal(reset, original)


def test_summary_overflow():
    with pytest.raises(FloatingPointError):
        aggregate_snapshot_daily_ofi(
            [0, 1, 2],
            [1, 2, 3],
            [1e308] * 3,
            [4] * 3,
            [0] * 3,
            session_intervals_ms=[[0, 3]],
            max_gap_ms=2,
        )
