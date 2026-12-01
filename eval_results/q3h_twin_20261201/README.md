# q3h twin dry run: q3f's inject on the hand-in code `28a8ae8`, 2026-12-01

**All numbers here are twin.** `q3h` is q3f's exact `uavsim` flight (`params_r100.yaml`, `inject_q3r_ab.jsonl`) on the
hand-in code `28a8ae8` (`35b0e74` + 07 D265 climb over own pad + D266 bridge, refill and rejoin legs inside the
organisers' geofence). This folder is the twin dry run that cleared it for the queue (FLIGHTS_PENDING row 9e).

## How it was flown

`run.sh`: a code tree `git archive 28a8ae8 cdawn scenarios tools` plus the harness files, `forest_1km` `duration_s`
3500, `COMMIT`; `eval_results/flights_1km_20261127/fly_twin_combo.py` (flight A's layout, seed 1734979148's sites,
fleet 24, conveyor), R_COMM 100, R_SAFE 20, T_MAX 20 min, `--duration 3500`, `inject_q3r_ab.jsonl`, run under
`eval_results/geofence_20261130/fence_watch.py` (every pose of every drone judged against the organisers' fence shape),
`B15_CACHE` design cache. One flight, 1 worker, about 8 min on the shared Mac.

Inject (same bytes as `eval_results/uavsim_q3f_20261201/inject_q3r_ab.jsonl` and as the machine's
`test/scenarios/inject_q3r_ab.jsonl`, sha256 `9cdd5436…7198`): comms outage 600–690 s, `fail_uav`
`ardupilot_iris_gimbal_11` at 900 s, packet loss 0.2 at 1050–1200 s, emergency region (−300, −300) at 1300 s,
`fail_uav` `ardupilot_iris_gimbal_9` at 1500 s. All 7 applied at their times (`twin_q3h_28a8ae8.json` `applied`).

## Result: pass

| | 91f002d (gate 4) | ab2a26b (gate 4) | **28a8ae8 (q3h)** |
|---|---|---|---|
| Collisions / separation violations / geofence exits / out of charge | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | **0 / 0 / 0 / 0** |
| Drones outside the organisers' fence (`fence_watch`) | not run | not run | **0** (0 drone-s, 17 500 steps) |
| Closest pair | 22.57 m | 24.34 m | **25.00 m** (uav_2 / uav_4, 809.6 s) |
| Sites found / reports by 2400 s / inside 10 s by 2400 s | 9 / 9 / 7 | 9 / 9 / 8 | 9 / 9 / 7 |
| Outer launches / line take-offs | 25 / 32 | 28 / 32 | 27 / 32 |
| Switch-off uav_11 at 900 s (search slot 6.09) | healed in 454.3 s | healed in 454.3 s | **healed in 726.8 s** (bridge uav_14 ordered 910.2 s, launched 1148 s) |
| Switch-off uav_9 at 1500 s (link slot 1.0) | healed in 0 s | healed in 0 s | healed in 0 s (bridge uav_19, launched 1602 s) |
| Region (−300, −300): line's footprint over it | 1650.5 s (`over_s` 350.5, no turn) | same | same |
| Emergency dispatch | none | ordered 1480.2 s (uav_18, over at 1624.5 s) | **none**: tries every 10 s from 1300 s found no candidate whose route passed the checks; at 1550.2 s `line sooner` (`eta_s` 133.1 vs line 100.5) |

Read:
- Every hard constraint holds and both switch-offs heal, so the pass rule of the brief is met.
- The dispatch does not fire here, as on `91f002d`. This matches the climb-out fix's own gate 4
  (`eval_results/climbout_fix_20261201/README.md`): at R_COMM 100 the mean emergency response on `28a8ae8`'s code
  equals `91f002d`'s (546.0 s). With D265 / D266 the outer-search routes that `ab2a26b` used for the lane no longer pass
  the climb and fence checks in time. So `q3h` is not a second dispatch proof; that stays `q3e`
  (`eval_results/uavsim_q3e_partial_20261201/`, `35b0e74`).
- uav_11's slot heals 272.5 s later than on `ab2a26b`: the bridge drone's legs now stay inside the fence (D266).

`q3h`'s purpose in `uavsim` is therefore: all four §7 disturbances and D266's bridge-leg fence rule (two bridges, both
legs judged by `tools/uavsim_fence_check.py`) on the code handed in.

## Queued on the machine (1 Dec 19:37 IST)

- Folder `test/cdawn_q3h_28a8ae8/`: `git archive 28a8ae8` with the same path list as `test/cdawn_b100_28a8ae8/`,
  `COMMIT` `28a8ae8a8972…`, `chmod -R a+rX`. The 100 files of `cdawn`, `scenarios` and `tools` hash equal to the
  Mac's (per-file sha256, list hash `53cd53e2…edb2`).
- `inject_check.py` in the container on that folder with the machine's `test/scenarios/inject_q3r_ab.jsonl`:
  scheduled 7, applied 7, refused 0, pending 0.
- `q3h_wait.sh` started with `docker exec -d meity_uav_challenge bash /workspace/test/q3h_wait.sh` at 14:06:59 UTC;
  it waits for `b100 (28a8ae8) end` in `cdawn_runs/b100_28a8ae8_wait.log`, sleeps 60 s, then flies
  `q_flight.sh q3h params_r100.yaml inject_q3r_ab.jsonl 11 14 0.6869 4200 20 1200` (its schedule check runs after
  `uavsim up`). Log `cdawn_runs/q3h_flight.log`; start and end lines in `cdawn_runs/q3h_wait.log`. Lands about
  2 Dec 12:00–14:00 IST (estimate); it does not gate the morning send.

## Files

- `run.sh`: the dry run (the code tree it names was built from `28a8ae8` as above; not kept).
- `twin_q3h_28a8ae8.json`: the harness summary; `fence_q3h_28a8ae8.json`: `fence_watch`'s verdict.
- `events_disturbances.jsonl`: the disturbance, switch-off, bridge and emergency events of the flight.
- `inject_check.py`: runs an inject file through the real `cdawn.backends.uavsim.inject.Injector` on a stub runner and
  fails on any `inject_refused`.
- `q3h_wait.sh`: the waiter started in the organisers' container (copy of `test/q3h_wait.sh`).
