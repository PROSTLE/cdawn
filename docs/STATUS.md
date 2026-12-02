# STATUS — where the project stands

Last updated: **2026-12-02, 12:20 IST** · hand-in day: `b100` on the hand-in flight code passes. Before this: [STATUS of 2026-11-28](briefs/STATUS_history_20261128.md).

## The submission

| | |
|---|---|
| Submitted code | `9a820cc` (07 D272), or a later commit that changes only documents and evidence |
| Flight code | `28a8ae8`; its `cdawn/` and `scenarios/` are identical to `747332d`, the code of the twin evidence. `9a820cc` differs from it only in the console and the replay tool |
| Judged world | 1000 m × 1000 m forest, R_COMM 100 m (03 S69, S73) |
| Tests | 817 passed, 3 long optional ones skipped, 1 expected failure (known late-wave limit), 0 failed: `64674b5`, 06 §D 2026-12-02 |
| Report | `docs/report/` (one build: `docs/report/build.sh`) |
| How to run it | [RUN_IN_UAVSIM.md](RUN_IN_UAVSIM.md) |

## Results (1 km, R_COMM 100 m)

| | `uavsim` undisturbed, `b100` on the hand-in code (`28a8ae8`) | `uavsim` disturbed, `q3f` (`91f002d`) | Twin, 80 flights, 8 profiles (`747332d`) |
|---|---|---|---|
| Sites found | 9 of 10 | 9 of 10 | 10 of 10 in every flight |
| Image at the GCS within 10 s | 8 of 9 found (marker 7 from the outer search, 187.1 s) | 7 of 9 found | 7.2 ± 0.8 undisturbed, 6.5 ± 1.1 combined |
| Closest airborne pair (limit 20 m) | 24.94 m | 23.49 m | 22.38 m |
| Longest sortie (limit 1200 s) | 1161.4 s | 1161.4 s | 1174.6 s |
| Outside the geofence, collisions, flat batteries | 0 | 0 | 0 |
| Evidence | `eval_results/uavsim_b100_28a8ae8_20261202/` (first `b100` on `35b0e74`: `uavsim_b100_20261201/`, 9 of 9 within 10 s, 24.77 m) | `eval_results/uavsim_q3f_20261201/` | `eval_results/climbout_fix_20261201/gate34_747332d/` |

## Open

| What | State |
|---|---|
| `uavsim` `q3h` on `28a8ae8` | flying since 2 Dec 03:16 IST, lands about 12:00–14:00 IST ([FLIGHTS_PENDING](FLIGHTS_PENDING.md)) |
| `scripts/run_uavsim.sh` as one command on a `uavsim` machine | **not run yet**: dry run and a stand-in simulator only; each step was flown by hand |
| Repository link, tag, Docker digest, video link, team details | need the team ([SUBMISSION_PLAN](SUBMISSION_PLAN.md)) |

## Known limits

A site that appears just behind the line can be missed (marker 2 in both flights); some reports arrive after 10 s;
restoring the full line takes minutes. Fixed and reported: flight B's runner fault (1.04 m, re-flown as B2 at 23.14 m)
and Q4's meeting at R_SAFE 15 m (12.79 m, fix shown in the twin, not re-flown in `uavsim`).
