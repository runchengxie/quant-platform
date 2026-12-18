# Promotion comparison evidence

A promotion comparison requires nonempty materialized `config.used.yml` mappings for both baseline and candidate. Missing, empty or non-mapping artifacts are reported as `baseline_config_missing` or `candidate_config_missing` in `comparability_mismatches`, and the record is non-comparable, even when both artifacts are absent or no comparison keys are selected.

Selected comparison keys still determine semantic parity. Symmetric absence or null values remain allowed because defaults contain optional settings. A nonempty configuration alone does not prove complete provenance: callers must select identity keys and materialize their resolved configuration. This check does not verify artifact hashes, impose strategy promotion policy, or authorize live trading. Human promotion approval remains separate.
