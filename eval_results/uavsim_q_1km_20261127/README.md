# The 1 km queue in `uavsim` (07 D245): Q0, Q2, Q1 and M1 flown (2026-11-27 / 28)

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

## Q1: comms outage 600–690 s, bit-error rate 1e-3 900–1100 s, new region (−300, −300) at 1300 s — flown, passes

`params_r50.yaml`, `inject_q1_all.jsonl`, code `d7b3d0d` (07 D246 + D247 merged; the tree copied with `git archive`, its
`COMMIT` file says `d7b3d0d`). Script 16:43:34 → `ALL_DONE` 02:58:36 UTC on 28 Nov (**10 h 15 min wall**); `uavsim up`
done 16:46:49; schedule check passed 16:50:10 (`n_slots` 14, `fleet_needed` 18, `covered_fraction` 0.5018, as the twin);
runner 16:50:10 → 02:29:27, exit 0, `t_start` 34.744 s, mission end 3199.4 s `all_home_after_line_end` (RTF about 0.09).
`t_start` is 4.0 s below flight A's 38.742 s, on which the twin dry run placed the markers, so markers appear 4.0 s later
in mission time here. Archive `hackatoons_20261127T164335Z.tar.gz`, SHA-256
`45276eec4d40dd137fcafe4ae062a2046f89dab053dfb367cab247c360769312` (the same on the machine and on the Mac). Evidence `q1/`,
the same files as `q2/`.

| Check (FLIGHTS_PENDING Q1) | `uavsim` | twin (`../flights_1km_20261127/twin/twin_q1_all.json`, on `4f860a0`, before D246 / D247, unless named) |
|---|---|---|
| inject read | `inject_schedule` with the five commands at mission 0.0 s | — |
| outage | `disturbance` `gcs_outage` 600.05 s, `gcs_restored` 690.05 s, `gcs_resumed` `down_s` 90.2 | 600–690 s |
| **no drone judged lost after the outage (07 D246)** | **0 `drone_lost_detected`** in the whole flight | 4 `silent_on_pad` at 690.2 s (0 on the D246 branch) |
| BER window | `disturbance` `param` `ber` 0.001 at 900.10 s, 0.0 at 1100.10 s; report of marker 1 at 903.88 s inside it, latency 0.03 s | — |
| new region | `emergency_task` (−300, −300) at 1300.19 s; `sweep_turn` false, `waiting_for` `outer_search_route` | false at 1300 s |
| **the turn goes out once the outer search allows it (07 D247)** | **`sweep_turn` true at 1313.10 s**, waited 12.9 s, `over_s` 70.0 → `over_turned_s` 50.5 | false at 1300 / 1308 / 1322 s; true at 1312.2 s on the D247 branch |
| no line drone misses the turn | 0 `conveyor_turn_missed`, 0 `conveyor_turn_withheld` | — |
| no sortie over 1200 s (`uavsim_bag_check.py --t-max-s 1200`, exit 0) | **longest 1161.6 s** (`gimbal_16`; pose log); 1170.97 s by the runner's `sortie_end` | 1174.6 s |
| no pair below R_SAFE 20 | **closest airborne pair 24.92 m** (`gimbal_1` / `gimbal_16`, sim 593.9 s, over the apron, 24.9 m apart in height) | 25.0 m |
| fence | closest pose 28.22 m inside the twin's fence box (`gimbal_23`, sim 943.4 s) | — |
| pads and spots (`uavsim_pad_check.py --events`, H4) | **pass**: 19 on their pads, 5 on their planned spots, 0 failed | — |
| runner gaps | largest `state` gap 1.11 s (mission 1220.94 s) ≤ 1.5 s | — |
| faults | 0 `battery_fault_detected`, 0 `runner_error`, 0 `bridge_ordered`; 16 slow GCS steps, worst 3.78 s wall at mission 856.7 s | 0 hard-constraint events |
| line take-offs / outer launches | 37 (18 drones) / 7 | 37 / 7 |
| sites | **6** (markers 4, 8, 1, 0, 2, 3), **5 inside 10 s**; marker 0 reported at 1141.97 s, latency 144.6 s | **7, 6 inside 10 s** (marker 0 latency 349.8 s; marker 5 at 2156.8 s, 0.23 s) |
| mission log (row L) | `mission_log_check.py` OK, exit 0: `start` and `end` records, 6 reports with their images | — |

The one difference from the twin is marker 5 (`site_5`, signal fire at (45, −330)): the twin reported it at mission
2156.8 s; in `uavsim` no drone detected it (18 detections, none of marker 5). Why was not traced (n = 1, the twin has no
camera). The landing windows (H5, `tools/uavsim_apron_gap.py`) and the route to the mast were not computed. The mission
log notes of Q2 (clock `ardupilot_time_boot_ms`, code name `cdawn-0.1.0-nogit`) hold here too; `mission_log/` stays on
the machine (`/workspace/test/cdawn_runs/q1_20261127T164334Z/mission_log/`).

## M1: the B15 merge, undisturbed R_COMM 50 (07 D248) — flown, passes every hard-constraint check

`m1_wait.sh`, started detached in the container 2026-11-27 22:25:35 UTC, waits for `ALL_DONE` in Q1's log, then 60 s,
then runs `q_flight.sh m1 params_r50.yaml - 14 18 0.5018 4200 20 1200` with `CODE=/workspace/test/cdawn_m1`: the tree of
`main` `477d5e4` (the commit that adds row M1; code as `379bbb0`), copied with `git archive`, `COMMIT` file `477d5e4`.
`q_flight.sh` is the same at `d7b3d0d` and `477d5e4`; its schedule check stops the flight unless the line is 14 slots,
fleet 18, 0.5018 of the area.

`m1_wait.log`: Q1's `ALL_DONE` seen 02:58:36 UTC on 28 Nov, M1 started 02:59:36 (`cdawn_runs/m1_20261128T025936Z`);
`uavsim up` done 03:02:50; its schedule check passed 03:10:44 (14 slots, fleet 18, 0.5018). Runner 03:10:44 → 12:50:55,
exit 0, `t_start` 50.832 s, mission end 3199.28 s `all_home_after_line_end`; `ALL_DONE` 13:21:40 UTC (**10 h 22 min wall**).
Archive `hackatoons_20261128T025936Z.tar.gz`, SHA-256
`dcbf5e636f019a5b298e8954f07d7c81217596c0f0dbca656139d8bf88f6f7c6` (the same on the machine and on the Mac). Evidence `m1/`:
the files of `q1/` plus `conveyor_check.*` and `apron_gap.*` (`tools/uavsim_conveyor_check.py`, `tools/uavsim_apron_gap.py`
with `../flights_1km_20261127/params/params_r50.yaml` and the run's manifest) and `excursion_check.txt` (every outer-search
launch against the order its drone took, and each outer-search landing against its piece's planned `t_land`). The check
tools are unchanged between `477d5e4` and the commit that adds this section (only `cdawn/server` and `cdawn/twin` moved).

| Check (FLIGHTS_PENDING M1: every hard-constraint check) | `uavsim` | twin (`../b15_merge_20261128/q_merged_379bbb0/twin_q1_none.json`, code `379bbb0`) |
|---|---|---|
| no pair below R_SAFE 20 (`uavsim_bag_check.py --r-safe 20`, exit 0) | **closest airborne pair 24.94 m** (`gimbal_1` / `gimbal_16`, sim 610.1 s, over the apron, 24.9 m apart in height) | 25.0 m |
| no sortie over 1200 s (`--t-max-s 1200`) | **longest 1161.5 s** (pose log); 1171.05 s by the runner's `sortie_end` | 1174.6 s |
| pads and spots (`uavsim_pad_check.py --events`, H4) | **pass**: 21 on their pads, 3 on their planned spots, 0 failed | — |
| fence | **closest pose 28.12 m inside** the twin's fence box (`gimbal_20`, sim 818.3 s) | — |
| landings (H5, 07 D180: line landings ≤ 34.5 s from the scheduled descent start to the disarm, bridge landings ≤ their hold − 2 s) | **37 line landings 27.01–27.99 s**, 0 bridge landings. The tool's FAIL line is its own pairing: it reads `gimbal_1`'s outer-search landing (piece 4, disarm mission 2623.69 s) as a second landing of its last line entry 20, so 718.67 s; its one "overlap" is `gimbal_0`'s take-off at mission 2019.4 s while `gimbal_1` sat disarmed on the pad 6 m away (on the ground from 1932.6 s to its launch at 2090.4 s) | 0 hard-constraint events |
| outer-search landings (no H5 rule covers them; `excursion_check.txt`) | 6 on their own pads, disarm 21.1–22.0 s before the piece's planned `t_land`; **3 on their reserve spots, disarm 2.60–3.14 s after it** (for a spot `t_land` is the modelled touchdown with no margin, `residual.py` `land_hold_s = descent_s`; each spot was that piece's own, 109–149 m from its own pad) | — |
| `excursion_launch` with a reserve spot in each piece's order | **9 of 9** (pieces 10000–10003 and 0–4) | 9 launches |
| mission log (row L) | `mission_log_check.py` OK, exit 0: `start` and `end` records, 10 reports with their images | — |
| runner gaps, faults | largest `state` gap 1.09 s ≤ 1.5 s; 0 `drone_lost_detected`, 0 `battery_fault_detected`, 0 `runner_error`, 0 `bridge_ordered`; 2 slow GCS steps, worst 2.73 s wall at mission 0.21 s | 0 hard-constraint events |
| line take-offs / outer launches | 37 (18 drones) / 9 | 37 / 9 |
| sites | **10** (markers 4, 8, 0, 1, 3, 2, 9, 5, 6, 7), **6 inside 10 s**; late: marker 0 257.0 s, 9 323.8 s, 6 720.3 s, 7 743.0 s | 10, 6 inside 10 s |

**Verdict (07 D248): every hard-constraint check passes, so B15 stays on `main` and Q7 flies on it.** Two things this flight
shows that no gate covered: the three reserve-spot landings came down about 3 s after their modelled touchdown (no rule
sets a window for a spot nobody else uses), and markers 6 and 7, detected by outer-search drones at mission 1549–1550 s,
reached the GCS 720–743 s later, as the twin's late outer-search images (07 D248). The route to the mast was not computed.
The mission log notes of Q2 (clock `ardupilot_time_boot_ms`, code name `cdawn-0.1.0-nogit`) hold here too; `mission_log/`
stays on the machine (`/workspace/test/cdawn_runs/m1_20261128T025936Z/mission_log/`).
