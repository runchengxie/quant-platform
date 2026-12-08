# Daily snapshot OFI reducer

Use `ticknet.eventstream.snapshot_daily.aggregate_snapshot_daily_ofi` for opt-in,
strategy-neutral daily statistics; the legacy `aggregate_day` is unchanged.

Supply one instrument/day, strictly increasing integer milliseconds and ordered
nonoverlapping half-open session intervals in the **same declared time origin**.
The reducer cannot detect mislabeled units or origin; consumers must record them.
`max_gap_ms` is required and positive. Session changes, gaps strictly greater
than the threshold and boolean `reset` markers start segments. Invalid rows fail,
never disappear silently. Reset transitions are never computed (including extreme
finite quotes). Price/size validation follows `best_quote_ofi`.

The frozen summary exposes `to_mapping()`: schema_version=1,
observed_snapshot_count, adjacent_pair_count, valid_increment_count, segment_count,
observed_pair_valid_fraction, ofi_sum, ofi_mean, ofi_std. Standard deviation is
population (ddof=0). No valid increments means null statistics, not zero; one
increment has zero standard deviation. Empty input has zero segments.

Values retain input size units. No normalization, weights, full-day coverage,
AM/PM inference or economic validity claims are provided. Observed-pair validity
is not session completeness: missing an entire afternoon may be invisible to it.
The caller owns source/implementation hashes, identity, unit evidence and actual
data publication/feature availability; creation time is not availability time.
This API neither writes assets nor imports a data provider. Synthetic tests do
not establish predictive returns or executable performance.
