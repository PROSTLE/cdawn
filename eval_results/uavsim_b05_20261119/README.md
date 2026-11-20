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


## Step 2: the switch-off flight on `e65d962`, checked by B05's worker (2026-11-19, Mac)

Container `meity_uav_challenge`, `switchoff/b05switch_flight.sh`, `--seed 1734979148`, 20 drones, `R_COMM` 50,
`T_MAX_BATTERY` 20 min, `R_SAFE` 20, `--inject inject_switchoff.jsonl` (switch off `ardupilot_iris_gimbal_16` at mission
time 700 s). Runner 08:07:41–14:40:22 UTC, ended on the schedule's own end (`all_home_after_line_end`, runner time
3062.3 s). Archive `../uavsim_runs/cdawn_20261119T080741Z.tar.gz`, **SHA-256
`a8eb51df871b868997a516513efcbb33f032d8648778687c2cd0d8da0fd26f94`** (the same on the machine and on the Mac). Folder
[`switchoff/flight_e65d962/`](switchoff/flight_e65d962/): the flight log, manifest, schedule, `bag_check.json`,
`pad_check.json`, `tracks.png`, `events.jsonl.gz`; B10's four tools run on the Mac from a worktree of `e65d962` with step 0's
commands (`EV=switchoff/flight_e65d962/events.jsonl.gz`, `M=…/b05switch_flight_20261119T080740Z_manifest.json`,
`P=../uavsim_conveyor2_20261118/b09_params_r50.yaml`); and pose-log scripts, each `python <x>.py <tools dir of e65d962>
<archive>`: `d16.py` (the switched-off drone), `fence.py` (B10 review's fence box), `stall.py` (moves during runner
stalls), `pair.py` (the apron overlap); `recovery.py <events.jsonl>` (metrics.py's 07 D121, fed as B06's console feeds it).

| Check (`uavsim`) | Result | File |
|---|---|---|
| H1 closest airborne pair | **24.38 m** (`gimbal_17` / `gimbal_18`, both link slots, pose time 796.8 s, just after the second runner stall) | `bag_check_flight.txt` |
| H2 longest sortie | **1162.01 s** of 1200; 36 sorties | `conveyor_check_flight.json` |
| H3 fence | every pose **≥ 23.54 m** inside (north 23.54, south 23.56, west 24.79, east 26.36) | `fence.txt` |
| H4 home | 19 of 19 on their pads within 0.07 m; `gimbal_16` on its spot (-296.0, -74.6), **0.03 m** off | `bag_check_flight.txt`, `d16.txt` |
| H5 landings | descent start → disarm median 27.52 s; **two over the 34.5 s tripwire: 66.27 s (`gimbal_3`, entry 4) and 56.87 s (`gimbal_4`, entry 5), both in runner stalls**; one take-off climbing while a neighbour 12 m away descended (`gimbal_2` / `gimbal_4`, mission time ≈ 817–826 s): closest 10.96 m with `gimbal_4` 0.51 m and `gimbal_2` 2.06 m above their ground, **never both more than 1 m up** | `apron_gap_flight.txt`, `pair.txt` |
| The switch-off | mission time 700.2 s (`disturbance`), judged lost at once (`switched_off`), route 0.9 s later (`switch_off_route`), on the ground 15.1 s after the switch-off (pose time 738.38 s), sortie 240.5 s; closest airborne neighbour after the switch-off 35.46 m (`gimbal_15`) | `d16.txt` |
| Spare bridge | none: `bridge_none` five times for entry 17 (slots 3, 4, 4, 4.74), as the twin dry run said (08 I35) | `events.jsonl.gz` |
| Route to the mast | **74.2 %** of airborne time (93.3 % undisturbed on `9907dca`); metrics.py connectivity 0.7311 | `bag_check_flight.txt`, `recovery.txt` |
| 07 D121 recovery | **never** before the line's end | `recovery.txt` |
| Sites, reports | 10 of 10 found; 9 of 10 reports inside 10 s, one in 130.6 s | `events.jsonl.gz` (`gcs_report`) |

Twin dry run beside it (`switchoff/twin_switchoff_3cd4cac.json`): landed out at mission time 715.6 s (`uavsim` 715.3 s),
sortie 245.4 s (240.5 s), connectivity 0.8086 (0.7311), 10 of 10 sites, closest pair 25.0 m (24.38 m), all home.
The first read in B05's Progress ("landed at mission time 738.2 s, sortie 267.8 s") took the runner's clock for mission
time: the drone was down at mission time 715.3 s.

**Found: the runner stalls 10–21 s after the switch-off.** No `state` or `topology` record for 21.1, 19.6, 11.1 and 10.2 s
of runner time (736.7–757.8, 770.2–789.9, 802.4–813.5, 825.9–836.1 s), each ending at or near a bridge search for the
lost drones (`bridge_none`). The search is the likely cause: in the twin, on the Mac with two batches flying, one `bridge.plan` call for this case takes 176–218 s of wall time and returns a route starting at 1252 s that the GCS then refuses (`switchoff/bridge_time.py`, `bridge_time.txt`); the twin's clock waits for it, `uavsim`'s does not. ArduPilot flew on: the line moved about
34 m in each of the last three (`stall.txt`), sweep-turn tracking worst 102 m (`gimbal_11`, mission time 809 s). Effects:
false loss alarms for `gimbal_0`, `1`, `2`, `19` (on their pads, silence 19.6–31.5 s), `gimbal_1`'s entry 21 missed
(`conveyor_turn_missed`), the safety layer acting 304 times (9 undisturbed), the two long landings and the apron overlap
above. No hard-constraint event by the airborne definition (`bag_check`), but the margin was the stall's, not the plan's.

## The combined flight on `9c1bffc`, checked by B05's worker (2026-11-20, Mac)

Container `meity_uav_challenge`, [`combined/b05comb_flight.sh`](combined/b05comb_flight.sh), `--seed 1734979148`, 20
drones, `R_COMM` 50, `T_MAX_BATTERY` 20 min, `R_SAFE` 20, `--inject` [`combined/inject_combined.jsonl`](combined/inject_combined.jsonl)
(mission time 460 s radio off for `gimbal_13`, a link drone on station; 630 s emergency at (0, 200); 700 s radio on;
850–1000 s bit-error rate 1e-3; 1250 s `T_MAX_BATTERY` 15 min). Started 16:23:35 UTC 2026-11-19, runner exit 00:32:10,
`ALL_DONE` 00:52:00 UTC 2026-11-20; ended on the schedule's own end (`all_home_after_line_end`, runner time 3061.4 s).
Archive `../uavsim_runs/cdawn_20261119T162335Z.tar.gz`, **SHA-256
`aa27dbc81ed88ae4903ab2cf258da067e43e3962903d5f026c0cd7bbe9224de2`** (the same on the machine and on the Mac).
Folder [`combined/flight_9c1bffc/`](combined/flight_9c1bffc/): the flight log, manifest, schedule, `bag_check.json`,
`pad_check.json`, `tracks.png`, `events.jsonl.gz`; B10's four tools run on the Mac from a worktree of `9c1bffc` with step
0's commands (`EV=combined/flight_9c1bffc/events.jsonl.gz`, `M=…/b05comb_flight_20261119T162335Z_manifest.json`,
`P=../uavsim_conveyor2_20261118/b09_params_r50.yaml`); [`combined/combined_checks.py`](combined/combined_checks.py)
`<tools dir of 9c1bffc> <archive> <events.jsonl.gz>` → `combined_checks.txt` (fence, the drop, land-outs, bridge, every
landing from pose, the radio-off drone, runner gaps); `recovery.txt` (step 2's `recovery.py`). Mission time = runner time
− 22.07 s; pose time = runner time − 0.11 s.

| Check (`uavsim`) | Result | File |
|---|---|---|
| H1 closest airborne pair | **24.94 m** (`gimbal_11` returning at 43 m / the spare `gimbal_19` descending at 59 m, pose time 1283.6 s, 11 s after the drop); next 24.96 m | `bag_check_flight.txt` |
| H2 sorties | longest **1070.5 s**; none over the 1200 s in force at take-off. Over the dropped 900 s: **5** (`gimbal_11`–`15`, 923–1070 s), each airborne 845–985 s at the drop: the same five drones the twin dry run judged tolerated (left < need at the drop, 05 W3.2, 07 D50) | `combined_checks.txt`, `conveyor_check_flight.json` |
| H3 fence | every pose inside; **west 9.29 m** (`gimbal_11` at x = −389.7, pose time 1281.2 s; 22.9–26.4 m on the other sides; west 24.79–24.88 m in the earlier flights) | `combined_checks.txt`, `split_check_flight.txt` |
| H4 home | 16 of 16 on their pads within 0.04 m; the 4 land-outs on their own spots within 0.019 m | `combined_checks.txt` |
| H5 landings | the 28 conveyor landings: by the tools, scheduled descent start → disarm 27.06–28.42 s for the 13 before the drop, none over 34.5 s (after the drop they compare with the schedule without it and give negative values); from pose, every one ≤ 24.4 s from leaving cruise height to the ground. **The spare's recalled landing, which the tools skip: from its scheduled descent (runner 1275.0 s) to disarm (1316.9 s) 41.9 s**, inside its own planned 49 s (`land_hold_s`, from 70 m), over the 34.5 s tripwire, which was set for the 45 m conveyor | `apron_gap_flight.txt`, `combined_checks.txt`, `events.jsonl.gz` |
| Radio off (`gimbal_13`) | judged lost 7.1 s after (mission 467.3 s, `chain_neighbours_lost_it`, silence 7.9 s), its turn handed to the spare; back at 700.2 s, recovered 0.3 s later. It kept flying while silent (moved 197.4 m at 20.2–20.3 m) | `events.jsonl.gz`, `combined_checks.txt` |
| Bridge (07 D144) | ordered and taken at mission 469.4 s (entry 14, spare `gimbal_19`), launched 766.0 s at 70 m, as planned (`t0` 788.0 runner) | `combined_checks.txt` |
| `T_MAX_BATTERY` drop (07 D175) | at mission 1250.1 s. **Recall: the spare and the GCS agree** (entry 14, kept, clear, pad descent, no spot); the spare on its pad 0.01 m off. **Land-outs: 4** (`gimbal_13`–`16`) on their own spots (−299, −100 / −125 / −150 / −175), **25.0 m apart**, final poses 24.99 m apart | `combined_checks.txt` |
| Runner gaps | no `state` record for **2.0 s and 2.64 s** at runner time 1272.2–1276.8 s (the drop); none over 3 s; nothing else over 1.25 s. `9c1bffc` predates 07 D178's `runner_slow_step` | `combined_checks.txt` |
| Route to the mast | 94.4 % of airborne time (bag_check); metrics.py connectivity 0.8264 | `bag_check_flight.txt`, `recovery.txt` |
| Sites, reports | **5 of 10 markers reported** (0, 1, 4, 8, 9); 0, 4 and 8 reported 100–187 s after detection, all three at radio-on (722.3 s): likely held behind the silent link drone. The other five (2, 3, 5, 6, 7) appear at 1383–1800 s, **after the drop**; the unwind leaves no line (`conveyor_tmax`: `n_line` 0), and no search pose came within 36 m of any of them | `events.jsonl.gz` (`gcs_report`), `split_check_flight.json` (`markers`) |

**Found: the drop stalls the runner, and a drone flying home overshoots its pad.** At the drop every drone replans the
unwind, its land-outs and the recall in one runner step. In the twin on the same case
(`../b05_stall_20261120/time_drop.py`) those agent steps sum to **13.9 s wall on `9c1bffc` and 14.0 s on `8815fa2`**
(07 D178 does not touch them; `time_drop_old.txt`, `time_drop_new.txt`). In `uavsim` that is the 2.0 + 2.64 s gap.
`gimbal_11` was flying home at about 10 m/s on a velocity setpoint. With no new command for the gap it passed its pad
(−362, 15) and kept going to x = −389.7, **29.6 m off its schedule** (the conveyor check's worst `home` tracking; 5.04 m in
step 0's undisturbed flight). The safety layer then held it off the descending spare from mission 1258.8 s (`split_check_flight.json`, acting list), at
24.79–28.81 m predicted closest approach. That one pass gives both H1's 24.94 m and H3's 9.29 m. **No hard
constraint was broken, but the margin came from the stall, not the plan.**

Also logged, not acted on: `battery_fault_detected` for 12 drones within 9 s of the drop (CUSUM 6.1–29.9). No battery
fault was injected; the CUSUM likely sees the limit change as a drain step. It changed no command.

Twin dry run beside it ([`combined/variants_9c1bffc.md`](combined/variants_9c1bffc.md), row `_r9c`; regenerated with
longest sortie, connectivity and sites in [`combined/variants_twin_20261120.md`](combined/variants_twin_20261120.md) by
[`combined/variants.py`](combined/variants.py)), twin seed 1, the twin's own site layout:

| | twin (`r9c`) | `uavsim` |
|---|---|---|
| Hard-constraint events | 0 | 0 (H1–H4 by the pose log; H5 by its tripwire: the spare's landing, above) |
| Closest pair | 25.0 m | 24.94 m |
| Longest sortie; over the dropped limit | 1082.4 s; 5 tolerated | 1070.5 s; 5 (the same drones) |
| Recall | pad descent, clear; spare = GCS | pad descent, clear; spare = GCS |
| Land-outs | 4: `uav_13`–`16` at (−299, −100 … −175), 25.0 m apart | 4: `gimbal_13`–`16` at the same spots, 25.0 m apart |
| Connectivity | 0.8284 | 0.8264 |
| Sites | 9 of 10 (its sites appear before the drop) | 5 of 10 (five appear after the drop) |
