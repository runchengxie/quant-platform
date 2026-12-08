"""Opt-in daily snapshot OFI statistics, without asset or coverage assumptions."""

import math
from dataclasses import asdict, dataclass
from itertools import pairwise

import numpy as np
from numpy.typing import ArrayLike

from .ofi import best_quote_ofi


@dataclass(frozen=True)
class SnapshotDailyOFISummary:
    """Raw input-size-unit statistics; missing increments are not zero flow."""

    observed_snapshot_count: int
    adjacent_pair_count: int
    valid_increment_count: int
    segment_count: int
    observed_pair_valid_fraction: float | None
    ofi_sum: float | None
    ofi_mean: float | None
    ofi_std: float | None
    schema_version: int = 1

    def to_mapping(self) -> dict[str, int | float | None]:
        """Return JSON-safe values (no NaN)."""
        return asdict(self)


def _integers(value: ArrayLike, name: str) -> np.ndarray:
    a = np.asarray(value)
    if a.size == 0 and a.ndim == 1:
        return np.array([], dtype=np.int64)
    if a.dtype.kind not in "iu" or (a.size and (a.min() < -(2**63) or a.max() > 2**63 - 1)):
        raise ValueError(f"{name} must contain signed-64-bit-compatible integers")
    return a.astype(np.int64)


def aggregate_snapshot_daily_ofi(
    time_ms: ArrayLike,
    bid_price: ArrayLike,
    bid_size: ArrayLike,
    ask_price: ArrayLike,
    ask_size: ArrayLike,
    *,
    session_intervals_ms: ArrayLike,
    max_gap_ms: int,
    reset: ArrayLike | None = None,
) -> SnapshotDailyOFISummary:
    """Reduce one instrument/day in caller-declared integer-ms coordinates.

    Sessions are ordered, nonoverlapping half-open intervals. Times must be
    strictly increasing; no sorting, row dropping or unit inference occurs.
    Session changes, gaps strictly larger than max_gap_ms and explicit resets
    start independent segments. No full-session coverage is inferred.
    """
    t = _integers(time_ms, "time_ms")
    intervals = _integers(session_intervals_ms, "session_intervals_ms")
    if t.ndim != 1:
        raise ValueError("time_ms must be one-dimensional")
    _validate_clock(t, intervals, max_gap_ms)
    quotes = _quotes(t, bid_price, bid_size, ask_price, ask_size)
    boundaries = np.zeros(len(t), dtype=bool) if reset is None else np.asarray(reset).copy()
    if boundaries.dtype != np.bool_ or boundaries.shape != t.shape:
        raise ValueError("reset must be an aligned boolean array")
    indices = np.searchsorted(intervals[:, 0], t, side="right") - 1
    if np.any(indices < 0) or np.any(t >= intervals[np.maximum(indices, 0), 1]):
        raise ValueError("observation outside declared sessions")
    if len(t):
        boundaries[0] = True
        # Python integer subtraction avoids overflow at extreme clock origins.
        boundaries[1:] |= np.array(
            [int(b) - int(a) > max_gap_ms for a, b in pairwise(t)], dtype=bool
        )
        boundaries[1:] |= indices[1:] != indices[:-1]
    starts = np.flatnonzero(boundaries)
    values = []
    for start, stop in pairwise([*starts, len(t)]):
        values.extend(best_quote_ofi(*(x[start:stop] for x in quotes))[1:].tolist())
    n = len(values)
    total = mean = std = None
    if n:
        scale = max(abs(x) for x in values)
        scaled = np.array(values) / scale if scale else np.zeros(n)
        try:
            total = float(math.fsum(values))
        except OverflowError as error:
            raise FloatingPointError("OFI summary overflow") from error
        mean = float(np.mean(scaled) * scale)
        std = float(np.std(scaled, ddof=0) * scale)
        if not all(math.isfinite(x) for x in (total, mean, std)):
            raise FloatingPointError("OFI summary overflow")
    pairs = max(len(t) - 1, 0)
    return SnapshotDailyOFISummary(
        len(t), pairs, n, len(starts), n / pairs if pairs else None, total, mean, std
    )


def _quotes(t, bid_price, bid_size, ask_price, ask_size):
    quotes = [np.asarray(x, dtype=np.float64) for x in (bid_price, bid_size, ask_price, ask_size)]
    if any(x.shape != t.shape for x in quotes):
        raise ValueError("quotes must be aligned one-dimensional arrays")
    # Validate every row before segmentation, without cross-row arithmetic.
    bp, bs, ap, asks = quotes
    if any(not np.isfinite(x).all() for x in quotes):
        raise ValueError("quotes must be finite")
    if np.any(bp <= 0) or np.any(ap <= 0) or np.any(bp > ap):
        raise ValueError("prices must be positive and noncrossed")
    if np.any(bs < 0) or np.any(asks < 0):
        raise ValueError("sizes must be nonnegative")
    return quotes


def _validate_clock(t, intervals, max_gap_ms):
    if intervals.ndim != 2 or intervals.shape[1] != 2 or not len(intervals):
        raise ValueError("sessions must be a nonempty (n, 2) array")
    if np.any(intervals[:, 0] >= intervals[:, 1]) or np.any(intervals[1:, 0] < intervals[:-1, 1]):
        raise ValueError("sessions must be ordered, nonoverlapping and nonempty")
    if (
        isinstance(max_gap_ms, (bool, np.bool_))
        or not isinstance(max_gap_ms, (int, np.integer))
        or not 0 < max_gap_ms <= 2**63 - 1
    ):
        raise ValueError("max_gap_ms must be a positive signed-64-bit integer")
    if np.any(t[1:] <= t[:-1]):
        raise ValueError("times must be strictly increasing")
