# B09 — the conveyor's second flight in the organisers' simulator (2026-11-17)

Brief [B09](../../docs/briefs/B09_second_conveyor_flight_in_uavsim.md), plan step W2.8, decisions 07 D105, D108.
**Not a result for the report until a reviewer has re-run the pose-level checks on the archive.**
The scouting flight is a scouting flight (07 D108): nothing from it is a safety figure.

## Scouting flight (16 drones, `R_COMM` 100, `T_MAX_BATTERY` 20 min, `R_SAFE` 20)

**Flown:** commit `fbb6132` on the simulator machine (organisers' container, image digest in docs/10 §2,
Gazebo headless), 2026-11-17 07:46–12:32 UTC, nothing else flying on the machine. Scenario
`b03_fleet16_headless.yaml` (B03's: the organisers' reference scenario with `name`, `fleet.count: 16`,
`gazebo.headless: true`, `backends.ardupilot.extra_out: []`); our scenario `uavsim_forest_500` with
`--policy-mode conveyor`; [`b09_params.yaml`](b09_params.yaml). Launches stop at mission time 1500 s;
the run ends when every drone is home (`all_home_after_launch_cutoff` at mission time 2659.8 s).
Script: [`b09_scout.sh`](b09_scout.sh), detached in the container.

**Archive** (kept outside the repository, `../uavsim_runs/`): `cdawn_20261117T074647Z.tar.gz`,
SHA-256 `7e6155894bd6fbc886e78a1d05a7ebe178e53e0e23155b6a7680f51e13439a33` (same on both machines).

**The checks were run from a checkout of `fbb6132`** (plus `tools/uavsim_line_check.py` from `7f08087`):
the conveyor check rebuilds the schedule from the code, and `main` has moved since.

| File | What |
|---|---|
| `b09_scout16_…_schedule.txt` | The drone-free `--schedule-only` start on the machine: 13 slots (4 link), period 79.71 s, fill 69.86 s, take-off 19.0 s, roster of all 16 |
| `b09_scout16_manifest_….json`, `rebuild_manifest.py` | The run's manifest. The file in the container was overwritten by flight 1's `uavsim up` before it was copied, so it was **rebuilt** from flight 1's 8-drone manifest with the organisers' own formulas (pad order, yaw towards the ROI centre, flat-earth geo, ports +10 per instance). The rebuild is exact: it reproduces `manifest_sha256` `5d04699c…` in the run's `provenance` event (our loader's hash of the parsed JSON), with `created` 07:48:13 UTC, the second the script logged `up done`. The script checks its formulas against drones 0–7 first |
| `scout16/events.jsonl.gz` | Our runner's event log; `scout16/tracks.png` (`uavsim review`), `pad_check.json`, `bag_check.json` (as run on the machine) |
| `bag_check_scout16.txt`, `.json` | `python tools/uavsim_bag_check.py <archive> --r-safe 20 --t-max-s 1200 --r-comm 100 --gcs -365 0 10 --layers 20,45 --top 8` |
| `conveyor_check_scout16.txt`, `.json` | `python tools/uavsim_conveyor_check.py <archive> scout16/events.jsonl.gz --manifest b09_scout16_manifest_….json --params b09_params.yaml` |
| `line_check_scout16.txt`, `.json` | `python tools/uavsim_line_check.py <archive> scout16/events.jsonl.gz --manifest … --params b09_params.yaml --conveyor-json conveyor_check_scout16.json --launch-until 1500` |
| `line_check_b08.txt`, `.json` | The same line check on B08's archive, for the B08 column |
| `fly_twin.py`, `twin_fleet16_r100_tmax20_d{1500,2700}.json`, `.log` | The twin's flight of this case (seed 1; the twin has no launch cut-off, so it launches to the end) |

The table is in the brief's Progress note.

## Flight 1 and the parallel test

`b09_flight1.sh`: B08's case on `3348fde` (B02's take-off change, without B02's end rule `77e4ed2`, which
came later), started automatically after the scouting flight at 12:32 UTC. `b09_par1.sh`: the same case
in a second container on its own network, started 12:37 UTC, to see whether two flights at once keep
each one's real-time factor. `twin_flight1_fleet8_r100_tmax10_3348fde.json`: flight 1's twin dry run.

### Flight 1 files (flown 2026-11-17 12:32–13:53 UTC, commit `3348fde`)

Archive `cdawn_20261117T123259Z.tar.gz`, SHA-256 `3f99fabee73abdb228756d91f02afe59e6070267370d2c683afc55af90973abf`
(same on both machines). Checks run from a checkout of `3348fde`; `--t-max-s 600`, params
`../uavsim_conveyor_20261117/b08_params.yaml`, `--launch-until 1000`, otherwise the scouting flight's commands.

| File | What |
|---|---|
| `b09_flight1_…_schedule.txt` | The `--schedule-only` start: 5 slots (4 link), period 85.66 s, fill 69.17 s, take-off 25.64 s |
| `b09_flight1_manifest_….json` | The run's manifest, copied from the main container after the run (no other `up` had run there); reproduces `manifest_sha256` `f016d176…` in the provenance event |
| `flight1/` | Runner events (gzipped), `tracks.png`, `pad_check.json`, `bag_check.json` as run on the machine |
| `bag_check_flight1.*`, `conveyor_check_flight1.*`, `line_check_flight1.*` | The three checks |

The parallel copy (`b09_par1.sh`) froze at start-up twice (brief, Progress); nothing from it is kept here.
Flight 2's script `b09_flight2.sh` and twin dry run `twin_flight2_fleet16_r100_tmax20_main.json` are in
commit `9451622` (on `main` through the merge `ec6cdba`).

### Flight 2 files (flown 2026-11-17 14:28–19:39 UTC, commit `9451622`)

Archive `cdawn_20261117T142822Z.tar.gz`, SHA-256 `e975e5416b8680ef09e5cdbf604a1f36b0787ee408a867ebe9ac7c3480756416`
(same on both machines). Script `b09_flight2.sh` (no `--launch-until`: the run ends on the schedule's line end).
Checks run from a checkout of `9451622` with the tools' `Schedule.shifted` change; the scouting flight's
commands with `--launch-until 1875.5` for the line check (the line end, as a split point only).

| File | What |
|---|---|
| `b09_flight2_…_schedule.txt` | The `--schedule-only` start: 13 slots (4 link), period 79.46 s, fill 69.71 s, take-off 26.19 s |
| `b09_flight2_manifest_….json` | The run's manifest, kept by the script after `up`; reproduces `manifest_sha256` `a073f678…` |
| `flight2/` | Runner events (gzipped), `tracks.png`, `pad_check.json`, `bag_check.json` as run on the machine |
| `bag_check_flight2.*`, `conveyor_check_flight2.*`, `line_check_flight2.*` | The three checks |
