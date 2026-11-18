# B09 flight 3 — the conveyor at `R_COMM` 50 with the analyser's fleet, in the organisers' simulator (2026-11-18)

Brief [B09](../../docs/briefs/B09_second_conveyor_flight_in_uavsim.md), "What to fly" 4, plan step W2.8, decisions 07 D124,
D131 (B02's sixth review asked for the landing and take-off measurements). **Not a result for the report until a
reviewer has re-run the pose-level checks on the archive.**

**Flown:** commit `487ddea` (B02's F1, the analyser's apron rule D128, the 36.5 s landing budget D129, F2; the runner
gives the GCS the drones' schedule, F5 `bd717d5`) on the simulator machine, organisers' container, Gazebo headless,
2026-11-18 04:13:57–10:32:08 UTC (runner 04:17:23–10:13:17), nothing else flying there. Scenario
`b03_fleet20_headless.yaml` (B03's, 20 drones); our scenario `uavsim_forest_500`, `--policy-mode conveyor`,
[`b09_params_r50.yaml`](b09_params_r50.yaml) (`R_SAFE` 20, `R_COMM` 50, `T_MAX_BATTERY` 20 min); no `--launch-until`:
the run ended on the schedule's own end (`all_home_after_line_end`, mission time 3001.3 s). Script:
[`b09_flight3.sh`](b09_flight3.sh), detached in the container; it refuses to fly unless the drone-free schedule check
gives 16 slots and `fleet_needed` 20.

**Archive** (kept outside the repository, `../uavsim_runs/`): `cdawn_20261118T041357Z.tar.gz`, SHA-256
`fd1c7c812bf1ff17f15500c92431477f3e04955eb0a3bf27eefce748b23fb10a` (same on both machines).

**Checks run from a checkout of `487ddea`** plus the two tools changed for this flight (`tools/uavsim_apron_gap.py`,
new in `a7d5ae2`; `tools/uavsim_line_check.py` with the hop-place count of `d48cbc8`). `A` = the archive,
`EV` = `flight3/events.jsonl.gz`, `M` = the manifest, `P` = `b09_params_r50.yaml`.

| File | Command / what |
|---|---|
| `b09_flight3_…_schedule.txt` | The `--schedule-only` start on the machine: 16 slots (7 link), period 65.57 s, fill 23.63 s, take-off 27.34 s, fleet 20, landing budget 36.5 s |
| `b09_flight3_…_manifest.json` | The run's manifest, kept by the script after `up` |
| `flight3/` | Runner events (gzipped), `tracks.png` (`uavsim review`), `pad_check.json`, `bag_check.json` as run on the machine |
| `bag_check_flight3.*` | `python tools/uavsim_bag_check.py A --r-safe 20 --t-max-s 1200 --r-comm 50 --gcs -365 0 10 --layers 20,45 --top 8` |
| `conveyor_check_flight3.*` | `python tools/uavsim_conveyor_check.py A EV --manifest M --params P` |
| `line_check_flight3.*` | `python tools/uavsim_line_check.py A EV --manifest M --params P --conveyor-json conveyor_check_flight3.json --launch-until 1878.9` (the line end, `conveyor.line_end_s`, as a split point only) |
| `apron_gap_flight3.*` | `python tools/uavsim_apron_gap.py A EV --manifest M --params P --conveyor-json conveyor_check_flight3.json`: every landing, scheduled descent start → disarm against D129's 34.5 s; disarm → the next arming from another pad within 25 m; climbs overlapping a descent |
| `route_by_phase.py`, `route_by_phase_flight3.txt` | Airborne seconds with no route to the mast over the radio graph (1 Hz), by schedule phase and 300 s window |
| `pairs_by_window.py`, `pairs_by_window_flight3.txt` | Closest airborne pair during the fill (before 355.7 s, the first `topology` event with 16 airborne all connected) and with both drones within 40 m of the apron |
| `fly_twin.py`, `twin_flight3_fleet20_r50_tmax20_487ddea.json`, `twin_flight3.log` | The twin dry run on the same commit (seed 1, 3600 s) |

The table is in the brief's `## Result`.
