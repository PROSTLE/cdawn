# B05 Flight 1 in `uavsim` on `2329628` (07 D195, D196, D198), 2026-11-22

The `uavsim` check of three twin results:
- the blackout rejoins (07 D195);
- the spare's bridge with a deadline (07 D196, 08 I35);
- the hand-back fix (07 D198).

Container `meity_uav_challenge`, script [`../../uavsim_b05_20261121/flight1/b05flight1.sh`](../../uavsim_b05_20261121/flight1/b05flight1.sh), with
[`inject_flight1.jsonl`](../../uavsim_b05_20261121/flight1/inject_flight1.jsonl). The case:
- fleet 20, `R_COMM` 50, `T_MAX_BATTERY` 20 min, `R_SAFE` 20, `--seed 1734979148`, conveyor;
- the bit-error rate was 1e-5 at mission 86.2 s, 1 from 127.7 s, 1e-2 from 256.7 s and 0 from 299.0 s;
- `ardupilot_iris_gimbal_16` (link slot 3, entry 17) was switched off at mission 700.2 s.

Timing and archive:
- Started 19:16:40 UTC on 2026-11-21. The runner exited at 02:03:30 and the script ended at 02:23:12 UTC on 2026-11-22.
- The runner ended on the schedule's own end (`all_home_after_line_end`, runner time 3060.8 s).
- Archive `uavsim_runs/cdawn_20261121T191640Z.tar.gz`, kept outside the repository.
- **SHA-256 `624fea048cec4d0c9bfb26a9b28c403625ee912c17023a2604383beb6f03311a`**, the same on the machine and on the Mac.

Times below are **runner time** unless marked "mission" (mission = runner − 21.36 s, the runner's `t_start`). The pose log's
clock is runner time − 0.07 s (`conveyor_check_flight.json` `clock`).

## Files

Folder [`flight_2329628/`](flight_2329628/):
- **From the machine:** the flight log, manifest, schedule, `bag_check.json`, `pad_check.json`, `tracks.png` and `events.jsonl.gz`.
- **B10's four tools, run on the Mac** from this repository with step 0's commands:
  - `A` = the archive;
  - `EV=flight_2329628/events.jsonl.gz`;
  - `M=flight_2329628/b05flight1_20261121T191640Z_manifest.json`;
  - `P=../../uavsim_conveyor2_20261118/b09_params_r50.yaml`.
  - Outputs: `bag_check_flight.*`, `conveyor_check_flight.*`, `split_check_flight.*`, `apron_gap_flight.*`.
- **`recovery.txt`:** metrics.py's 07 D121 measure, from step 2's `../../uavsim_b05_20261119/switchoff/flight_e65d962/recovery.py`.

Scripts written for this flight:
- [`flight1_checks.py`](flight1_checks.py) `<events>` → [`flight1_checks.txt`](flight1_checks.txt). It covers:
  - the disturbances and missed turns;
  - every ordered route and its order, take, launch and down events;
  - `lost_cut_off`, `bridge_none` by entry, `turn_handover`;
  - loss judgements, runner gaps and reports.
- [`rejoin_check.py`](rejoin_check.py) `<archive> <events> <manifest> <params>` → [`rejoin_check.txt`](rejoin_check.txt). It compares each
  ordered route with the judges' pose log: lift-off and touchdown, heights at the join, and for a rejoin the distance
  from its own entry's slot.

## Results

This layout is not the twin's seed 1 layout, so the table compares mechanisms; its numbers differ by layout. The twin
column is B05's Flight 1 case on the fix at a 700 s switch-off (`../../b05_handback_20261121/sweep/twin_flight1_fix_t700.json`,
README there).

| Check | Twin (fix, 700 s) | `uavsim` (this flight) | File |
|---|---|---|---|
| **H1** closest airborne pair ≥ 20 m | 25.0 m | **24.94 m** (`gimbal_8` taking off at 20 m under `gimbal_11` at 45 m on its way home from its rejoin, pose 1275.0 s) | `bag_check_flight.txt` |
| **H2** sortie ≤ 1200 s | longest 1174.6 s | **longest 1161.78 s**, 35 sorties, none over | `conveyor_check_flight.json` |
| **H3** fence | 0 exits | **no exit**; west 17.29 m (the spare at 70 m, 7.7 m west of its own pad, coming home from its bridge at pose 855.2 s), E 26.22, S 23.32, N 23.33 m | `split_check_flight.json` |
| **H4** home or on the spot | all home | **19 of 19 on their own pads within 0.07 m**; `gimbal_16` 0.03 m off its planned open-ground spot (−295.8, −74.5) | `flight_2329628/b05flight1.log` (review), `pad_check.json` |
| **H5** landings in their windows | — | **PASS**: 31 conveyor landings ≤ 27.86 s (tripwire 34.5 s); 4 ordered-route landings inside their windows (26.50–39.15 s against 34.5 / 47.0 s, 9.79–10.0 s to spare) | `apron_gap_flight.txt` |
| Missed turns (blackout) | 4 (entries 8–11) | **6** (entries 8–13, `gimbal_7`–`12` held on their pads, `conveyor_launch_held`) | `flight1_checks.txt` |
| Rejoins (D195) | 2 (entries 10, 11) | **3, all flown as ordered**: entries 11, 12, 13 by their own drones from the middle pad columns. Each lifted off 5.0 s after its `t0`, came down from 45 m to 20 m in the 20 s after its join, and then held its moving slot (median 0.06–0.64 m, max 0.36–8.58 m, height 19.93–20.10 m). Each touched down 13.3–13.6 s before its `t_land` | `rejoin_check.txt` |
| Spare's first order | entry 9 at 278.8 s, launch 766 s: **still on its pad at the switch-off** | **entry 10 (`gimbal_9`'s missed turn) at 310.6 s, launch 371 s**, relayed at 45 m over the hole, down 893.5 s (ordered 907.0 s) | `flight1_checks.txt`, `rejoin_check.txt` |
| Missed entries refilled | 3 of 4 (2 rejoins and the spare) | **4 of 6** (3 rejoins and the spare). Entry 9: 41 `bridge_none` (310.6–722.6 s). Entry 8 was never ordered: it is outboard of the empty entry 9, and the inside-out rule waits for the inner hole | `flight1_checks.txt` |
| **Bridge for entry 17** (D196 / D198) | **yes**: at 711 s the pending order moved from entry 9 to 17 (`bridge_replaced`, rule 3). Launch 766 s, relays 824–1206 s, down 1303 s | **none.** 0 `bridge_replaced`; 83 `bridge_none` for entry 17 (732.6–1554.6 s). The only spare was **airborne** on entry 10's bridge at the switch-off (state `BRIDGE`, 45 m, no route to the mast). Rule 3 moves only a bridge not yet launched | `flight1_checks.txt` |
| What the spare did next | — | on its pad and charged at about 1030 s. At 1034.6 s the turn keeper handed it the switched-off drone's turn 36 (`turn_handover`), which it flew (second sortie from about 1818 s). This is the twin's 900 s case: a bridge would have cost that turn | `flight1_checks.txt`, `bag_check_flight.txt` |
| Its landing in its apron gap | inside its gap (twin) | entry 10's bridge: scheduled descent 858.0 s, disarm 897.15 s, **39.15 s ≤ 47.0 s**. No bridge for 17 to judge | `apron_gap_flight.txt` |
| `lost_cut_off` (D198 rule 1) | uav_4 kept turn 24 (fix) | **9 drones, 18 events** during and after the blackout. `gimbal_4`, `5`, `6` stayed cut off behind the entries 8–9 hole until 755.2 / 833.2 / 907.2 s. **All three kept and flew their next turns** (entries 24, 25, 26) | `flight1_checks.txt`, `conveyor_check_flight.json` (landings) |
| `turn_handover` | — | **1** (step 36, `gimbal_16` → the spare, after the switch-off) | `flight1_checks.txt` |
| `bridge_none` by entry | — | entry 17 (`gimbal_16`) 83, entry 9 (`gimbal_8`) 41, entry 25 (`gimbal_5`) 1, at 854.6 s, the step its cut-off ended | `flight1_checks.txt` |
| Loss judgements | uav_4 false at 132.8 s | 17: the switched-off drone (`switched_off`, at once) and **16 live drones in the blackout**: 15 at mission 132.7 s (14 silent on their pads, `gimbal_4` by its neighbours), and `gimbal_5` at 149.2 s. 13 were heard again at 282–283 s (radio back); `gimbal_4`, `5`, `6` were heard at 774.8, 854.6, 927.8 s. **0 outside the blackout** | `flight1_checks.txt` |
| Runner gaps | — | `state` every 1.0 s, **largest gap 1.25 s, none over**. 26 `runner_slow_step`, all the GCS, wall ≤ 3.89 s, simulation ≤ 0.20 s each | `flight1_checks.txt` |
| Safety layer acting | — | 35 (bridge 18, home 13, station 4); 0 between drones scheduled under 25 m apart | `split_check_flight.json` |
| Sites, reports inside 10 s | 10 of 10; 6 | **10 of 10 reported; 7 inside 10 s.** Markers 0, 4, 8 came 233.5, 337.3 and 392.4 s late. They were seen at 525–621 s by drones outboard of the entries 8–9 hole (`gimbal_5`, the spare, `gimbal_6`) and arrived when those drones came back into reach (854–928 s) | `flight1_checks.txt` |
| Route to the mast | connectivity 0.8010 | **71.4 %** of airborne time (bag_check); metrics.py connectivity **0.7147**. For comparison, earlier `uavsim` flights on this layout: 81.3 % / 0.8069 with the switch-off alone (`8815fa2`), 93.3 % undisturbed (`9907dca`) | `bag_check_flight.txt`, `recovery.txt` |
| 07 D121 recovery | — | never: the lost link slot is not refilled before the line's end | `recovery.txt` |

## What the flight shows

**Hard constraints:** H1–H5 pass, with 0 events.

**Blackout and D198 rule 1 work as built:**
- Six drones were held on their pads through the blackout.
- Three of them flew their own missed turns late as rejoins. Each took off from its middle pad and came down onto its moving
  slot within 1 m (median), as D195 intends.
- The three drones cut off behind the hole kept their turns (D198 rule 1). On `7cf05c6` in the twin, uav_4's turn went to
  the spare instead.

**No bridge for entry 17 in `uavsim`.** The twin's mechanism needs the spare to be still on its pad when the link drone goes
down:
- In the twin the spare's first order (entry 9) could not launch before 766 s, so at the switch-off it was pending.
  Rule 3 moved it inboard to entry 17.
- In this layout the spare's first order (entry 10) launched at 371 s. At the switch-off it was flying a bridge that the new
  hole had cut off: its slot was outboard of entry 17, with no route to the mast.
- Rule 3 does not touch an airborne bridge, and the fleet has one spare. Once the spare was back and charged, the turn
  keeper gave it the switched-off drone's turn 36, as in the twin's 900 s case.

**The cost:**
- connectivity 0.7147, against 0.8069 for the switch-off alone on this layout;
- three late reports.

Each loss has its own cause: the entries 8–9 hole from the blackout, and the unbridged entry 17.

## Not verified

- **Why each of the 83 bridge searches for entry 17 failed** after the spare was free (about 1030–1555 s). The runner logs
  only `bridge_none`, not the reason (no route, the deadline, the apron, or the turn it holds). The account above relies on
  the twin's 900 s analysis of the same rule.
- **Whether moving an airborne bridge inboard would have helped here.** The spare was at 45 m over entry 10's slot at
  700 s. Moving it to entry 17's slot is not built (rule 3 is pending-only) and not flown in either simulator.
- **Why the spare's order here launched at 371 s, when the twin's waited until 766 s.** The twin's seed 1 layout and this
  layout give different missed entries (4 against 6) and different apron windows. Not traced.
- **The rejoin checks are against the rebuilt schedule only** (`Schedule.where` for the entry, from `t_join` + 20 s).
  The descent leg before that is checked by height alone.
