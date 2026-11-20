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
