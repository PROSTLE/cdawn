# Mission log merged into `main` (07 D241) — twin merge check

The mission log (branch `mission-log`, numbered D229 / S70 there) was merged with `main` `3fb3d48` (B14's pivot
line, 07 D235). The merge conflicts were in docs only, plus one line in `cdawn/backends/uavsim/link.py`, where both
sides added an attribute (both kept). macOS arm64, `.venv`. Twin only: no `uavsim` flight (docs/FLIGHTS_PENDING.md
row L).

## The log changes nothing the swarm does on the merged tree

`fly_merge.sh` flies `eval_results/km1000_20261123/fly.py` (1 km, fleet 24, varied take-offs, seed 1) four times with
the log off (the batch default) and twice with the twin's log switched on
(`eval_results/mission_log_20261124/identity/fly_mlog.py`). `compare.py` checks each record against `main`'s own
merge-check record of the same flight (`eval_results/b14_merge_20261126/records/`, code `c120f9e`; `main`'s later
commits `ef7f680` and `3fb3d48` touch only the console).

| flight | log | metrics, schedule flown, conveyor schedule vs `main` | sites found | collisions / separation violations | closest pair (m) |
|---|---|---|---|---|---|
| `conveyor_baseline_r50_s1` | off, on | identical | 8 of 10 | 0 / 0 | 25.00 |
| `conveyor_baseline_r100_s1` | off | identical | 10 of 10 | 0 / 0 | 23.55 |
| `conveyor_fail1_r50_s1` | off | identical | 8 of 10 | 0 / 0 | 25.00 |
| `conveyor_fail1_r100_s1` | off, on | identical | 10 of 10 | 0 / 0 | 23.55 |

Both log-on flights wrote `mission_log/`, and `tools/mission_log_check.py` prints OK on each. Relayed reports name
their relay chain, for example marker 6 at 1863.4 s via 11 drones on the R_COMM 50 pivot line. The raw logs are under
`runs/km1000/` and are not kept. The on and off flights of the same tag share a log folder, so only the in-memory
records are compared.

## Tests

`verify.txt`: ledger citations, the hardcode and fair-play audits, and upstream drift all pass. The whole `pytest` run
gives 683 passed and 1 skipped. It was run without `verify_all`'s 30 min limit, which it exceeds on the Mac.
