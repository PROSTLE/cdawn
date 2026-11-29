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
  are on the simulator machine, not in `eval_results/`. M1's 48 frames are copied to
  `../uavsim_runs/m1_20261128T025936Z_mission_log/images/` (2026-11-29); copy Q7's the same way once it lands.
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

## Suggestions (2026-11-29, for the order and what to say)

**Story order.** The template asks the video to show "at least one disturbance and the swarm's recovery" (§13.4), and
the report leads with results under disturbance (§1). So: a short set-up, then the swarm working, then the
disturbances as the centre of the video, then safety, then the second world, then the numbers.

| # | Segment | Source | Why it is there |
|---|---|---|---|
| 0 | Title (10 s): team, one sentence on what the swarm does, "every shot is the organisers' `uavsim`, 1 km forest, unless it says twin" | slide | sets the honest frame at once |
| 1 | Set-up (20–30 s): the organisers' Docker stack (Gazebo + ArduCopter, 24 drones) on a GPU workstation; each flight runs about 10 h, so we replay it from its own logs at ×30 | Gazebo window or `uavsim up` + the replay tool's start | shows it is their simulator and that the replay is a log, not an animation |
| 2 | Launch and form-up, the relay line to the GCS | **Q7** replay (the hand-in flight; until it lands, M1) | the hand-in commit's own flight |
| 3 | A site appears, is found, reported; time to the GCS | Q7 replay | mission completion (25 %) |
| 4 | **Comms outage, bit errors, new emergency region**: no false loss alarms, the line turns | Q1 replay, about 1250 s | three of the four §7 disturbances in one flight |
| 5 | **Two drones switched off**: detected, refill launched, the gate link refilled, recovery time on screen | Q3 replay (after it lands) | UAV failure and recovery: fault recovery (15 %), relay and roles (20 %) |
| 6 | Live parameter change: battery limit dropped or raised, hand-overs, new line | Q2 or Q5 replay | the evaluators change parameters (S22) |
| 7 | The control panel: switch-off, bit-error slider, R_COMM live | twin console, captioned twin | the panel S25 requires |
| 8 | Safety: landings on pads, closest pair on screen | Q7 / Q4 re-fly replay | safety (10 %) |
| 9 | What the drone saw: decoded marker frames | Q7 `mission_log/images/` | real Gazebo pixels |
| 10 | Same code, 500 m forest (15–20 s) | R1 replay (after it lands) | no hardcoding, second world; labelled 500 m |
| 11 | Close: results table (1 km `uavsim` flights + twin mean ± std), mission log check OK | slide + terminal | the numbers the report gives |

**About the university machine.** Say it in one line ("the organisers' simulator in its Docker container on a GPU
workstation, run remotely") and move on. The judges care that it is their stack; how we reach it scores nothing.
Never show the machine's address, the login, the VPN window, or terminal prompts and paths that contain a username.
Crop the terminal or set a plain prompt before recording. The university's name stays out of the repository (CLAUDE.md §5).

**Length:** aim for 4–6 minutes (estimate; the organisers set no length in 03). Captions carry the simulator and the
replay speed on every shot.

**Replay badge.** The console shows "UAVSIM LIVE" during a replay. Caption every replayed shot "`uavsim`, replayed
from its log at ×30" so nobody takes it for a live run.
