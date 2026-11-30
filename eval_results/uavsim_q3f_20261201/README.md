# `uavsim` q3f: all four template disturbances at R_COMM 100 on `91f002d` (flown 30 Nov – 1 Dec 2026) — passes

**Every number here is `uavsim`** (the organisers' Gazebo + ArduPilot simulator, run on the university machine) unless
it says twin. Row `q3f` of [`docs/FLIGHTS_PENDING.md`](../../docs/FLIGHTS_PENDING.md): the Q3 re-fly on the
geofence-fixed hand-in code `91f002d` (07 D263), the first `uavsim` flight to carry every §7 disturbance and the
organisers' geofence together.

## Set-up

- Code `91f002d` (`test/cdawn_q3_91f002d/`, COMMIT file), `params_r100.yaml` (R_COMM 100, R_SAFE 20, T_MAX 20 min),
  1 km forest, fleet 24, team `hackatoons`, `policy.mode conveyor`, `--duration 4200`.
- Inject `inject_q3r_ab.jsonl` (copy here): comms outage 600–690 s; `fail_uav` `ardupilot_iris_gimbal_11` at 900 s
  (search slot 6.08); packet loss 0.2 at 1050–1200 s; emergency region (−300, −300) at 1300 s; `fail_uav`
  `ardupilot_iris_gimbal_9` (the gate link, slot 1.0) at 1500 s. Mission times; event times in `events.jsonl` are
  simulator times, mission time + 30.8 s (`t_start`).
- `q3f_wait.sh` started it 60 s after `q3r` was stopped: script 13:06:54 UTC 30 Nov, schedule check passed 13:12:54
  (11 slots, fleet 14, 0.6869, as the twin), runner 13:12:59 → 22:38:02 UTC (exit 0), packed 23:00:05 UTC.
  Mission end 2820.6 s simulator time, `all_home_after_line_end`.
- Archive `hackatoons_20261130T130654Z.tar.gz` (kept outside the repository, `../uavsim_runs/`), SHA-256
  `74141d273a80d35491ba13114e9f28c8676daa5dbb63b9bf3582cfe6340a1a40`, the same on the machine and on the Mac. The
  output folder with the mission log (camera frames, 118 MB) is `../uavsim_runs/q3f_20261130T130654Z/`.

## Checks (all pass)

| Check | Result | File |
|---|---|---|
| Hard constraints, every pose (`uavsim_bag_check.py --r-safe 20 --t-max-s 1200`) | exit 0; closest airborne pair **23.49 m** (gimbal_10 / gimbal_18 at 1543.3 s, both over the apron at x ≈ −613, a landing beside a take-off, 15.7 m and 23.5 m up); longest sortie 1161.4 s < 1200 s | `bag_check.json`, `q3f_flight.log` |
| Pads (`uavsim_pad_check.py`, H4) | PASS: 16 on their pads, 8 on their planned spots (2 switched off on their `switch_route_handed` spots, 6 outer-search land-outs), 0 failed | `pad_check.json` |
| Organisers' geofence, every pose (`tools/uavsim_fence_check.py`) | **0 drones outside**, 0.0 drone-s, exit 0 | `fence_check.json` |
| Mission log (`mission_log_check.py`) | OK, exit 0; 9 reports, each with its camera frame | `q3f_flight.log` |
| Injects | all 7 applied at their times (`disturbance` events), **0 `inject_refused`** | `events.jsonl.gz` |
| Twin-only safety events | 0 `collision`, 0 `separation_violation`, 0 `geofence_exit` events | `events.jsonl.gz` |

## Mission and disturbances

- **Sites:** 9 of 10 reported (markers 0, 1, 3–9; marker 2 not found), **7 inside 10 s** (two by store-and-forward,
  31.8 s and 35.7 s). Report packets 30 of 31 delivered (PDR 0.968). Twin dry run of the same inject on `91f002d`
  (`eval_results/geofence_20261130/`, run `ab`/`all`): 9 sites, 7 inside 10 s.
- **Comms outage 600–690 s:** GCS silent 90.2 s, `gcs_resumed` at once when it returned.
- **gimbal_11 off at 900 s:** `drone_lost_detected` `switched_off` (0.8 s silence); its line turn handed to gimbal_17
  0.4 s after; bridge ordered for gimbal_23 11 s after; the victim flew its `switch_off_route` to its planned spot.
- **Packet loss 0.2, 1050–1200 s:** on and off at their times.
- **Emergency (−300, −300) at 1300 s:** `emergency_task` at once; no line turn (`sweep_turn` `turn false`: the line's
  footprint is over it 350.5 s later, turning would take 385.5 s). First airborne drone within 50 m of the mark 340 s
  after it, within 20 m **464.5 s after it (mission time 1764.7 s)** (from the pose log). The twin dry run on `91f002d`
  gave 1765 s. This is the wait the emergency dispatch (`35b0e74`, 07 D264) shortens; `q3e` flies this same flight
  on it.
- **gimbal_9 (gate link) off at 1500 s:** detected after 0.6 s; bridge ordered for gimbal_20 11 s after.

## Files

`bag_check.json`, `pad_check.json`, `fence_check.json`, `events.jsonl.gz` (the runner's events, what
`tools/replay_uavsim.py` replays), `q3f_flight.log`, `q3f_20261130T130654Z_manifest.json`,
`q3f_20261130T130654Z_schedule.txt`, `tracks.png`, `q3f_wait.sh`, `inject_q3r_ab.jsonl`.
