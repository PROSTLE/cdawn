# B05 review F2: no runner stall at a live `T_MAX_BATTERY` drop (07 D181, D183)

Twin only, macOS arm64, `.venv`. Scripts run from the repository root. `uavsim` evidence for the same changes is in
`../uavsim_b05_20261120/drop_f2/` (the combined flight flown again on `50982ac`).

## The cost at the drop (07 D181)

At the drop every drone and the GCS rebuild the schedule (`Schedule.with_tmax`); 95 % of the 14.0 s wall was
`formation.design` of the successor line, computed 21 times (each drone, the GCS), and in it `_entry_point` (0.5 s
per geometry). Three exact changes, all pure functions cached by their exact inputs:
- `formation.design`, `step_timing`: memoised on `repr` of their inputs and on the `_design` in use;
- `formation._entry_point`: the same comparisons on the points that can decide them (cells of side clearance + 1 m,
  boxes around segments), and memoised on the exact bytes of the slot points near the gate (the old search is kept
  as `_entry_point_reference`; `tests/test_formation_memo.py` compares them on every geometry `design` asks about);
- `Schedule.with_tmax`, `with_turn`, `land_out.plan`: once per schedule object and arguments (`Schedule.derived`);
  every drone holds the same object, so one computation serves all.
- The limit a drone reads from its battery is rounded to 1e-6 s (`Agent.TMAX_DIGITS`): 900.0000000000001 and ...02
  were three keys where the GCS has 900.0. Event-identical below, so it changes nothing logged.

| File | Result |
|---|---|
| `time_drop_total.py <code root>` (every agent and GCS step summed per tick; the review's filter: ≤ 2 s at the drop) | 14.0 s before (`../b05_stall_20261120/time_drop_new.txt`, idle Mac). Measured with three twin batches running (load 39 on 10 cores): `d97c648` 57.96 s, `50982ac` 8.55 s (`time_drop_total_*_load39.txt`), 6.8 times less. **The filter's own figure, on an idle Mac, is owed** (added below when the batches end) |
| `gate_diff.txt` | B04's gate flights (`../b05_recall_20261119/fly_b05gate.sh`, 50 flights, drops included) on `d97c648` and on D181 alone: **100 of 100 logs event-identical**, 50 of 50 result files identical |
| `checkset_diff.txt`, `checkset_table.md` | B02's check set (17 flights, four drops): **34 of 34 logs identical**, tables identical |

## The home leg after the drop (07 D183)

`home_lag.py <code root>`: each drone flying home after the drop against the schedule it holds. In `uavsim` (combined
flight, `tools/uavsim_drop_track.py`) `gimbal_0` (entry 20) flew its 320 m home leg 20.4 m behind its schedule and
went 7.5 m past its pad: an inner-slot leaver climbs on its slot point as the line sweeps (6 m/s) and the unwind's fast
exit started the home leg at once as if from rest. In the twin the same case gave 8.61 m (home) and 7.12 m (descend);
with the brake (it stops along the sweep at `a_max`, then leaves) **2.65 m and 1.21 m**.

## Also (F2's "also")
- `runner_slow_step`'s `sim_s` is the overrun of the tick that follows the slow step (it was 0.0 by construction):
  `tests/test_uavsim_runner_slow_step.py`.
- The runner's end rule follows the successor after a drop (`Runner.last_landing_s`).

## False battery faults at the drop (07 D192) and drones that landed out keeping turns (07 D193)

Twin, macOS arm64, `.venv`. Three worktrees of `50982ac`, flown with the same scripts: **a** `50982ac` alone (`f3_new`),
**b** + D192 (`cdawn/autonomy/gcs.py`, `_capacity_changed`; `f2b`), **c** + D192 + D193 (`LAND_OUT_STATES`; `f3c`).
Sets: B05 F3's 20 drop cases (`../b05_f3_20261120/fly_f3.py`), B04's gate set (50 flights) and B02's check set (17).

- **D192.** A live `T_MAX_BATTERY` change rescales every battery's capacity at once (S22); the GCS's battery CUSUM read
  the energy step as a drain and raised false faults at every drop: 240 in the 20 F3 flights, 241 in the gate's 20 drop
  flights, 77 in the check set's 6; **0 with D192** (`battery_fix_f3_diff.txt`, `battery_fix_gate_diff.txt`). Flights
  without a drop are identical (gate 60 of 60 logs).
- **What the false faults hid (found by the a → b diff).** A faulted drone is not fit for a launch turn, so the faults
  set off turn hand-overs at 901–911 s (26 in each 900 s / `R_COMM` 50 case). With D192 alone, connectivity there fell
  87.1 → 74.5 % in all five seeds and to 7–18 % from 2000 s: at that drop three drones land out on open ground (uav_9,
  uav_11, uav_14) and the successor line kept their entries 10, 12 and 15; none can launch from open ground, so the
  chain to the mast had holes. The hand-overs had moved those turns, by accident, to drones on their pads.
- **D193.** A drone in `LANDING_OUT` or `LANDED_OUT` is not fit for a launch turn (`GCSBrain._conveyor_turns`), so the
  existing hand-over (07 D99, D118) gives its turns to drones on their pads. `tests/test_gcs_land_out_turns.py` (fails
  without it). Flights without a drop identical (gate 60 of 60 logs, b → c; `landout_fix_gate_diff.txt`); of the 20
  drop flights 9 change. Also: land-out drones skip the fit test before the silence test, so a drone sitting silent on open ground is no
  longer judged lost again and again: loss alarms over the drop flights a / b / c, F3 230 / 215 / **10**, gate 379 / 381 /
  **13** (each flight's `drone_lost_alarms`; the `uavsim` drop flight on `50982ac` shows 20 such alarms, `silent_on_pad`).

| set (`three_trees.py`) | sites found a / b / c | reports inside 10 s a / b / c | hard-constraint events a / b / c |
|---|---|---|---|
| F3, 20 drop flights (`three_trees_f3.md`) | 117 / 126 / 126 | 82 / 104 / **122** | 0 / 0 / 0 |
| B04 gate, 20 drop flights (`three_trees_gate.md`) | 174 / 174 / 174 | 161 / 173 / **174** | 0 / 0 / 0 |

Connectivity, F3's 900 s / `R_COMM` 50 cases: 87.1 / 74.5 / **92.6 %** (each seed); 1250 s / 100: 93.8 / 98.5 / 98.5 %.
Gate `drop_rot900` seed 4 at 50: 87.3 / 76.5 / 92.8 %; at `R_COMM` 100, `drop_rot1200` 92.4–93.9 → 98.1–98.5 % and `drop_rot900` seeds 1–2 93.0 / 93.9 → 98.2 / 98.3 % (seeds 3–5 at 98.1–98.2 % on all three).
On c, 0 hard-constraint events in all 87 flights (F3, gate, check set). B02's check set a → c: the 11 flights without
a drop identical (22 of 34 logs), the 6 drop flights differ (`both_fixes_checkset_diff.txt`).
