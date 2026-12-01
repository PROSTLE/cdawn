# Twin re-fly on 35b0e74 (fallback hand-in), 1 km, under fence_watch

> **FALLBACK ONLY: NOT THE HAND-IN CODE.** Do not quote any number here as the hand-in's. The hand-in is `main` at `28a8ae8` (drone code `747332d`); its numbers are in `../final_rerun_747332d_20261201/` and `../climbout_fix_20261201/`. Use this folder only if the hand-in falls back to `35b0e74`.

Twin only: our simulator on the Mac, not `uavsim`. Code `35b0e74`: `91f002d` plus the emergency dispatch, 07 D264. Each
record's `provenance.code_version` names it. This was the hand-in until 1 Dec 2026 evening. Main moved to `28a8ae8`
(drone code `747332d`, 07 D265 and D266) because of the two breaches below. This folder stays as the fallback's
evidence. The same sets on the new hand-in are in `../final_rerun_747332d_20261201/`.

Re-flies, on 35b0e74, the twin sets that were still on 81beeb5. Same seeds, settings and harnesses as
`../final_t3t5_20261130/` (T3) and `../final_extra_20261130/` (kept logs, packet loss, comms severity, BER jump).
1 km only, `mission.duration_s` 3500, every flight wrapped by `../geofence_20261130/fence_watch.py`, which judges every
pose against the organisers' geofence (03 S72). The kept logs are flown at R_COMM 100.

| set | flights | table |
|---|---|---|
| T3 settings sweep | 30 | `table_t3.md`: sweep, fence and side-by-side against 81beeb5 |
| kept logs, R_COMM 100: baseline, fail3, combined | 3 | `logs_check.md`; `post/` holds the plots, the `mission_log_check` output, the SHA-256 list of the logs and the excerpt of the combined flight's mission log. The full logs, 200 MB, are not committed |
| packet loss (`loss_20`), R_COMM 50 and 100, seeds 1-10 | 20 | `table_packet_loss.md` |
| comms severity, BER 1e-3 / 1e-2 / 1e-1, R_COMM 50, seeds 1-5 | 15 | `table_severity.md`, `severity.csv`, `severity.png` |
| BER jump and pulse at 1200 s, R_COMM 50 and 100, seeds 1-5 | 25 | `table_berjump.md` |
| all sets but T3 | 63 | `table_fence.md`, `table_vs_81beeb5.md` |

## Results

- **Two hard-constraint events, both in T3, both the climb-out fault fixed by 07 D265.**
  - The cell is R_COMM 100, R_SAFE 25: `rec_t3/conveyor_baseline_r100_s1_t3_rs25.json` (22.94 m) and `..._s3_t3_rs25.json`
    (24.33 m). Each is one separation violation between `uav_6` and `uav_18` at 136.4-136.6 s.
  - An outer-search drone crosses the pad row at 20 m just as the pad's line drone takes off. 0 drones were outside the fence.
- **Every other flight has 0 events and 0 drones outside the fence:** the other 25 T3 flights and all 63 flights of the
  other sets.
- **R_SAFE 35 at R_COMM 40 is refused at the start** (07 D238), 3 of 3. A refused twin never steps, so fence_watch writes no
  verdict for these flights.
- **The kept-log flights match the log-off flights.** All 3 have `metrics` and `schedule_flown` identical to the same
  flight with the log off. Each `mission_log_check` exits 0 with 10 of 10 reports.
- **The BER set's baselines match 91f002d.** All 10 have `metrics` identical, key for key, to 91f002d's flight.

Re-run: copy `harness/` back into a work folder that holds `code/`. `code/` is the `git archive 35b0e74` of `cdawn`,
`scenarios`, `tools` and `fence_watch.py`, plus a `COMMIT` file and duration 3500. Then run `bash run.sh 4`,
`bash postlogs.sh`, `python3 summarise_t3.py` and `python3 summarise.py` (the 3.13 Python with matplotlib).
