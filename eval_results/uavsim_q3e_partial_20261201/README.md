# `uavsim` q3e (partial): the emergency dispatch on `35b0e74`, stopped at mission time 1751 s (1 Dec 2026)

**Every number here is `uavsim`** (the organisers' Gazebo + ArduPilot simulator, on the university machine) unless it
says twin. Row `q3e` of [`docs/FLIGHTS_PENDING.md`](../../docs/FLIGHTS_PENDING.md): `q3f`'s exact flight (same params,
same inject file) on `35b0e74`, which adds the emergency dispatch (07 D264) to `91f002d`.

**Stopped on purpose, not failed.** At 12:51 UTC 1 Dec the user gave the one `uavsim` slot left before the hand-in to
`b100` on the merged main `28a8ae8` (07 D265, D266). The waiter (PID 3686892), `q_flight.sh` (3823564) and the runner
(3828012) were stopped by PID, then `./bin/uavsim down` closed the run log and packed the archive. So there is no
mission end, no pad check and no mission-log check; the flight is kept as the dispatch's `uavsim` evidence.

## Set-up

- Code `35b0e74` (`test/cdawn_q3e_35b0e74/`, COMMIT file), `params_r100.yaml` (R_COMM 100, R_SAFE 20, T_MAX 20 min),
  1 km forest, fleet 24, team `hackatoons`, `--duration 4200`, inject `inject_q3r_ab.jsonl` (copy here, as `q3f`).
- Started by `q3e_wait.sh` 60 s after `b100` ended: 07:43:50 UTC 1 Dec; schedule check passed (11 slots, fleet 14,
  0.6869). Stopped 12:51 UTC at simulator time about 1782 s (mission time about 1751 s; `t_start` 30.8 s).
- Archive `hackatoons_20261201T074351Z.tar.gz` (outside the repository, `../uavsim_runs/`), SHA-256
  `89fbf971b8d9e78bfe774fea54292d3de407c60db5af6a8985973957f74e2c55`, the same on the machine and on the Mac.

## Checks over the part flown

| Check | Result | File |
|---|---|---|
| Hard constraints, every pose to 1781.8 s (`uavsim_bag_check.py --r-safe 20 --t-max-s 1200`) | exit 0; closest airborne pair **24.36 m** (gimbal_0 / gimbal_22 at 636.3 s over the apron); longest sortie 1161.6 s < 1200 s | `bag_check.json` |
| Organisers' geofence, every pose (`tools/uavsim_fence_check.py`) | **0 drones outside**, exit 0 | `fence_check.json` |
| Injects | all applied at their times (outage 600–690 s, gimbal_11 off 900 s, loss 0.2 1050–1200 s, region 1300 s, gimbal_9 off 1500 s), 0 `inject_refused` | `events.jsonl.gz` |

## The emergency dispatch against `q3f` (same flight on `91f002d`)

- Mark (−300, −300) at mission time 1300.1 s (simulator 1330.9 s): `emergency_task` at once.
- 21.6 s later `emergency_dispatch` `dispatched true`: **gimbal_18** sent, the line's footprint due over the region
  329 s later.
- From the pose log, first airborne drone after the mark within 50 m / 20 m of it:

| Flight | Code | Within 50 m | Within 20 m |
|---|---|---|---|
| `q3e` | `35b0e74` | gimbal_18, **119.2 s** after the mark | gimbal_18, **122.5 s** after the mark |
| `q3f` | `91f002d` | gimbal_5, 340.3 s after | gimbal_6, **464.6 s** after |

So the dispatch cuts the wait for the new region from about 465 s to about 123 s in `uavsim`. The twin's gate 4 on
the same inject gave 1588 s against 1765 s mission time for the first drone within 20 m; here the dispatch fired
earlier (mission 1321.7 s against the twin's 1480 s). The merged main `28a8ae8` keeps the dispatch unchanged and adds
D265 / D266 (twin gates in `eval_results/climbout_fix_20261201/`).

## Files

`bag_check.json`, `fence_check.json`, `events.jsonl.gz`, `q3e_flight.log`, `q3e_wait.log`,
`q3e_20261201T074351Z_manifest.json`, `q3e_20261201T074351Z_schedule.txt`, `inject_q3r_ab.jsonl`.
