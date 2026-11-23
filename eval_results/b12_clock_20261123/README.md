# B12's sweep limits on the uavsim runner's clock (07 D220), 2026-11-23

## What the flight showed

FLIGHTS_PENDING row 3 (B12, undisturbed, fleet 20, `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min, seed 1734979148) in
`uavsim` on `21c97d2`, started 13:03:54 UTC. Times below are mission seconds (runner clock − `t_start` 23.124).

| | twin (`21c97d2`, seed 1) | `uavsim` |
|---|---|---|
| `residual_resized` | 1651.0 s: first launch 1928.0, **budget 436.1 s**, 2 parts | 1627.4 s: first launch 1927.9, **budget 413.1 s**, 2 parts |
| part 0 | `uav_18` ordered 1881, launch 1928, spot (-374, 100) at 2284.6, down 2332.4 | `gimbal_18` ordered 1877.4, launch 1927.9, spot (-374, 100) at 2284.4, down 2334.9 |
| part 1 | `uav_0` ordered 1951, launch 1998, **down 2398.25 s** (1.75 s inside 2400) | **never ordered**: `excursion_none` every 10 s from 1867 s to the end, 1–10 candidates |

The budget gap, 23.0 s, is the runner's `t_start`.

## Cause

`residual.Planner` took `t_search` (`sites.timing.window_s[1]`, 1800 s) and `t_end` (`mission.duration_s`, 2400 s) from
the scenario as raw numbers and compared them with the GCS's clock. The twin's clock starts at mission 0. The `uavsim`
runner flies the schedule on its own clock (`Schedule.shifted(t_start)`, `runner._attach_conveyor`), so in `uavsim` a
sweep had to be down by mission 2400 − `t_start` and could reach its lanes from mission 1800 − `t_start`, before the last
site appears (against S12). Part 1 needed 2398.25 s; 23 s less refused every candidate.

**Reproduced in the twin** (`fly_twin_fq34_shift.py`, `twin_fq3_shift23_21c97d2.out`): the planner's two limits moved
23.124 s earlier on `21c97d2` give budget 413.0 s, `uav_18` ordered 1879 / launched 1928 / to its spot at 2284.6, and part 1
never ordered (84 `excursion_none` for it), as the flight. Unshifted: `twin_fq3_21c97d2.out` (both parts flown).

## Change

`Schedule.t_origin`: mission time 0 on a schedule's clock, 0 when built, moved by `shifted`, kept by the successors of
`with_tmax` and `with_change`. `Planner` reads it every cycle and compares `t_origin + t_search` and `t_origin + t_end`.
In the twin `t_origin` is 0: nothing changes there.

## Checks

| Check | Result | File |
|---|---|---|
| New test: the planner on a schedule shifted by 23.0 s and by 23.124 s plans the same pieces and orders, launched `dt` later (within the 1 s launch grid), down by mission 2400 s, searching from mission 1800 s; a `with_tmax` successor keeps the origin | passes with the change; **fails with `9c3b890`'s planner** (`residual.py` put back, `Schedule.t_origin` kept): budget 413.1 against 436.1 s, the flight's numbers | `tests/test_residual.py::test_a_schedule_on_the_runners_clock_plans_the_same_sweep_shifted`, `newtest_on_old_planner.txt` |
| Twin identity, row 3's case (`fly_twin_fq34.py 20`, seed 1, fleet 20, to all down) on `9c3b890` against the change | **identical**: 8321 events, 59 judge records; 10 / 10 sites, both parts, last landing 3039.2 s | `identity_9c3b890_vs_fix.txt`, `twin_fq3_fix.out` |
| `pytest` | 649 passed, 3 skipped | `pytest_all.txt` |

Not checked: a `uavsim` flight on the change (FLIGHTS_PENDING row 3 flies `21c97d2`, before it). Expected there: part 1
ordered as in the twin, down by mission 2400 s.

Not changed, seen on the way: the GCS's site-birth belief (`maps.IntensityMap.births`, `sites.timing`) reads the same
raw clock in `uavsim`, 23 s early; it shapes the frontier policy's search values, not the conveyor's.
