# The 1 km queue in `uavsim` (07 D245): Q0 and Q2 flown, Q1 flying (2026-11-27)

Rows of [`docs/FLIGHTS_PENDING.md`](../../docs/FLIGHTS_PENDING.md). Chain `q_chain.sh` on the simulator machine (Q0, then Q2
60 s after it), started detached in the organisers' container at 2026-11-27 02:17:53 UTC on `main` `352382e`, script
`../flights_1km_20261127/q_flight.sh`, the organisers' image of 2026-11-24, `b14_fleet24_1km_headless.yaml`, fleet 24,
`--seed 1734979148`, team `hackatoons`. Archives are kept outside the repository (`../uavsim_runs/`).

## Q0: R_COMM 40, no line (07 D238) — flown, passes its checks except the mission log check

`params_r40.yaml` (R_COMM 40, R_SAFE 20, T_MAX 20 min). Script 02:17:53 → `ALL_DONE` 02:27:03 UTC (9 min 10 s wall).

| Check | `uavsim` | File |
|---|---|---|
| runner ends cleanly with the console's flag | `mission_not_possible` at 0.0 s: "no conveyor line fits at R_COMM 40 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: two drones come within 17.6 m, below R_SAFE + buffer)", the twin's sentence (`../w92_params_1km_20261126/` step 2); `mission_end` why `mission_not_possible`; runner exit 0; no traceback | `events.jsonl`, `q0_flight.log` |
| 0 take-offs | 0 `pilot_takeoff`; every drone airborne 0.0 s in 0 sorties (`uavsim_bag_check.py`, exit 0, no airborne pair) | `bag_check.json` |
| every drone on its pad | 24 of 24 `ON PAD`, offset 0.00 m (`uavsim_pad_check.py --events`, pass) | `pad_check.json` |
| mission log (row L) | **`mission_log_check.py` exit 1, 3 problems**: the log holds one `mission` record (`abort`, note `mission_not_possible`, sim time 0.0) and no `start`; the checker wants a start record first and both a start and an end | `mission_log/mission.jsonl` |

Archive `hackatoons_20261127T021753Z.tar.gz`, SHA-256 `0088e6092b27464bd220411b10cbb8b856345fb705b2f8ebbf525286d113e41a`
(the same on the machine and on the Mac).

**Open (mission log):** on a refused start either the writer should also log a `start` record before its `abort`, or the
checker should accept an `abort`-only log; which one the organisers' `LOGGING.md` (03 S71) asks for is not checked here.

## Q2: live T_MAX drop 20 → 10 min at 300 s, rise to 20 at 900 s refused — flown, passes

`params_r50.yaml` (R_COMM 50, R_SAFE 20, T_MAX 20 min), `inject_q2_tmax.jsonl`, code `352382e` (before 07 D246 / D247,
which Q2 does not exercise). Script 02:28:03 → `ALL_DONE` 12:36:17 UTC (**10 h 08 min wall**); `uavsim up` done 02:31:18;
schedule check passed 02:39:12 (`n_slots` 14, `fleet_needed` 18, `covered_fraction` 0.5018, as the twin); runner 02:39:12 →
12:16:26, exit 0, `t_start` 50.846 s, mission end 2626.28 s `all_home_after_line_end` (RTF 0.076). Archive
`hackatoons_20261127T022804Z.tar.gz`, SHA-256 `e9b937eb84c7b3144f4b9ebd7e39c8865d62199aebecfaea70ecec753e5697dd` (the
same on the machine and on the Mac). Evidence `q2/`: `events.jsonl.gz`, `checks.txt`
(`../uavsim_b14_20261124/b14_checks.py`), `fence_margin.txt`, `bag_check.json`, `pad_check.json`, `tracks.png`,
`q2_flight.log`, the manifest and the schedule. Mission times = runner time − `t_start`.

| Check (FLIGHTS_PENDING Q2) | `uavsim` | twin (`../flights_1km_20261127/twin/twin_q2_tmax.json`) |
|---|---|---|
| drop applied | `disturbance` `param` T_MAX_BATTERY 10 at mission 300.01 s | 300.2 s |
| `conveyor_tmax_gcs` `t_max_unwind` | 300.01 s, `t_max_s` 600, effect step 14 | 300.2 s |
| hand-overs right after | 2 `turn_handover` at 301.26 s (`gimbal_9`'s steps 10 and 21 to `gimbal_13`, `gimbal_14`) | 2, at 302.8 s |
| `conveyor_land_out_planned` | 2 at 300.01 s: `gimbal_9` (entry 10, spot (−549, 50)), `gimbal_12` (entry 13, spot (−567.5, 0)) | 2 |
| GCS `plan_status` `line` moves to the 10-minute successor | 832.51 s (line 76.884 → 1003.297) | 837.0 s |
| `excursion_launch` after the drop | 7 (836.3–1068.2 s; 11 in the flight) | 11 in the flight |
| rise to 20 min at 900 s | `disturbance` at 900.04 s, `conveyor_tmax_kept` `t_max_s` 1200, `built_for` 600 (07 D244) | 900.2 s |
| **no sortie over 600 s, whole flight** (`uavsim_bag_check.py --t-max-s 600`, exit 0) | **longest 561.8 s** (`gimbal_14`; pose log); 570.13 s by the runner's `sortie_end` | 574.4 s |
| no pair below R_SAFE 20 | **closest airborne pair 25.00 m** (`gimbal_5` / `gimbal_14`, sim 2293.5 s) | 25.01 m |
| fence | closest pose 28.15 m inside the twin's fence box (`gimbal_18`, sim 1173.3 s) | — |
| pads and spots (`uavsim_pad_check.py --events`, H4) | **pass**: 12 on their pads, 12 on their planned spots, 0 failed | — |
| runner gaps after the drop | largest `state` gap 1.16 s (mission 874.17 s) ≤ 1.5 s | — |
| faults | 0 `battery_fault_detected`, 0 `drone_lost_detected`, 0 `runner_error`; 13 slow GCS steps, worst 8.47 s wall at mission 874.17 s | 0 hard-constraint events |
| line take-offs | 35 (15 drones) | 35 |
| sites | 4 (markers 8, 0, 4, 1), 0 inside 10 s; latencies 167.5 / 239.9 / 201.0 / 173.8 s | 4, 0 inside 10 s; 164.6 / 139.4 / 201.4 / 173.8 s |
| mission log (row L) | `mission_log_check.py` OK, exit 0: `start` and `end` records, 4 reports with their images | — |

The landing windows (H5, `tools/uavsim_apron_gap.py`) and the route to the mast were not computed for this flight.
Between about mission 600 s and 960 s no line drone is airborne: the 20-minute line unwinds and the 10-minute successor
starts at 832.5 s, as in the twin; all four sites were reported after the successor flew (from 1205.7 s).

**Mission log, two notes for row L (open):** the start record's `clock` is `ardupilot_time_boot_ms` and no later record
carries a clock: the runner opens the log with that clock (`runner.py` `MissionLog(..., clock="ardupilot_time_boot_ms")`)
and `MissionLog.clock_sample` switches to `camera_header_stamp` only for records written after the first camera frame;
row L expected `camera_header_stamp` in the start record. The start note names the code as `cdawn-0.1.0-nogit` (the
tree on the machine has no `.git`; its `COMMIT` file says `352382e`). The full `mission_log/` (56 MB `mission.jsonl`,
the 5 report frames and their `_marked.png`) stays on the machine beside the run (`/workspace/test/cdawn_runs/
q2_20261127T022803Z/mission_log/`), not in the repository.

## Q1: comms outage 600–690 s, bit-error rate 1e-3 900–1100 s, new region (−300, −300) at 1300 s — flying

`params_r50.yaml`, `inject_q1_all.jsonl`, code `d7b3d0d` (07 D246 + D247 merged; the tree copied with `git archive`, its
`COMMIT` file says `d7b3d0d`). Started detached 16:43:34 UTC (`q_flight.sh q1 params_r50.yaml inject_q1_all.jsonl 14 18
0.5018 4200 20 1200`); `uavsim up` done 16:46:49; schedule check passed 16:50:10 (`n_slots` 14, `fleet_needed` 18,
`covered_fraction` 0.5018, as the twin); runner `t_start` 34.744 s (flight A's 38.742 s, on which the twin dry run placed
the markers: they appear 4.0 s later in mission time here); `inject_schedule` holds the five commands; first line
take-off at mission 0.2 s. Expected `ALL_DONE` about 02:50–03:30 UTC on 28 Nov (estimate from Q2's 10 h 08 min).

## M1: the B15 merge, undisturbed R_COMM 50 (07 D248) — queued after Q1

`m1_wait.sh`, started detached in the container 2026-11-27 22:25:35 UTC, waits for `ALL_DONE` in Q1's log, then 60 s,
then runs `q_flight.sh m1 params_r50.yaml - 14 18 0.5018 4200 20 1200` with `CODE=/workspace/test/cdawn_m1`: the tree of
`main` `477d5e4` (the commit that adds row M1; code as `379bbb0`), copied with `git archive`, `COMMIT` file `477d5e4`.
`q_flight.sh` is the same at `d7b3d0d` and `477d5e4`; its schedule check stops the flight unless the line is 14 slots,
fleet 18, 0.5018 of the area.
