# B04 step 4, attempt 2: a given-up drone lands on open ground (2026-11-18) — adopted

Twin, macOS arm64, `.venv`, code `41a94e3` (07 D142; these flights were flown from the working tree before the commit,
with no difference in `cdawn/`), the twelve late-drop flights of step 1 (`drop_rot900`, `drop_rot1200` × varied seeds
1–3 × `R_COMM` 50 and 100) with `../fly_vary.py`. Not flown in `uavsim`.

Rule (`cdawn/autonomy/land_out.py`): at a `T_MAX_BATTERY` drop every drone plans, from the shared schedule alone, a
route for each drone the unwind gives up (07 D130): climb on its own scheduled point to the return layer, fly straight
to a spot inside the fence at least one separation (25 m) outside the search area, descend; or straight down if it
already stands over that ground. Taken only if every 0.5 s sample is at least `R_SAFE + buffer` from every other
airborne drone's scheduled point and from the routes already planned; otherwise the drone keeps its schedule.

| twelve late-drop flights | step 1 (`../../w4_first_20261118/flights.jsonl`) | attempt 1 (`../step4_try1/`) | attempt 2 (`table.md`) |
|---|---|---|---|
| collisions | 0 | 8 (drone–tree) | **0** |
| separation violations | 0 | 0 | **0** |
| fence exits | 0 | 0 | **0** |
| flat batteries | 46 | 0 | **0** |
| non-tolerated overtime sorties | 8 | 0 | **0** |
| tolerated overtime (past the new limit at the drop) | 40 | 33 | 31 |
| closest pair (m) | 23.86–25.01 | 23.86–25.01 | 23.86–25.01 |
| sites found / inside 10 s (sum of 12) | 93 / 93 | 92 / 91 | 92 / 92 |

46 drones were given up; all 46 got a route and landed on open ground (`landing_events.jsonl`: `conveyor_land_out_planned`,
`conveyor_landed_out`). `all_home` stays False in these flights: a drone landed outside is not on its pad (F10).
