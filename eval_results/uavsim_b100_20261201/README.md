# `uavsim` b100: undisturbed R_COMM 100 on `35b0e74` (flown 1 Dec 2026) — passes

**Every number here is `uavsim`** (the organisers' Gazebo + ArduPilot simulator, run on the university machine). Row
`b100` of [`docs/FLIGHTS_PENDING.md`](../../docs/FLIGHTS_PENDING.md): the hand-in log, the organisers' default
R_COMM 100 with no disturbance.

## Set-up

- Code `35b0e74` (`test/cdawn_b100_35b0e74/`, COMMIT file): `91f002d` + the emergency dispatch (07 D264), which with no
  mark decides exactly as `91f002d`. `params_r100.yaml` (R_COMM 100, R_SAFE 20, T_MAX 20 min), 1 km forest, fleet 24,
  team `hackatoons`, `policy.mode conveyor`, `--duration 4200`, no inject.
- `b100_wait.sh` started it 60 s after `q3f` ended: script 23:01:49 UTC 30 Nov, schedule check passed 23:07:33 (11 slots,
  fleet 14, 0.6869), runner exit 0 at 07:20:07 UTC 1 Dec, packed 07:42 UTC. Mission end 2839.3 s simulator time,
  `all_home_after_line_end`.
- Archive `hackatoons_20261130T230150Z.tar.gz` (kept outside the repository, `../uavsim_runs/`), SHA-256
  `178ee33bcb40f623a2c4f1d557dc48d7492643a5653025521f6cdb9327acf5b7`, the same on the machine and on the Mac. The
  output folder with the mission log is `../uavsim_runs/b100_20261130T230149Z/`.
- Not flown on the merged main `28a8ae8` (07 D265 climb-out, D266 bridge legs inside the geofence): that code changes
  launch timing at R_SAFE 20, so this log is `35b0e74`'s.

## Checks (all pass)

| Check | Result | File |
|---|---|---|
| Hard constraints, every pose (`uavsim_bag_check.py --r-safe 20 --t-max-s 1200`) | exit 0; closest airborne pair **24.77 m** (gimbal_0 / gimbal_16 at 636.8 s over the apron, 17.3 m and 22.5 m up); longest sortie 1161.5 s < 1200 s; every drone on the ground at the end | `bag_check.json`, `b100_flight.log` |
| Pads (`uavsim_pad_check.py`, H4) | PASS: 19 on their pads, 5 on their planned spots (outer-search land-outs), 0 failed | `pad_check.json` |
| Organisers' geofence, every pose (`tools/uavsim_fence_check.py`) | **0 drones outside**, 0.0 drone-s, exit 0 | `fence_check.json` |
| Mission log (`mission_log_check.py`) | OK, exit 0; 9 reports, each with its camera frame | `b100_flight.log` |
| Twin-only safety events | 0 `collision`, 0 `separation_violation`, 0 `geofence_exit` events | `events.jsonl.gz` |

## Mission

- **Sites:** 9 of 10 reported (markers 0, 1, 3–9; marker 2 not found, as in `q3f`), all 9 within 10 s of detection.
  Report packets 30 of 30 delivered.

## Files

`bag_check.json`, `pad_check.json`, `fence_check.json`, `events.jsonl.gz` (what `tools/replay_uavsim.py` replays),
`b100_flight.log`, `b100_20261130T230149Z_manifest.json`, `b100_20261130T230149Z_schedule.txt`, `tracks.png`.
