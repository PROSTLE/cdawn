# B05, 2026-11-19: the undisturbed flight on B04's step 2 gate code, and the two-flights-at-once retry

Brief [B05](../../docs/briefs/B05_conveyor_on_the_real_fleet.md); 07 D150. Started by the reviewer of B10, before B05's
worker. **Nothing here is checked yet**: B05 step 0 collects the archives and fills the table.

## The undisturbed flight (container `meity_uav_challenge`, host network)

| | |
|---|---|
| Started | 2026-11-18 19:00:34 UTC (2026-11-19 00:30 IST), `docker exec -d meity_uav_challenge bash -c "bash /workspace/test/b04check_flight.sh > /workspace/test/cdawn_runs/b04check_flight.log 2>&1"` |
| Script | [`b04check_flight.sh`](b04check_flight.sh): B10's `b10_flight.sh` with only the code folder, the seed and the output name changed (`diff` in 07 D150) |
| Code | `affc43e` (`main`), a `git archive` copied to `test/cdawn_affc43e` (`COMMIT` file). `git diff c98d04e affc43e -- cdawn/autonomy cdawn/comms cdawn/twin cdawn/eval cdawn/models scenarios` is empty: B04's step 2 gate code (07 D146) |
| Case | `b10_fleet19_headless.yaml` (19 drones), `b09_params_r50.yaml` (`R_COMM` 50, `T_MAX_BATTERY` 20, `R_SAFE` 20), `--policy-mode conveyor --duration 3600`, no `--launch-until` |
| Layout | **`--seed 911854670`**, new (drawn with `secrets.randbelow(2**31-1)` on the Mac, 2026-11-19); not B10's 836204161 |
| Schedule, checked before the launch | offline on the Mac from B10's manifest on `affc43e`: 15 slots, 7 link, split, 87.04 %, 4.8 m/s, period 69.47 s, `fleet_needed` 19, the same as B10's logged `conveyor_schedule`. The script checks it again on the machine before it flies |
| Run folder on the machine | `test/cdawn_runs/b04check_flight_20261118T190034Z/`, log `test/cdawn_runs/b04check_flight.log`; `uavsim up` finished 19:02:14 UTC |
| Estimate | about 6 wall hours (B10: 0.149 of real time) |

## The two-flights-at-once retry (07 D134; container `meity_par2`, bridge network)

How each container runs: [`docker_inspect.txt`](docker_inspect.txt) (home paths shortened to `~`).

- `meity_par2` is new. It was started from the saved image `cdawn/meity-uav-challenge:w1-20261116` with:
  `docker run -d --name meity_par2 --init --network bridge -w /workspace -v ~/pushpak/meity_par:/workspace -v ~/pushpak/meity_grand_challenge/test/cdawn_runs:/main_runs:ro -e GZ_PARTITION=cdawnpar -e GZ_IP=127.0.0.1 -e ROS_DOMAIN_ID=37 -e ROS_LOCALHOST_ONLY=1 cdawn/meity-uav-challenge:w1-20261116 sleep infinity`.
- `~/pushpak/meity_par` is its own copy of the organisers' repository (`d42d39e`), made on 2026-11-16. The 2026-11-17
  attempt (`meity_par1`) already used it. So the "own copy" of 07 D134 was not the difference; the discovery isolation is.
- `meity_par1` (2026-11-17, `theamanansari/meity-uav-challenge:latest`, bridge, no `--init`, about 30 dead processes) was
  stopped with `docker stop`, not removed.
- Watcher: [`par_watch.py`](par_watch.py), `docker exec -d meity_par2 bash -c "python3 /workspace/test/par_watch.py > /workspace/test/cdawn_runs/par_watch.log 2>&1"`,
  from 2026-11-18 19:07 UTC. Every minute it writes `~/pushpak/meity_par/test/cdawn_runs/par_watch.tsv`: wall time, the
  main flight's last runner time, the second flight's, the main flight's 15-minute rate and its lone rate. It writes
  `par_stop` on the stop rule.
- Chain: [`par2_side.sh`](par2_side.sh). It flies 1 drone (`w1_one_drone_headless.yaml`), then 4
  (`b03_fleet4_headless.yaml`), frontier mode, 240 s each. Then the real case: 19 drones, `affc43e`, `--seed 2014416983`
  (a second fresh layout). Each step runs only if the one before passed. Its start and result: below.

**Outcome (07 D151): failed, fly one at a time.** The chain started at 20:26:21 UTC (`docker exec -d meity_par2 bash -c "bash /workspace/test/par2_side.sh > /workspace/test/cdawn_runs/par2_side.log 2>&1"`) and stopped itself after the 1-drone step at 20:38:24.
- That step took off, flew 238 s and reported marker 1, and its runner exited 0. There was no start-up freeze.
- It logged one lockstep warning (`Drained n packets: 1`).
- The undisturbed flight's rate was 0.205 alone, 0.171 beside it (−16.6 %), and 0.203 alone again.

Files: `side_step_rate.txt` (per-minute rates and the three means) and `side_step_raw.txt` (the watcher's TSV, the chain log and the warning lines).

## Step 0, checked by B05's worker (2026-11-19, Mac)

Archive `../uavsim_runs/cdawn_20261118T190034Z.tar.gz`, **SHA-256 `bc5f04624c45747b423998084185a7d1106de3f82ca7a5b8056b4c3e31415ea6`**
(the same on the machine and on the Mac). The run ended on the schedule's own end (`all_home_after_line_end`, runner
time 3061.35 s); runner 19:03:32–00:45:43 UTC, `ALL_DONE` 01:04:13. Its `ground_truth.json` has `roi_seed` 911854670.

Folder [`flight_affc43e/`](flight_affc43e/): the flight log, the run's manifest, schedule, `bag_check.json`, `pad_check.json`,
`tracks.png` and `events.jsonl.gz` from the machine, then B10's tools run on the Mac from a worktree of `affc43e`
(`*.err`: the schedule rebuilt with `formation.design`). With `A` the archive, `EV=flight_affc43e/events.jsonl.gz`,
`M=flight_affc43e/b04check_flight_20261118T190034Z_manifest.json`, `P=../uavsim_conveyor2_20261118/b09_params_r50.yaml`:
- `python tools/uavsim_bag_check.py A --r-safe 20 --t-max-s 1200 --r-comm 50 --gcs -365 0 10 --layers 20,45 --top 8 --json bag_check_flight.json`
- `python tools/uavsim_conveyor_check.py A EV --manifest M --params P --json conveyor_check_flight.json`
- `python tools/uavsim_split_check.py A EV --manifest M --params P --conveyor-json conveyor_check_flight.json --markers 0,1,2,3,4,5,6,7,8,9 --json split_check_flight.json`
- `python tools/uavsim_apron_gap.py A EV --manifest M --params P --conveyor-json conveyor_check_flight.json --json apron_gap_flight.json`

Sites against the plan's reach (S17: ground truth read only after the run, here on the Mac):
- [`reach_gt.py`](reach_gt.py) (`reach.py`'s rule, markers from `ground_truth.json`): `flight_affc43e/reach_gt.txt` (this
  layout) and `reach_gt_b10layout.txt` (B10's). **9 of 10 inside on both**; the miss is a corner on the far side at the
  sweep's end each time (here marker 7, 75.4 m from the nearest search slot; B10's marker 6, 89.0 m).
- [`reach_layouts.py`](reach_layouts.py), **estimate**: 2000 layouts drawn with the organisers' own `place_rois`
  (pinned upstream clone `d42d39e`, imported read-only on the Mac; it first reproduces both flown layouts to 0.00 m):
  **mean 8.71 of 10 inside the plan's reach; 10 of 10 in 25.1 %, 9 in 36.8 %, 8 in 25.1 %, ≤ 7 in 13.0 %**
  (`flight_affc43e/reach_layouts.txt`). Spatial reach only; timing (a site appearing behind the line) is not modelled.

Results: the brief's Progress note, step 0.

## B05's undisturbed flight on B04's S7 gate (2026-11-19, container `meity_uav_challenge`)

| | |
|---|---|
| Started | 2026-11-19 01:22:40 UTC, `docker exec -d meity_uav_challenge bash -c "bash /workspace/test/b05undist_flight.sh > /workspace/test/cdawn_runs/b05undist_flight.log 2>&1"` |
| Script | [`b05undist_flight.sh`](b05undist_flight.sh): `b04check_flight.sh` with the code, scenario, seed and output name changed |
| Code | `9907dca` (`main`) = B04's S7 gate `770c7a0` plus one docstring (`git diff 770c7a0 9907dca -- cdawn` is one comment line); a `git archive` in `test/cdawn_9907dca` (`COMMIT` file) |
| Case | `b03_fleet20_headless.yaml` (**20 drones**: B10's case plus D144's spare), `b09_params_r50.yaml`, `--policy-mode conveyor --duration 3600` (07 D153) |
| Layout | **`--seed 1734979148`**, new (drawn with `secrets.randbelow(2**31-1)` on the Mac, 2026-11-19); step 2's switch-off flight reuses it |
| Schedule check on the machine | passed 01:25:58 UTC: 15 slots, 7 link, split, 87.04 %, `fleet_needed` 19, `design_wall_s` 1.449 |
| Estimate | about 6 wall hours |

## The owed undisturbed flight on `9907dca` (B04's S7 gate, fleet 20), checked by B05's worker (2026-11-19, Mac)

Archive `../uavsim_runs/cdawn_20261119T012240Z.tar.gz`, **SHA-256 `31d5635dd6bb9e7de6f01cc3f5dbdc8133c99171e9a88f64126a10573dc0c966`**
(the same on the machine and on the Mac). `--seed 1734979148`, 20 drones, `R_COMM` 50, `T_MAX_BATTERY` 20 min, `R_SAFE` 20.
Runner 01:25:58–07:40:18 UTC, ended on the schedule's own end (`all_home_after_line_end`, runner time 3062.4 s). Folder
[`flight_9907dca/`](flight_9907dca/): the flight log, manifest, schedule, `bag_check.json`, `pad_check.json` and
`events.jsonl.gz` from the machine, then B10's four tools run on the Mac from a worktree of `9907dca`, with the commands of
step 0 (`EV=flight_9907dca/events.jsonl.gz`, `M=flight_9907dca/b05undist_flight_20261119T012240Z_manifest.json`).

## Silent-failure probe (B05 step 3's first question), 2026-11-19

`silent/`: `kill_sitl.py`, `b05probe_flight.sh`, and `probe/` (flight log, the killer's log, `events.jsonl.gz`). Code
`2b382ac`, 4 drones, frontier mode, `b08_params`, `--seed 20261119`. Archive `../uavsim_runs/cdawn_20261119T080133Z.tar.gz`,
**SHA-256 `ab64af458bcffec979f0a998f5906ae00a80b119e63da0cfde1a9173706f3287`**. `ardupilot_iris_gimbal_1` (airborne,
69.6 m, relay task) killed at runner time 150.006 s: the whole world stopped (03 S67).

