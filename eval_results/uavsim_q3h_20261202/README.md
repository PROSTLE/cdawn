# `uavsim` q3h: q3f's exact flight on the hand-in flight code `28a8ae8` (flown 2 Dec 2026) — passes

**Every number here is `uavsim`** (the organisers' Gazebo + ArduPilot simulator, run on the university machine) unless
it says twin. Row `9e` of [`docs/FLIGHTS_PENDING.md`](../../docs/FLIGHTS_PENDING.md): all four template disturbances
and the organisers' geofence on the flight code handed in (the submitted commit `9a820cc` differs from `28a8ae8` only in
the console and the replay tool, SUBMISSION_PLAN §2).

## Set-up

- Code `28a8ae8` (`test/cdawn_q3h_28a8ae8/`, `git archive 28a8ae8`, COMMIT `28a8ae8a8972ab985742b2ec6d3539feae6d6d4a`;
  the run's `provenance` event names the same commit). `params_r100.yaml` (R_COMM 100, R_SAFE 20, T_MAX 20 min),
  1 km forest, fleet 24, team `hackatoons`, `policy.mode conveyor`, `--duration 4200`.
- Inject `inject_q3r_ab.jsonl` (copy here; byte-identical to the machine's and to q3f's): comms outage 600–690 s;
  `fail_uav` `ardupilot_iris_gimbal_11` at 900 s; packet loss 0.2 at 1050–1200 s; emergency region (−300, −300) at
  1300 s; `fail_uav` `ardupilot_iris_gimbal_9` (the gate link) at 1500 s. Mission times; event times are simulator
  times, mission time + 30.9 s.
- `q3h_wait.sh` started it 60 s after `b100` on `28a8ae8` ended: script 21:46:01 UTC 1 Dec, schedule check passed
  21:51:59 (11 slots, fleet 14, 0.6869), runner exit 0 at 06:30:00 UTC 2 Dec, packed and checked 06:53:03 UTC (9 h 7 min
  wall). Mission end 2881.6 s simulator time, `all_home_after_line_end`.
- Archive `hackatoons_20261201T214601Z.tar.gz` (kept outside the repository, `../uavsim_runs/`; `archive.txt`), SHA-256
  `ec482dc843507edca9d2bc58cc74044541d41dd3b666dc0ed61f7c8718bb3d5b`, the same on the machine and on the Mac. The
  output folder with the mission log is `../uavsim_runs/q3h_20261201T214601Z/`.

## Checks (all pass)

| Check | Result | File |
|---|---|---|
| Hard constraints, every pose (`uavsim_bag_check.py --r-safe 20 --t-max-s 1200`) | exit 0; closest airborne pair **24.96 m** (gimbal_1 / gimbal_13 at 542.2 s over the apron, 45.2 m and 20.3 m up); longest sortie 1161.5 s < 1200 s; every drone on the ground at the end | `bag_check.json`, `q3h_flight.log` |
| Pads (`uavsim_pad_check.py`, H4) | PASS: 18 on their pads, 6 on their planned spots (2 switched off on their `switch_route_handed` spots, 4 outer-search land-outs), 0 failed | `pad_check.json` |
| Organisers' geofence, every pose (`tools/uavsim_fence_check.py`) | **0 drones outside**, 0.0 drone-s, exit 0 (both bridge drones' legs included, D266) | `fence_check.json` |
| Mission log (`mission_log_check.py`) | OK, exit 0; 9 reports, each with its camera frame | `q3h_flight.log` |
| Injects | all 7 applied at their times (`disturbance` events), **0 `inject_refused`** | `events.jsonl.gz` |
| Twin-only safety events | 0 `collision`, 0 `separation_violation`, 0 `geofence_exit` events | `events.jsonl.gz` |

## Mission and disturbances

- **Sites:** 9 of 10 reported (markers 0, 1, 3–9; marker 2 not found, as in q3f and both `b100`s), **9 inside 10 s**
  (q3f: 7). Report packets 27 of 28 delivered (PDR 0.964).
- **Comms outage 600–690 s:** GCS silent 90.2 s, `gcs_resumed` at once when it returned.
- **gimbal_11 off at 900 s:** `drone_lost_detected` `switched_off` (0.8 s silence); its switch-off route handed 0.6 s
  after (lands on its planned spot); no bridge drone free for 84 s (7 `bridge_none`), then a bridge ordered for
  gimbal_18 (launch 1178.2 s, down 1513.3 s; legs inside the fence).
- **Packet loss 0.2, 1050–1200 s:** on and off at their times.
- **Emergency (−300, −300) at 1300 s:** `emergency_task` at once; no line turn (`sweep_turn` `turn false`, line over it
  350.5 s later, 385.5 s turned). **Emergency dispatch** 198.6 s after the mark (simulator 1529.6 s, right after
  gimbal_18's bridge landed): gimbal_17, launch 1542 s, `eta_s` 134.7. From the pose log: first airborne drone within
  50 m of the mark **294.0 s** after it and within 20 m **297.6 s** after it (gimbal_17 at 70 m), directly over it
  (0.1 m) 333.3 s after it.
  - Side by side (all `uavsim`, same inject): q3f on `91f002d` (no dispatch) **464.6 s**; q3e on `35b0e74` (partial,
    stopped at mission ≈ 1751 s) **122.5 s**; q3h on `28a8ae8` **297.6 s**.
  - The twin dry run on `28a8ae8` (`eval_results/q3h_twin_20261201/`) had **no** dispatch here (line sooner); in
    `uavsim` the dispatch fired. The twin's emergency gate on `28a8ae8` (`eval_results/climbout_fix_20261201/`) also
    showed no gain at R_COMM 100; this flight is the one record of a gain at R_COMM 100 on the hand-in code.
- **gimbal_9 (gate link) off at 1500 s:** detected after 0.4 s; switch-off route handed 0.8 s after; bridge ordered for
  gimbal_23 11 s after (launch 1565.3 s, down 2493.0 s); GCS link back after 2.0 s (`gcs_resumed`).

## Files

`bag_check.json`, `pad_check.json`, `fence_check.json`, `events.jsonl.gz` (what `tools/replay_uavsim.py` replays),
`q3h_flight.log`, `q3h_wait.log`, `q3h_wait.sh`, `inject_q3r_ab.jsonl`, `q3h_20261201T214601Z_manifest.json`,
`q3h_20261201T214601Z_schedule.txt`, `tracks.png`, `archive.txt`.
