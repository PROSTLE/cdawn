# Q4 in `uavsim`: overlap apron, R_SAFE 15, R_COMM 100 (FLIGHTS_PENDING fly row 4)

Flown on code `1547526` from `test/cdawn_q4_1547526/`, 2026-11-28 17:28 UTC to 2026-11-29 04:08 UTC.
Command: `q_flight.sh q4 params_r100_rs15.yaml - 12 16 0.7523 4200 15 1200`. Archive (outside the repo):
`../uavsim_runs/hackatoons_20261128T172832Z.tar.gz`, sha256 `9516df13…5b02f`. Full judge output: `q4_flight.log`
(this folder); track map: `tracks.png`.

| Check (`uavsim`) | Result |
|---|---|
| Schedule check | passed: 12 slots, fleet 16, 0.7523, roster as the twin's |
| Separation (`uavsim_bag_check.py --r-safe 15`) | **FAIL: 12.79 m** < 15 (`gimbal_0` / `gimbal_10`, t = 3150 s) |
| Longest sortie | 1159.1 s (`gimbal_7`), under T_MAX 1200 s |
| Landings (H4) | pass: 22 on their pads, 2 on their planned spots, 0 failed |
| Sites reported | 10 of 10 (first 632.9 s, last 2554.5 s); `mission_log_check` OK |
| Mission end | 3365.5 s, `all_home_after_line_end` |
| Telemetry delivery | 0.9976 (76 374 of 76 560) |

**The breach** (from `events.jsonl`, our own log): after the line ended, both drones were `RETURNING` at the 40 m
return height. `gimbal_10` was hovering at about (-514, 43); `gimbal_0` flew in from the east along the same line to
the same point and `gimbal_10` started moving off only at about 3147 s, so the gap closed to 12.8 m at about
3150 s. It is two returning drones meeting at the apron entry, not a take-off beside a landing. The twin's dry run
on the same code gave 18.97 m closest (twin), so this is the kind of result only `uavsim` shows (07 D72).
Q4 does not pass: separation below R_SAFE is a hard constraint.
