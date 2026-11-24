# B14 follow-ups after the review (2026-11-24): evidence

Twin and analyser only; nothing here is a `uavsim` result. Development Mac (macOS arm64).

| file | what it is |
|---|---|
| `batch_f1_f2.log`, `recompute10.py`, `recompute_f1_f2.txt` | F1 (R_COMM 50, seeds 6–10, records in `../b14_20261124/twin_29d5e8a/`) and F2 (widest sweep at R_COMM 100, `../b14_20261124/twin_wide_3c8aabf/`), flown on `3c8aabf`; tables recomputed from the raw logs with no project code (`recompute10.py`: the review's `recompute.py` with seeds up to `SEED_MAX`) |
| `start_cost.py`, `start_cost_before.txt` | F3: the start schedule's wall time as the `uavsim` runner called it, before the fix: the second build (after `t_start`) cost 214.98 s at R_COMM 50 |
| `start_profile.py`, `start_profile_r100.txt`, `start_profile_r50_warm.txt` | where the start design spends its time |
| `start_cache.py`, `start_cache.txt`, `start_cache_v2.txt` | F3 after the fix: cold and warm starts, same chain, timing and inputs (hash) |
| `batch_gap.log`, `recompute_gap.txt`, records `../b14_20261124/twin_gap_3c8aabf/` | the gapped-ray probe at R_COMM 100 that led to B14-2 |
| `start_choice_b14_2.txt` | the designer's choice with B14-2: gapped ray at R_COMM 100, R_COMM 50 unchanged (same hash) |
| `refly_c3989b1/` | three flights re-flown on `c3989b1` (B14-2 + F3 through the real designer): identical to the probe's and to `twin_29d5e8a`'s records |
