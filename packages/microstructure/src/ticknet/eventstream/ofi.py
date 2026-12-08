"""Strategy-neutral best-quote order-flow imbalance for ordered snapshots."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray


def best_quote_ofi(
    bid_price: ArrayLike,
    bid_size: ArrayLike,
    ask_price: ArrayLike,
    ask_size: ArrayLike,
    *,
    reset: ArrayLike | None = None,
) -> NDArray[np.float64]:
    """Return unnormalized Cont-style OFI increments in displayed-size units.

    Inputs must be aligned one-dimensional finite arrays, already in causal
    snapshot order for one instrument/session. Prices are positive, sizes
    nonnegative, and locked quotes are allowed but crossed quotes are not.
    ``reset[i]`` starts a new independent segment (instrument, session or gap).
    Segment starts, including row zero, are NaN: no preceding quote is known.
    Equal-price updates contribute size differences; a price improvement adds
    current depth and a deterioration removes previous depth. Ask contributions
    have the opposite sign. No sorting, filling, normalization or future lookup
    is performed. Callers must supply boundaries before aggregating increments.
    """
    arrays = [
        np.asarray(value, dtype=np.float64) for value in (bid_price, bid_size, ask_price, ask_size)
    ]
    if any(value.ndim != 1 for value in arrays):
        raise ValueError("quote inputs must be one-dimensional")
    if len({value.size for value in arrays}) != 1:
        raise ValueError("quote inputs must have equal lengths")
    if any(not np.isfinite(value).all() for value in arrays):
        raise ValueError("quote inputs must be finite")
    bp, bs, ap, ass = arrays
    if (bp <= 0).any() or (ap <= 0).any():
        raise ValueError("prices must be positive")
    if (bs < 0).any() or (ass < 0).any():
        raise ValueError("sizes must be nonnegative")
    if (bp > ap).any():
        raise ValueError("crossed quotes are not supported")
    boundaries = np.zeros(bp.size, dtype=bool) if reset is None else np.asarray(reset)
    if boundaries.dtype != np.bool_ or boundaries.shape != bp.shape:
        raise ValueError("reset must be an aligned one-dimensional boolean array")
    result = np.full(bp.size, np.nan, dtype=np.float64)
    with np.errstate(over="raise", invalid="raise"):
        result[1:] = (
            np.where(bp[1:] >= bp[:-1], bs[1:], 0.0)
            - np.where(bp[1:] <= bp[:-1], bs[:-1], 0.0)
            - np.where(ap[1:] <= ap[:-1], ass[1:], 0.0)
            + np.where(ap[1:] >= ap[:-1], ass[:-1], 0.0)
        )
    result[boundaries] = np.nan
    return result
