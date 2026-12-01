# Twin re-fly on 747332d (the hand-in), 1 km, under fence_watch

> **HAND-IN EVIDENCE.** Drone code `747332d` = `main` from `28a8ae8` (merge of the climb-out and bridge fixes, 07 D265
> and D266). Later main commits up to `12be4c8` change only the uavsim console (`cdawn/server/`, 07 D267 and D268), not the
> drones. Quote the report's T3 and §7 twin numbers from this folder. `../final_rerun_35b0e74_20261201/` is the
> **fallback only** and must not be quoted as the hand-in.

Twin only: our simulator on the Mac, not `uavsim`. Each record's `provenance.code_version` is `747332d…`.

Same seeds, settings and harnesses as `../final_rerun_35b0e74_20261201/` (itself from `../final_t3t5_20261130/` and
`../final_extra_20261130/`). 1 km only, `mission.duration_s` 3500, every flight wrapped by
`../geofence_20261130/fence_watch.py`, which judges every pose against the organisers' geofence (03 S72). The kept logs
are flown at R_COMM 100. The default-setting baselines come from the fix session's 160-flight batch on 747332d,
`../climbout_fix_20261201/gate34_747332d/rec_1km/`.

| set | flights | table |
|---|---|---|
| T3 settings sweep | 30 | `table_t3.md`: sweep, fence and side-by-side against 35b0e74 |
| kept logs, R_COMM 100: baseline, fail3, combined | 3 | `logs_check.md`; `post/` holds the plots, the `mission_log_check` output, the SHA-256 list of the logs and the excerpt of the combined flight's mission log. The full logs, 202 MB, are not committed |
| packet loss (`loss_20`), R_COMM 50 and 100, seeds 1-10 | 20 | `table_packet_loss.md` |
| comms severity, BER 1e-3 / 1e-2 / 1e-1, R_COMM 50, seeds 1-5 | 15 | `table_severity.md`, `severity.csv`, `severity.png` |
| BER jump and pulse at 1200 s, R_COMM 50 and 100, seeds 1-5 | 25 | `table_berjump.md` |
| all sets but T3 | 63 | `table_fence.md`, `table_vs_35b0e74.md` |
| b100 layout dry run, R_COMM 100, 3500 s, 747332d and 35b0e74 | 2 | `b100_dryrun/` (twin rehearsal of the uavsim hand-in flight) |

## Results

- **0 hard-constraint events and 0 drones outside the fence in all 93 flights.**
  - 27 T3 flights fly; the 3 at R_COMM 40, R_SAFE 35 are refused at the start by design (07 D238), so they never step and
    get no fence verdict.
  - The R_SAFE 25 cell at R_COMM 100, which broke twice on 35b0e74 (22.94 m, 24.33 m), now has a closest pair of 29.98 m.
- **Logging changes nothing:** the 3 kept-log flights match the same flights with the log off, key for key
  (metrics and `schedule_flown`). The 10 BER-jump baselines also match. `mission_log_check` passes each log with 10 of 10
  reports.
- **Against 35b0e74, the 63 non-T3 flights (`table_vs_35b0e74.md`):**
  - Sites found are equal in every set, or higher (BER jump at R_COMM 50: 3.6 → 4.8).
  - The closest pair is wider in every set: 25.00 m at R_COMM 100, up from 22.26 m.
  - The route to the mast is higher at R_COMM 100 (0.755 → 0.784). It is slightly lower at R_COMM 50 under BER 1e-2,
    jump and pulse (by 0.012 to 0.030).
  - Inside 10 s is equal at R_COMM 50 and 0.2–0.6 lower per flight at R_COMM 100. This is the known cost of the fix:
    the early outer-search wave finds sites out of radio range and reports them by store-and-forward. The fix session
    traced it (`../climbout_fix_20261201/README.md`).
- **Against 35b0e74, T3 (`table_t3.md`, last section):**
  - Sites found are lower in two cells: R_COMM 75 (10.00 → 8.67) and R_COMM 100 with T_MAX 10 (8.00 → 7.67). Every
    other cell is equal.
  - The closest pair is narrower in one cell, R_SAFE 15 at R_COMM 50 (20.00 → 19.18 m, still 4.18 m above R_SAFE). It
    is wider or equal everywhere else.

## Reproduce

`harness/` holds the job list runner (`run.sh`, `job.sh`), the flight scripts (`h1km/`, `t3/`, `extra/`), `check.py`
and `postlogs.sh`. They were run from a `git archive 747332d` copy with `forest_1km.yaml` set to 3500 s. The tables come
from `summarise_t3.py` and `summarise.py` (Python with matplotlib), run in this folder. `run.out` is the batch log.
