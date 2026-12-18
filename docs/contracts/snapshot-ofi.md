# Snapshot best-quote order-flow imbalance

`ticknet.eventstream.ofi.best_quote_ofi` is an opt-in, strategy-neutral feature
primitive. It does not modify event packs, daily schemas, training or published
assets. It is a snapshot proxy, not complete order-by-order event OFI: changes
between observations cannot be recovered.

Provide aligned bid/ask prices and displayed sizes for causally ordered snapshots.
The caller owns timestamp validation and deterministic ordering: reject duplicate
or decreasing observation timestamps upstream rather than infer order from price.
This primitive accepts no timestamps and cannot detect reordered observations.
Set the boolean `reset` mask at each instrument/session/day boundary and after
unobserved gaps. The first observation and each reset observation yield NaN,
not a fabricated zero. Never aggregate across boundaries without a missing-value
policy; in particular an all-NaN interval is unknown, not zero flow.

For consecutive observations, the bid term adds current size if price is unchanged
or higher and removes prior size if unchanged or lower. The ask term subtracts
current size if unchanged or lower and adds prior size if unchanged or higher.
Equal-price terms therefore reduce to depth differences. Output uses input size
units, without division: zero depth is valid and there is no zero-denominator
normalization. Prices must be positive and noncrossed; sizes nonnegative; all
values finite. Locked quotes are accepted. Overflow raises rather than returning
infinite flow.

The feature becomes available only when the current snapshot is observed, not
at the previous snapshot time. Synthetic tests establish arithmetic, boundaries,
input rejection and prefix causality; no real-data predictive-return or trading
performance validation is claimed.
