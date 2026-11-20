# B05: the switch-off re-flight with 07 D178 (`8815fa2`), `uavsim`, 2026-11-20

Step 2's switch-off flown again on the code with D178's exact bridge-search speed-up and the runner's `runner_slow_step`
log. Container `meity_uav_challenge`, [`b05switchfix_flight.sh`](b05switchfix_flight.sh) (step 2's
`../../uavsim_b05_20261119/switchoff/b05switch_flight.sh` with the code and output name changed): `--seed 1734979148`,
20 drones, `R_COMM` 50, `T_MAX_BATTERY` 20 min, `R_SAFE` 20, `--inject inject_switchoff.jsonl` (switch off
`ardupilot_iris_gimbal_16` at mission time 700 s). Started 00:53:20 UTC, runner exit 07:17:50, `ALL_DONE` 07:37:34 UTC;
ended on the schedule's own end (`all_home_after_line_end`, runner time 3061.3 s). Archive
`../uavsim_runs/cdawn_20261120T005321Z.tar.gz`, **SHA-256 `89b0af8264d2348d4a468af137354d94ad7b1387ed7ce53d459a8263a34ca9bb`**
(the same on the machine and on the Mac).

Folder [`flight_8815fa2/`](flight_8815fa2/): the flight log, manifest, schedule, `bag_check.json`, `pad_check.json`,
`tracks.png`, `events.jsonl.gz`; B10's four tools run on the Mac from this repository at `8815fa2`'s tools (unchanged
since) with step 0's commands (`EV=flight_8815fa2/events.jsonl.gz`, `M=…/b05switchfix_flight_20261120T005320Z_manifest.json`,
`P=../../uavsim_conveyor2_20261118/b09_params_r50.yaml`); step 2's `d16.py` (its spot is step 2's (−296.0, −74.6); this
flight's planned spot is (−295.3, −74.3)) and `recovery.py`; [`stall_check.py`](stall_check.py) `<events.jsonl>` →
`stall_check.txt`. The fence is the split check's (step 2's `fence.py` does not run: its `Path` import sits in a comment).

| Check (`uavsim`) | Step 2 on `e65d962` | This flight on `8815fa2` | File |
|---|---|---|---|
| **Runner after the loss** | no `state` for 21.1, 19.6, 11.1, 10.2 s | **largest gap 1.37 s, none over 3 s**; 26 `runner_slow_step`, all the GCS, 1.01–3.41 s wall, **0.0 s of simulation each** (runner 732.7–1201.1 s, one per bridge search) | `stall_check.txt` |
| H1 closest airborne pair | 24.38 m (just after a stall) | **25.01 m** (`gimbal_1` / `gimbal_14`, pose time 573.8 s, before the loss) | `bag_check_flight.txt` |
| H2 longest sortie | 1162.01 s | **1162.01 s** of 1200; 37 sorties, none over | `conveyor_check_flight.json` |
| H3 fence | ≥ 23.54 m | **≥ 23.42 m** (W 24.88, E 26.35, S 23.42, N 23.55) | `split_check_flight.json` |
| H4 home | 19 of 19 within 0.07 m; `gimbal_16` 0.03 m off its spot | **19 of 19 within 0.07 m**; `gimbal_16` **0.05 m** off its planned spot (−295.3, −74.3) | `bag_check_flight.json`, `d16.txt` |
| H5 landings | two over 34.5 s (66.27, 56.87 s, in stalls) | **≤ 27.94 s, none over** (37 landings; 36 with a disarm, ≤ 26.89 s) | `apron_gap_flight.txt`, `split_check_flight.json` |
| The switch-off | lost at once, on its spot 15.1 s later | mission 700.2 s, lost at once (`switched_off`), route at once, within 1 m of the ground at pose 736.5 s (14.2 s), sortie 239.4 s; closest airborne neighbour after it 35.47 m | `d16.txt`, `stall_check.txt` |
| False loss alarms | 4 (`gimbal_0`, `1`, `2`, `19`, silence 19.6–31.5 s) | **0** (one `drone_lost_detected`: the switched-off drone) | `stall_check.txt` |
| Turns | 1 missed (`gimbal_1`, entry 21) | **0 missed**, 0 early exits; sweep-turn lag max 14.76 s, p95 0.45 s | `conveyor_check_flight.json` |
| Safety layer acting | 304 | **14** (station 11, home 3) | `split_check_flight.json` |
| Spare bridge | none (`bridge_none`) | none (`bridge_none` 79 times; as the twin) | `stall_check.txt` |
| Route to the mast | 74.2 %; connectivity 0.7311 | **81.3 %**; connectivity 0.8069 | `bag_check_flight.txt`, `recovery.txt` |
| 07 D121 recovery | never | never (the lost link slot is not refilled before the line's end) | `recovery.txt` |
| Sites, reports | 10 of 10; 9 of 10 inside 10 s | **10 of 10; 10 of 10 inside 10 s** | `stall_check.txt` (`gcs_report`) |

**B05's done criterion for D178 is met in `uavsim`**: no `runner_slow_step` over a few seconds (the longest 3.41 s wall,
none costing simulation time) and no state gap over 3 s after the loss. The effects of step 2's stalls are gone: no false
loss alarms, no missed turn, no long landings, 14 safety actions instead of 304.
