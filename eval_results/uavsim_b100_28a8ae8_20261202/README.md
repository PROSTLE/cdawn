# `uavsim` b100 on the hand-in flight code `28a8ae8` (flown 1–2 Dec 2026) — passes

**Every number here is `uavsim`** (the organisers' Gazebo + ArduPilot simulator, run on the university machine). Row
`9d` of [`docs/FLIGHTS_PENDING.md`](../../docs/FLIGHTS_PENDING.md): **the hand-in log**, the organisers' default
R_COMM 100 with no disturbance, on the flight code handed in. The submitted commit (`9a820cc`, SUBMISSION_PLAN §2)
differs from `28a8ae8` only in the console and the replay tool.

## Set-up

- Code `28a8ae8` (`test/cdawn_b100_28a8ae8/`, `git archive 28a8ae8`, COMMIT `28a8ae8a8972ab985742b2ec6d3539feae6d6d4a`;
  `cdawn`, `scenarios`, `tools` hash equal to the Mac's; the run's `provenance` event names the same commit).
  `params_r100.yaml` (R_COMM 100, R_SAFE 20, T_MAX 20 min), 1 km forest, fleet 24, team `hackatoons`,
  `policy.mode conveyor`, `--duration 4200`, no inject.
- `b100_28a8ae8_run.sh` started it right after `q3e` was stopped: script 12:59:10 UTC 1 Dec, schedule check passed
  13:04:55 (11 slots, fleet 14, 0.6869), runner exit 0 at 21:22:47 UTC, packed and checked 21:44:46 UTC (8 h 46 min
  wall). Mission end 2819.5 s simulator time, `all_home_after_line_end`.
- Archive `hackatoons_20261201T125910Z.tar.gz` (kept outside the repository, `../uavsim_runs/`; `archive.txt`), SHA-256
  `70b06c444dc48d0d08e3199e1a05bfde26ca9e9544348a16f14f2b9f1137073b`, the same on the machine and on the Mac. The
  output folder with the mission log is `../uavsim_runs/b100_20261201T125910Z/`.

## Checks (all pass)

| Check | Result | File |
|---|---|---|
| Hard constraints, every pose (`uavsim_bag_check.py --r-safe 20 --t-max-s 1200`) | exit 0; closest airborne pair **24.94 m** (gimbal_1 / gimbal_13 at 541.2 s over the apron, 45.2 m and 20.4 m up); longest sortie 1161.4 s < 1200 s; every drone on the ground at the end | `bag_check.json`, `b100_flight.log` |
| Pads (`uavsim_pad_check.py`, H4) | PASS: 18 on their pads, 6 on their planned spots (outer-search land-outs), 0 failed | `pad_check.json` |
| Organisers' geofence, every pose (`tools/uavsim_fence_check.py`) | **0 drones outside**, 0.0 drone-s, exit 0 | `fence_check.json` |
| Mission log (`mission_log_check.py`) | OK, exit 0; 9 reports, each with its camera frame | `b100_flight.log` |
| Twin-only safety events | 0 `collision`, 0 `separation_violation`, 0 `geofence_exit` events | `events.jsonl.gz` |

## Mission

- **Sites:** 9 of 10 reported (markers 0, 1, 3–9; marker 2 not found, as in the first `b100` and `q3f`).
- **8 of 9 within 10 s** of detection. Marker 7 was seen by gimbal_18 (outer search) at 1775.8 s and reached the GCS
  at 1962.9 s (**187.1 s**, stored and sent when the drone was back in relay range, via gimbal_13 and gimbal_0). The
  first `b100` on `35b0e74` had 9 of 9 within 10 s.

## Compared with the first `b100` (`35b0e74`, `../uavsim_b100_20261201/`)

| | `35b0e74` | `28a8ae8` |
|---|---|---|
| Sites reported | 9 of 10 | 9 of 10 |
| Within 10 s | 9 | 8 |
| Closest airborne pair | 24.77 m | 24.94 m |
| Longest sortie | 1161.5 s | 1161.4 s |
| Pads / spots | 19 / 5 | 18 / 6 |
| Drones outside the fence | 0 | 0 |
| Mission end (sim time) | 2839.3 s | 2819.5 s |

## Files

`bag_check.json`, `pad_check.json`, `fence_check.json`, `events.jsonl.gz` (what `tools/replay_uavsim.py` replays),
`b100_flight.log`, `b100_20261201T125910Z_manifest.json`, `b100_20261201T125910Z_schedule.txt`, `tracks.png`,
`archive.txt`.
