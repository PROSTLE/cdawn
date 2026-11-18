# B04 step 4, attempt 1: a given-up drone lands straight down (2026-11-18) — not adopted

Twin, macOS arm64, `.venv`, code `717f5e0` plus `land_in_place.patch` (07 D141), flown from the working tree; the
twelve late-drop flights of step 1 (`drop_rot900`, `drop_rot1200` × varied seeds 1–3 × `R_COMM` 50 and 100) with
`../fly_vary.py`. Not flown in `uavsim`.

Rule tried: at a `T_MAX_BATTERY` drop, a drone on the search layer whose own planned sortie passes the new limit (the
drones 07 D130 gives up) lands where it is, starting at the first pause step (nobody slides or launches), holding its
position as ArduCopter's LAND does. A drone that has left the search layer by then keeps its schedule (the first
try, `runs/try_out1`, landed one from the return layer and broke `R_SAFE`: 19.17 m, uav_8 / uav_12).

| twelve late-drop flights | step 1 (`../../w4_first_20261118/`) | attempt 1 (`table.md`) |
|---|---|---|
| flat batteries | 34 | **0** |
| non-tolerated overtime sorties | 7 | **0** |
| separation violations | 0 | 0 (closest pair unchanged: 23.86–25.01 m) |
| **collisions** | 0 | **8, all drone–tree**, in 7 of 12 flights |

46 drones went down: 38 landed (`conveyor_landed_out`), 8 hit a tree crown on the way (`landing_events.jsonl`), every
one over the forest. The twin's trees are its own seeded forest, not the organisers' layout. By CLAUDE.md §3.6 a change
that raises any hard-constraint count is rejected whatever else it improves, so this is not adopted; the code is kept
as `land_in_place.patch`. Next: a landing on ground known to be open (08 I22).

**Correction, 2026-11-18 (07 D142):** the step 1 figures for the twelve late-drop flights are **46 flat batteries** and **8 non-tolerated overtime sorties, one in each of 8 of the 12 flights** (every seed of `drop_rot1200` and `drop_rot900` at 100, seeds 1 and 2 of `drop_rot900` at 50), from `flights.jsonl` here. This file said 34 flat and "seven of the twelve"; attempt 1's own column is right; its step 1 column should read 46 flat and 8 overtime.
