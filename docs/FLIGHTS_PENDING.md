# FLIGHTS PENDING: the `uavsim` flight queue (1 km forest only)

The one list of behaviours that are built and twin-tested but **not yet flown in `uavsim`**, in the order to fly them.
Separation and timing are proven only in `uavsim` (CLAUDE.md §3 rule 1), so anything that moves drones in a new way
belongs here until a flight shows it. Any session may add a row. **Only the scored world, the 1000 m × 1000 m forest
(03 S68, S69, C13), is planned here**: no 500 m rows, checks or tables.

Last updated: **2026-11-27** (07 D245): rewritten for 1 km only; rows 0, 1–5 retired (table at the end, evidence kept),
rows 6–8 kept as Q4, Q2, Q5; new rows Q0–Q8 with twin dry runs of their exact inject files
(`eval_results/flights_1km_20261127/`, every number there the twin's, code `4f860a0`). Before that: 2026-11-27 row 0c flown (panel switch-off,
two flights), 2026-11-26 row 0b flown (B14 flights A and B2).

## Flown on 1 km

| # | Flight | Settings | Live changes / injections | Proves (07) | Pass checks | Wall h | Status |
|---|---|---|---|---|---|---|---|
| 0b | **B14: the pivot line on 1 km (fly in place of row 0 when B14 merges)** | as row 0: the organisers' 2026-11-24 image, fleet 24, `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min, `uavsim_forest_1000`, the console's conveyor start, on the merge commit of `b14-pivot-line` | none (undisturbed) | B14-1 (the start takes the band or the pivot, whichever covers more), the B14 review fix (a pivot chain's axis and sign from the GCS frame) | **before take-off:** `--schedule-only` shows a pivot line (R_COMM 50: gate (−567.5, 0), ±78.8°, 1 + 13 slots, spacing 0.95, fleet 18, 50.2 % of the area, period 74 s) and its `design_wall_s` (start-up; twin Mac 570 s for the first build, done before any drone connects: F3 in the B14 brief); **after:** `uavsim_bag_check.py --r-safe 20 --t-max-s 1200` (no pair below 20 m: the shortening ray's slides are planned up to the 9.09 m/s bound, simulated peak 7.6 m/s; no sortie over 1200 s; fence margin), `uavsim_pad_check.py --events` (H4); tracking of the ray slots, worst at the tip where its circle turns along the area's edges; take-offs on the 74 s period clear of the gate | estimate from row 0's RTF | **A flown 2026-11-24 on `5439ba7`** (branch, not merged; organisers' repository `1c84ba1` on the old image, 03 S70; `--seed 1734979148`, `--duration 3700`, 10 h 17 min wall, RTF 0.093): **H1–H5 pass** (24.94 m, longest sortie 1161.5 s, fence margin 28.21 m, 19 on pads + 5 on planned spots), pivot as built (14 slots, 50.18 %), first take-off at mission 0.2 s (F3), 8 of 10 sites, 6 inside 10 s, route to the mast 83.0 %; the twin on the same layout gives the same 8 sites and 6 inside 10 s. Archive SHA-256 `abc15c67…8d2f8792`. **B (R_COMM 100, gapped ray) flown 2026-11-25 and FAILED by a runner fault, not the design** (07 D231: GCS stalls of 32–48 s wall → 11 live autopilots judged dead → 7 drones hovered uncontrolled; 1.04 m, sorties to 3304 s). **B re-flown on `518649d` (07 D232) 2026-11-25/26: H1–H5 pass** (23.14 m, 1161.4 s, fence 27.90 m, 15 on pads + 9 on planned spots, 0 autopilots judged silent), 9 of 10 sites, 9 inside 10 s, route to the mast 80.6 %, as the twin on the layout; archive SHA-256 `d20bd0d9…2eb63bce`; slowest GCS step 23.6 s wall. **Row 0b flown (A and B).** Evidence `eval_results/uavsim_b14_20261124/` |
| 0c | **Panel switch-off on 1 km** | as row 0b flight A: the organisers' 2026-11-24 image, fleet 24, `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min, seed 1734979148, `--duration 3700`, on `c120f9e` (B14 merged, 07 D235), runner `--panel-port 8790`, our console on it | Switch off from the console (no `--inject`) on the drone on station at line entry 16 (slot 6, search) at mission 900 s, the twin's pick (`twin_panel_t900_e16.json`) | the console's Switch off reaches the runner (B06), 07 D121 recovery, the switch-off route to a planned spot | `inject_schedule` []; `disturbance` switch_off, `drone_lost_detected`, `turn_handover`, `switch_off_route`, `conveyor_landed_out` on its spot; H1–H5 as row 0b; sites, inside 10 s and connectivity against the twin (7, 5, 0.7836) and flight A (8, 6, 83.0 %) | ~10 | **flown 2026-11-25/27, two flights, both pass H1–H5.** Flight 1: the 900 s click missed (VPN down), Switch off clicked on gimbal_16 (slot 3) at mission 2729 s: 24.93 m, 1161.6 s, fence 28.21 m, 18 on pads + 6 on spots, 7 sites, 5 inside 10 s, route to the mast 82.7 %; archive SHA-256 `94299e28…3e8860f3`. Flight 2: Switch off sent by script through the console on gimbal_15 (entry 16) at mission 900.36 s: 24.95 m, 1161.6 s, fence 28.18 m, 19 on pads + 5 on spots (gimbal_15 0.02 m off its spot), turn handed to gimbal_18, recovery 591.8 s (twin 591.9 s), 7 sites, 5 inside 10 s, route to the mast 79.4 %, as the twin; archive SHA-256 `a3139967…14f67a647`. Evidence `eval_results/uavsim_panel_1km_20261126/` |

**B12's outer search and late sweep (07 D212, D213, D220, D223, D225–D228) ride on every 1 km flight**: in A, B2 and 0c
flight 2 (`uavsim`) `residual_early` planned 4 / 6 / 4 pieces, 7 / 10 / 6 outer-search drones launched, and the late sweep
(`residual_resized`) launched at mission 1868 / 1734 / 1849 s (events in each flight's `events.jsonl.gz`). Nothing of
B12 is left to fly.

## Queue (fly in the order of the "Fly" column, one at a time, 07 D151, D245)

Every flight: the organisers' image of 2026-11-24, scenario `b14_fleet24_1km_headless.yaml`, fleet 24, layout
`--seed 1734979148` (flight A's, so each compares with A, B2 and 0c), `--duration 4200` (the runner stops by itself at
`all_home_after_line_end`), on `main` at the time it starts (the commit goes in its row). Script:
`eval_results/flights_1km_20261127/q_flight.sh` (the 0c script with the params file, the inject file and the judged R_SAFE / T_MAX as arguments, plus
the mission log check); params files in `eval_results/flights_1km_20261127/params/`, inject files in `eval_results/flights_1km_20261127/inject/` (mission seconds, the runner's
`--inject`). Twin dry run of each exact inject on flight A's layout: `eval_results/flights_1km_20261127/fly_twin_combo.py`, results
`eval_results/flights_1km_20261127/twin/twin_<tag>.json`, table `eval_results/flights_1km_20261127/twin_table.md`. Combined flights follow the four rules at the end; **in the twin
each combined flight's reactions inside each window equal that behaviour's solo run** (`summarise.py`; Q1's new-task
window shifts by up to 0.8 s, the same three decisions, because the outage moves the GCS's planning cycle).

Wall time per flight (measured on 1 km, fleet 24, `uavsim`): **10 h 17 min to 10 h 52 min** script to `ALL_DONE`
(A 10 h 17 min, B2 at R_COMM 100 10 h 52 min, 0c 10 h 15–26 min; RTF about 0.075–0.1), so at most two a day; chained
60 s after the last `ALL_DONE` (`../uavsim_panel_1km_20261126/panel_chain.sh` pattern), with any console command sent by
a detached container at a set mission time (`autoclick.py`), so nothing depends on the VPN. Start times below are
**estimates** from a first start at about 09:00 IST on 2026-11-27 and 10.5 h a flight (11 h at R_COMM 100); shift them
by the real start.

| Fly | # | Flight | Settings (params file) | Live changes / injections (inject file) | Proves (07); scored criterion (S48 weight) | Pass checks (`uavsim`) | Twin prediction (flight A's layout) | Wall h | Starts (estimate, IST) | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Q0 | **No line at R_COMM 40: a clean refusal** | `params_r40.yaml` (R_COMM 40, R_SAFE 20, T_MAX 20); `q_flight.sh q0 params_r40.yaml - - - - 600 20 1200` | none | D238 (S32: an infeasible input is flagged, never a crash); G6. Not scored by weight; a traceback in front of the evaluators would cost every criterion | runner exit 0 with one `mission_not_possible` carrying the console's sentence, 0 take-offs, every drone on its pad (`uavsim_pad_check.py`), no traceback in the log; the mission log ends with `abort` naming why (row L) | no line: the console flags it after 488 s of design on the Mac (`w92_params_1km_20261126/` step 2); D238's twin and runner check | about 0.5 (estimate: `uavsim up` + design + `down`) | 27 Nov 07:47 (flown) | **flown 2026-11-27 on `352382e`: passes** (`mission_not_possible` with the console's sentence, runner exit 0, 0 take-offs, 24 of 24 on their pads at 0.00 m, 9 min 10 s wall); **mission log check fails** (3 problems: an `abort`-only log, no `start` record; open). Archive SHA-256 `0088e609…d113e41a`; evidence `eval_results/uavsim_q_1km_20261127/` |
| 2 | Q2 | **Live T_MAX drop 20 → 10 min, then a rise refused** (row 7 kept; supersedes row 5) | `params_r50.yaml`; `q_flight.sh q2 params_r50.yaml inject_q2_tmax.jsonl 14 18 0.5018 4200 20 600` | `t_max_battery_min` 10 at 300 s; 20 at 900 s (kept by D244) | D240 (outer search goes on after a drop), D244, D192, D193; relay and role management (20 %), mission completion (25 %): S22 says the evaluators change T_MAX | `conveyor_tmax_gcs` `t_max_unwind` at the drop; the two hand-overs and two `conveyor_land_out_planned` right after; GCS `plan_status` `line` moves to the 10-minute successor once the unwind is down; `excursion_launch` after the drop; `conveyor_tmax_kept` at 900 s; **no sortie over 600 s in the whole flight** (`--t-max-s 600`); no gap over 1.5 s in the runner's `state` records after the drop; 0 `battery_fault_detected`; H1–H5 | 300.2 s `t_max_unwind`, hand-overs at 302.8 s, successor in force at 837.0 s, `conveyor_tmax_kept` 900.2 s; 35 line take-offs, 11 outer launches, longest sortie 574.4 s, closest pair 25.01 m, 0 hard-constraint events; 4 sites, 0 inside 10 s, route to the mast 0.637 (`twin_q2_tmax.json`) | about 10.5 | 27 Nov 07:58 | **flown 2026-11-27 on `352382e`, passes** (10 h 08 min wall, RTF 0.076): `t_max_unwind` at 300.01 s (effect step 14), 2 hand-overs at 301.26 s, 2 `conveyor_land_out_planned`, successor line in force at 832.51 s, 7 outer launches after the drop (11 in all), `conveyor_tmax_kept` at 900.04 s; **longest sortie 561.8 s of 600** (bag check `--t-max-s 600` exit 0), closest pair 25.00 m, fence 28.15 m, 12 on pads + 12 on planned spots (H4 pass), largest runner gap after the drop 1.16 s, 0 battery faults; 35 line take-offs, 4 sites, 0 inside 10 s, as the twin; mission log check OK (row L: start-record clock `ardupilot_time_boot_ms`, open); H5 and route to the mast not computed; archive SHA-256 `e9b937eb…5697dd`; `eval_results/uavsim_q_1km_20261127/` |
| 3 | Q1 | **The organisers' three disturbances: comms outage, bit-error slider, new region** | `params_r50.yaml`; `q_flight.sh q1 params_r50.yaml inject_q1_all.jsonl 14 18 0.5018 4200 20 1200` | `gcs_outage` on 600 s, off 690 s; `set_param ber` 1e-3 at 900 s, 0 at 1100 s; `emergency` (−300, −300) at 1300 s | D186 (S51 outage), D187 / S25 (BER slider), D154 / D164 (S58 new region); communication resilience (25 %), fault recovery (15 %), mission completion (25 %). **Fly after the two follow-ups below are merged and the dry run re-run (follow-up 1: built as 07 D246, merged; follow-up 2: built as 07 D247, merged `d7b3d0d`; pytest on `main` 715 passed, 5 skipped); if they are not by this slot, swap with Q3** | `gcs_outage` / `gcs_restored` at their times, the runner holds the GCS step meanwhile (no GCS plan 600–690 s), reports after 690 s carried by store-and-forward; BER window logged as `disturbance` `param`, reports in it inside 10 s or late but delivered; `emergency_task` and `sweep_turn` with the same decision as the twin; H1–H5; route to the mast and reports per window against flight A | outage: ~~4 drones on their pads judged lost at 690.2 s (`silent_on_pad`, silence 90.2 s: the GCS's own outage read as theirs)~~ **0 loss alarms with 07 D246** (`gcs_resumed` `down_s` 90.2 at 690.2 s, 0 hard-constraint events; `eval_results/gcs_outage_silence_20261127/`), still 7 sites (8 undisturbed), 6 inside 10 s, route to the mast 0.7935 (0.8264): the outage window itself (0.0084 against 0.7536 over 600–690 s, unchanged after it) and a planning-grid shift that gives `uav_18` another outer-search piece, so marker 7 goes unseen (n = 1), not the alarms; BER window: no change; new region: ~~no turn (`sweep_turn` false at 1300.0 / 1308.2 / 1322.2 s, waiting for out-of-range outer-search drones `uav_18`, `uav_20`, then no longer sooner)~~ **with 07 D247 solo: `sweep_turn` true at 1300.0 s, `t_c` 1310.0 s, a drone over (−300, −300) 38.0 s after the mark (84.0 s without); combined (with D246 and D247): turn at 1312.2 s (`t_c` 1322.2 s; at 1300.0 s `waiting_for` `outer_search_route`: the turned line would meet `uav_18`'s piece at 2178 s), over the point 63.0 s after the mark, 7 sites, 6 inside 10 s, route to the mast 0.7931, 0 hard-constraint events** (`eval_results/turn_holders_20261127/`, runs `e1`, `q1_all`); before D247 combined 7 sites, 6 inside 10 s, 0.7935, 0 hard-constraint events (`twin_q1_*.json`, on `4f860a0`) | about 10.5 | 27 Nov 20:00 | **flying** since 16:43:34 UTC on `d7b3d0d` (07 D246 + D247; schedule check passed, `t_start` 34.744 s, first take-off at mission 0.2 s, inject schedule read); `ALL_DONE` expected about 02:50–03:30 UTC 28 Nov (estimate from Q2's 10 h 08 min) |
| 4 | Q3 | **Two switch-offs at R_COMM 100** (row 1 re-specified for 1 km) | `params_r100.yaml`; `q_flight.sh q3 params_r100.yaml inject_q3_ab.jsonl 11 14 0.6869 4200 20 1200` | `fail_uav` on the drone flying line entry 12 at 900 s (twin: `gimbal_11`, search slot 6.09), on the gate link drone, entry 24, at 1500 s (twin: `gimbal_9`); the names are re-read from the flight's own schedule before the inject file is written | D145 (switch-off route), D204 (hand-over), D196 / D144 (bridge), D121 recovery; fault recovery (15 %), relay and role management (20 %) | `drone_lost_detected` `switched_off` at each time; `switch_off_route` and the victim on its planned spot (H4); `turn_handover` after the first; `bridge_none` (or a bridge, written down) after each; H1–H5; route to the mast against B2 (80.6 %) | entry 12 at 900 s: hand-over to `uav_16` at 907 s, recovery 454.3 s alone; gate link at 1500 s: no bridge, never recovered; combined: 9 sites, 6 inside 10 s, route to the mast 0.649 (undisturbed 9, 9, 0.7931), closest pair 21.86 m, 0 hard-constraint events; each window's 47 / 92 reactions equal its solo run (`twin_q3_*.json`) | about 11 | 28 Nov 06:30 | waiting |
| 5 | Q4 | **Overlap apron: R_SAFE 15 at R_COMM 100** (row 6 kept) | `params_r100_rs15.yaml`; `q_flight.sh q4 params_r100_rs15.yaml - 12 16 0.7523 4200 15 1200` | none | D236, D237; safety (10 %) and the zero-tolerance R_SAFE (S22: the evaluators change R_SAFE) | `--schedule-only` apron `overlap`, roster in `Chain.launch_order` (twin sysids 1, 11, 5, 20, 7, 18, 6, 14, 2, 24, 12, 13, 8, 17, 23, 19); `uavsim_bag_check.py --r-safe 15`, closest pairs at take-offs beside landings; `uavsim_apron_gap.py`; every line turn flown; no `excursion_launch` by a drone with a turn left; H1–H5 | 1 + 11 slots, fleet 16, 75.2 %, overlap; closest pair 20.05 m against 15; 10 sites, 8 inside 10 s, route to the mast 0.828, 35 line take-offs, 0 hard-constraint events (`twin_q4_overlap.json`) | about 11 | 28 Nov 17:30 | waiting |
| 6 | Q5 | **T_MAX 10 at the start, rise to 20 at 300 s** (row 8 kept) | `params_r50_tm10.yaml`; `q_flight.sh q5 params_r50_tm10.yaml inject_q5_rise.jsonl 7 11 0.1145 4200 20 1200` | `t_max_battery_min` 20 at 300 s | D240 (rise refills the longer line), D242 (pause step), D243 (whole line kept); relay and role management (20 %) | `conveyor_tmax_gcs` `t_max_rise` at 300.2 s and the same effect step on every drone; the 10-minute line ends far end first; the 20-minute line's first take-off after the old line's last landing, no pair below 20 m on the apron; **no sortie over 600 s for take-offs before 300 s** (from `bag_check.json` per sortie); `conveyor_skip` `busy_on_line` heard by every line drone, nobody launches on it; H1–H5 | 1 + 6 slots, fleet 11, 11.5 % at the start; `t_max_rise` 300.2 s, 19 hand-overs 539–807 s, `conveyor_skip` `busy_on_line` at 1467 s; 4 sites, 3 inside 10 s, route to the mast 0.824, longest sortie 1174.6 s, 0 hard-constraint events (`twin_q5_rise.json`) | about 10.5 | 29 Nov 04:30 | waiting |
| 7 | Q6 | **R_SAFE 25 at the start** (row 4 re-specified for 1 km) | `params_r50_rs25.yaml`; `q_flight.sh q6 params_r50_rs25.yaml - 16 21 0.4437 4200 25 1200` | none | D199, D200; safety (10 %), mission completion (25 %) | `--schedule-only` pivot 1 + 15 slots, `relay_spacing_fraction` 0.95; `uavsim_bag_check.py --r-safe 25`; H1–H5; sites against the twin | 1 + 15 slots, fleet 21, 44.4 %; closest pair 30.01 m; **0 outer launches**; 5 sites, 5 inside 10 s, route to the mast 0.899, 41 line take-offs, 0 hard-constraint events (`twin_q6_rsafe25.json`) | about 10.5 | 29 Nov 15:00 | waiting |
| 8 | R1 | **Reserve**: re-fly the first failed row of Q0–Q6 on its fix; if none failed, Q8 | — | — | — | — | — | about 10.5–11 | 30 Nov 01:30 | reserve |
| 9 | Q7 | **Hand-in flight: undisturbed R_COMM 50 on the hand-in commit** | `params_r50.yaml`; `q_flight.sh q7 params_r50.yaml - 14 18 0.5018 4200 20 1200` | none | the hand-in's simulation log with its mission log (09 §1, S71); mission completion (25 %), communication resilience (25 %) as the baseline the disturbed flights are read against | H1–H5; `mission_log_check.py` OK; archive unmodified with its SHA-256 and the mission log beside it | 8 sites, 6 inside 10 s, route to the mast 0.826, closest pair 25.0 m, 0 hard-constraint events (`twin_q1_none.json`; flight A on `5439ba7` in `uavsim`: 8, 6, 83.0 %) | about 10.5 | 30 Nov 12:30 | waiting (needs the hand-in commit) |
| 10 | R2 | **Reserve**: Q7 again if it fails; else R_COMM 100 undisturbed on the hand-in commit (`params_r100.yaml`, as B2) | — | — | — | — | twin: 9 sites, 9 inside 10 s, 0.7931 (`twin_r100_list.json`) | about 11 | 30 Nov 23:00, done by 1 Dec 10:00 | reserve |
| — | Q8 | **Live R_SAFE 20 → 24 m at 300 s, R_COMM 100** (the live slider's top, D215, D239; R1 if no re-fly is owed) | `params_r100.yaml`; `q_flight.sh q8 params_r100.yaml inject_q8_rsafe.jsonl 11 14 0.6869 4200 20 1200`, then the pairs after 300 s against 24 m from `bag_check.json` | `set_param r_safe` 24 at 300 s | D197, D239; safety (10 %); the line ends with no successor (W9.2 F4, not fixed) | no airborne pair below 24 m after 300.2 s; `conveyor_change_announced` at 300.2 s; H1–H5 | closest pair after 300 s 25.06 m against 24 m (`records/`, seed 1 layout), 0 hard-constraint events; on A's layout 6 sites, 4 inside 10 s, route to the mast 0.595 (undisturbed 9, 9, 0.793) (`twin_q8_rsafe24.json`) | about 11 | in R1 | candidate |
| L | **Mission log rides on every flight from 07 D241** (on `main` since 2026-11-26) | any flight in this queue; nothing to set: the runner writes `<--out>/mission_log/` | none | D241 (03 S71) | `python tools/mission_log_check.py <--out>` prints OK; one `report` per site in the runner's `gcs_report` events, each image a real camera frame with the marker visible in it and its `_marked.png` outline on the marker; the start record's `clock` is `camera_header_stamp` with an offset under 1 s; a report's `sim_time` within 1 s of the pose-log time the reporting drone was over the site (`tools/uavsim_bag_check.py` poses); `mission.jsonl` size and records per drone per second near the twin's (38 MB, 2.0 on a full 1 km flight); the run ends with `end`, or `abort` naming why; archive left unmodified | 0 (rides along) | **not flown** |

**Follow-ups found by these dry runs (twin, Q1; fix before Q1 flies, each with its own twin check):**
1. **A GCS outage makes the GCS judge drones on their pads lost.** At 690.2 s, as the GCS comes back, `uav_0`, `uav_17`,
   `uav_20`, `uav_21` are judged lost (`silent_on_pad`, silence 90.2 s: exactly the outage). The run then has 1 site
   fewer (7 against 8) and route to the mast 0.7935 against 0.8264. That the false alarms cause the loss is likely,
   not shown. The organisers name comms outages as a hidden disturbance (S51). Silence measured while the GCS itself
   was down should not count (the same class of fault as 07 D231 in the runner).
   **Built as 07 D246 (branch `gcs-outage-silence`, twin, 2026-11-27):** 0 alarms, 0 hard-constraint events;
   `q1_none`, `q3_a`, `q3_b` event-identical. The alarms did not cost the site or the connectivity: both are the same
   with the fix (`eval_results/gcs_outage_silence_20261127/README.md`).
2. **On 1 km the new-region turn (D154) never goes out while outer-search drones are out of range.** D164 sends a turn
   only when every airborne drone is heard. The outer-search pieces fly far from the line, so the turn waits and is
   dropped once it no longer helps: footprint over (−300, −300) after 83.0 s instead of 37.5 s, one case (n = 1).
   S58 asks the swarm to prioritise new regions. The outer-search pieces do not fly the line's roster, so the check
   need not wait for them.
   **Built as 07 D247 (branch `turn-hold-line-only`, twin, 2026-11-27):** the turn is held only for drones it changes
   (not pieces, not drones already off the line before `t_c`) and waits while a piece's route meets the turned line;
   turns in 5 of 5 helping cases at R_COMM 50 (0 before), Q1's point under a footprint 38.0 s after the mark (84.0 s),
   0 hard-constraint events in 34 runs, no-region runs event-identical. Cost seen once: a turn at 900 s ended with 6
   sites against 8 (`eval_results/turn_holders_20261127/README.md`). In Q1 check: `sweep_turn` true, the same
   `waiting_for` as the twin if it waits, and no `conveyor_turn_heard` with `late_s` > 0 from a drone on the line.

**Left out on purpose (1 km):** a live R_COMM change (07 D206 keeps the line, D207 keeps searching: logic with no new
motion, twin `w92_params_1km_20261126/` step 3); packet loss (D185: not an organiser control, radio only); radio off on
one drone (D161, flown on 500 m; the switch-off is the organisers' control); R_COMM 75 and fleets below 24 (new line
shapes, twin 0 hard-constraint events, lowest weight: fly only in an unused reserve slot).

**If time runs out, drop from the bottom of the fly order:** Q8, then Q6, then Q5 (each one start setting at 10 %–20 %
weight); never Q7 (the hand-in log) or Q2 / Q1 / Q3 (the evaluators' own disturbances and live changes). A row not
flown by the hand-in goes into Known Limitations with its twin prediction.

## How to fly one

Pattern: `eval_results/flights_1km_20261127/q_flight.sh` (from `uavsim_panel_1km_20261126/panel_flight.sh`) and its inject file; machine rules in
[10](10_UAVSIM_BACKEND.md) §2 and B05's "Rules".
1. Twin dry run of the same case and inject on the Mac first (minutes); it also gives the drone names.
2. Copy the commit's tree to the machine as `test/cdawn_<name>/` with a `COMMIT` file (no `.git`, `.venv`,
   `eval_results`, `runs`), `chmod -R a+rX`. No Docker image rebuild: the flight runs inside the organisers'
   container with `test/cdawn_deps` on `PYTHONPATH`.
3. Copy `q_flight.sh`, the params file and the inject file to `test/` and `test/scenarios/`; the row gives the
   arguments (expected slots / `fleet_needed` / covered fraction from step 1, the judged R_SAFE and T_MAX).
4. Start it detached: `docker exec -d meity_uav_challenge bash -c "bash /workspace/test/<script>.sh >
   /workspace/test/cdawn_runs/<name>.log 2>&1"`. Wait for `ALL_DONE`.
5. Archive to `../uavsim_runs/` (never into the repository), checks into `eval_results/uavsim_<name>_<yyyymmdd>/`.
   Mark the row **flown** with the commit, the archive's SHA-256 and the evidence folder; a miss is written down, not
   re-flown.

**Saving machine time:** flights in this queue do not depend on each other's results, so a waiter script can start the
next one 60 s after the last prints `ALL_DONE` (B05 did this on 2026-11-19); one campus visit then covers two flights.
Check the last archive on the Mac while the next one flies.

## Keeping this list right when new features land

- **A new behaviour that moves drones in a new way** (new routes, timings, spacing, take-offs or landings; a reaction
  to a live change or a failure): add a row before it merges. Twin-only logic with no new motion (a filter, a message,
  a count) does not need its own flight; say which flight it rides on.
- **Combine** a new row into an existing flight only if all four hold: (1) one start setting per flight; (2) each live
  change or injection in its own time window, late enough not to hide an earlier one; (3) a switch-off on a drone the
  other change does not touch; (4) a twin dry run of the exact combined inject shows 0 hard-constraint events.
  Otherwise it is its own row.
- **Order** by score weight (02 §1: mission 25, communication 25, relay and roles 20, fault recovery 15, safety 10)
  × the chance the flight changes something (new drone motion ranks above logic the twin already carries over).
- **When the code under a flown row changes** (its `cdawn/autonomy/`, `cdawn/comms/` or the runner), set it back to
  **waiting** if the change touches what that flight proved; otherwise write "still holds on `<commit>`".
- **No freeze since 2026-11-24 (07 D221).** The hand-in flight Q7 (and R2) flies on the commit handed in; a row still
  waiting then is written into Known Limitations with its twin prediction.
- **1 km only** (03 S68, S69, C13): a new row names the 1 km start setting; no 500 m check, row or table.

## Retired rows (500 m world, or superseded on 1 km), 2026-11-27 (07 D245)

Every row below was planned before the scored world became the 1 km forest (03 S68, S69, C13; memory rule "1 km only",
2026-11-24) or is replaced by a 1 km row above. None is deleted: the row's text as it stood on 2026-11-26 is in git
(`git show 4aaf801:docs/FLIGHTS_PENDING.md`), and each evidence pointer is kept here.

| Old row | What it was | Now | Why (one line) | Evidence kept |
|---|---|---|---|---|
| 0 | B13 band line, first 1 km flight | **not flown, superseded by 0b** | since 07 D233 the start flies the band or the pivot, whichever covers more; on 1 km at R_COMM 50 / 100 that is the pivot, flown as 0b | — |
| 1 | F1 fault recovery: two pad drones switched off, 500 / 900 s (D204, D205) | **flown on 500 m only**; re-specified for 1 km as **Q3** (R_COMM 100, one pad drone and one drone on station) | the 500 m layout is not the scored world; the hand-over and skip logic is the same code, the 1 km motion is not | `eval_results/uavsim_b05_20261122/f1/`, archive SHA-256 `a02ffa1e…63db` |
| 2 | R_COMM 40 → 100 live, then R_SAFE 21 (D209, D206, D197, D211) | **flown on 500 m only**; on 1 km re-specified as **Q0** (the R_COMM 40 start, which has no line on 1 km, 07 D238) | on 1 km no line flies below about R_COMM 45 (W9.2 F2), so the start this row tested cannot fly; a live R_COMM rise keeps the line (D206: no new motion) | `eval_results/uavsim_fq2_20261123/`, archive SHA-256 `11c2bc38…b6` |
| 3 | B12 search beyond the chain (D212, D213, D220) | **flown on 500 m** (on `21c97d2`, found D220) **and on 1 km inside 0b and 0c**: `residual_early` with 4 / 6 / 4 pieces, 7 / 10 / 6 outer launches, `residual_resized` and the late sweep launch at 1868 / 1734 / 1849 s in flights A, B2 and 0c flight 2 (`uavsim`) | nothing left to fly: B12's planner runs on every 1 km flight (07 D223) | `eval_results/b12_clock_20261123/`, `eval_results/uavsim_b14_20261124/flight_a/`, `flight_b2/`, `eval_results/uavsim_panel_1km_20261126/flight2/` (events) |
| 4 | R_SAFE 25 at the start, 500 m (D199, D200) | **not flown, 500 m only**; re-specified for 1 km as **Q6** | the 1 km line at R_SAFE 25 is a different shape (twin: pivot ±47.3°, 1 + 15 slots, fleet 21, 44.4 %) | `eval_results/rsafe_start_20261121/` (twin) |
| 5 | Battery drop 20 → 10 min at 300 s, 500 m (D208, D192, D193) | **not flown as specified, 500 m only**; replaced on 1 km by **Q2** | the drop path flew on 500 m in the combined flights (`uavsim_b05_20261120/drop_f2/`); on 1 km 07 D240 changed what follows a drop | `eval_results/uavsim_b05_20261120/drop_f2/` |
| 6 | Overlap apron, R_SAFE 15 at R_COMM 100, 1 km (D236, D237) | **kept as Q4** | already 1 km | `eval_results/w92_params_1km_20261126/` §F1 fix |
| 7 | T_MAX drop on 1 km (D240, "D241" = D244) | **kept as Q2** (D244 is the number on `main`) | already 1 km | `eval_results/w92_params_1km_20261126/` §F5 fix |
| 8 | T_MAX rise refills the longer line, 1 km (D240, D242, D243) | **kept as Q5** | already 1 km | same, §F5 follow-up |

**Notes retired with them.** "Left out on purpose" (D207: R_COMM 30 flies the line as built; D195 / D196 / D198 flown in
B05's Flight 1 on 500 m, `eval_results/uavsim_b05_20261122/flight1/`; D194 rides on every flight; B06's console proof
flight, since flown as 0c), "If time runs out" (drop order 5, 4, 3 on 500 m) and the 500 m wall-time note (6.0–8.2 h a
flight on 500 m: B09 flight 3, `9907dca`, the switch-off re-flight, Flight 1, the drop flight) are replaced by the 1 km
versions above. The 500 m wall times stay in this file's history and in each flight's evidence folder.
