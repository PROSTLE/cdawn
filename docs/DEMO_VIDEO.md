# Demo video — working plan

**Plan in one line:** record the console replaying finished `uavsim` flights from their logs at ×20–×60
(`tools/replay_uavsim.py`), add a few twin-console shots for the live controls, and cut in real Gazebo pixels
(the drones' own camera frames, optionally a short clip of the Gazebo window); every shot captioned with its simulator.

Edit this file freely as the plan changes. Hand-in rules for the video: 03 S39, S59; the report's shot list it grew
from: 09 §4.

## How to record

- **A `uavsim` flight, replayed** (positions are exactly what the flight logged; nothing simulated):
  `python tools/replay_uavsim.py eval_results/uavsim_q_1km_20261127/q1 --speed 30 --from 1250 --console`
  The console opens at http://127.0.0.1:8781. On the 1 km forest it needs a few minutes to build the 3D world; the
  tool waits, then asks you to press Enter: start the screen recording, then press Enter. Enter again pauses.
  `--from` is mission time in seconds (the console's T+ clock). Panel buttons do nothing in a replay.
- **Live controls** (sliders, switch-off, R_COMM change): the twin console, `python -m cdawn.server`, in real time.
  Caption "twin".
- **Real Gazebo pixels:** the frames each site was decoded in, `<run>/mission_log/images/` of a `uavsim` run. They
  are still on the simulator machine (not copied into `eval_results/`): copy M1's folder to the Mac first.
- **Screen recording on the Mac:** Cmd-Shift-5, "Record selected portion", around the browser window.

## Shots

| # | Shot | Source | Caption (simulator, speed) | Status |
|---|---|---|---|---|
| 1 | Launch and form-up: the pivot line takes shape, link and search slots | M1 replay, from 0 s | `uavsim` M1, ×30 | ☐ |
| 2 | A site appears, is found and reported; time to the GCS | M1 replay | `uavsim` M1, ×30 | ☐ |
| 3 | A drone switched off mid-mission: detected, turn handed on, lands on its spot | `uavsim_panel_1km_20261126/flight2` replay, ~850 s | `uavsim`, ×20 | ☐ |
| 4 | Comms outage and bit errors; no false loss alarms; new emergency region turns the line | Q1 replay, ~1250 s | `uavsim` Q1, ×30 | ☐ |
| 5 | Battery limit dropped live: unwind, hand-overs, successor line | Q2 replay, ~250 s | `uavsim` Q2, ×30 | ☐ |
| 6 | Live sliders: BER, R_COMM 100 → 50, the plan restated | twin console | twin, ×1 | ☐ |
| 7 | What the drone saw: decoded marker frames | M1 `mission_log/images/` | `uavsim` camera | ☐ |
| 8 | End: report card, mission log download, `uavsim review` output | M1 replay end + terminal | `uavsim` M1 | ☐ |

## Notes

- Use only flights that pass every hard-constraint check (FLIGHTS_PENDING). Q4's first flight (12.79 m) is not for the
  video.
- Numbers on captions come from the flight's own check files (`eval_results/uavsim_*/<flight>/`), never typed by hand.
