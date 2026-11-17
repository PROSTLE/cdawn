# B08 · The conveyor's first flight in the organisers' simulator (8 drones)

Status: **reviewed 2026-11-17: accepted with follow-ups** (07 D105; `## Review` at the bottom) · written 2026-11-17 by the reviewer (07 D102) · plan step **W2.7**
in [05](../05_PLAN.md) (step 1 of brief B05, brought forward) · machine: **the simulator machine**
(campus network; not 00:00–06:00; Docker only) · runs in parallel with brief B02's fifth session.

Read first: `CLAUDE.md` (§3.1 and §5 above all), `docs/STATUS.md`, `docs/10_UAVSIM_BACKEND.md`,
"Worker progress and handoff" in [B03](B03_apron_and_fleet_scaling_in_uavsim.md) (its working
rules for the machine apply here unchanged), then this file.

**Files this brief owns:** `cdawn/backends/uavsim/runner.py` (the conveyor hook only),
`tools/uavsim_bag_check.py` (the additions below), a new `tools/uavsim_conveyor_check.py` if you
need one, `eval_results/uavsim_conveyor_<yyyymmdd>/`, `docs/10` (a paragraph). **Do not edit**
`cdawn/autonomy/`, `cdawn/twin/`, `cdawn/eval/` or their tests: brief B02's worker is changing them
at the same time. If the flight shows a fault there, report it (below); do not patch it here. If a
B03 session is using the machine or `runner.py`, agree the order with the user first: one flight at
a time.

---

## Why now

The conveyor line is the design the entry rests on, and everything known about it comes from our
own simulator: at fixed parameters, eleven flights with no pair closer than 24.99 m and 97–98 %
connected at `R_COMM` 75 and 100 (`eval_results/b02_review4_20261117/flights.md`). **Our simulator
never signs off separation or timing** (CLAUDE.md §3.1): the last time the two were compared it
showed no breach where the organisers' simulator showed 9.3 m. The plan had the conveyor's first
flight here on about 23 Nov. That is too late to find out that an ArduCopter cannot keep a clock
schedule. A flight there takes hours of wall time and the machine is off at night, so few can be
flown before 02 Dec; the first one should be this week, half-finished.

**What the conveyor asks of the airframe that only this simulator can answer:**
1. Being at a scheduled point at a scheduled time: in the twin a drone is 1.2 m (median) from its
   point on station and up to 6 m on a leg; up to 29 m for about 12 s at each turn of the sweep.
2. Two layers 25 m apart, a returning drone passing straight over the gate drone.
3. A climb out of the last slot, a flight home and a descent on the apron's schedule, with the
   45 s landing budget B03 measured.
4. A sortie planned to end 35 s inside `T_MAX_BATTERY`.

## What to fly

**Eight drones, `R_COMM` 100, `T_MAX_BATTERY` 10 min, `R_SAFE` 20, about 25 simulated minutes.** Not
fewer and not `R_COMM` 50: with 4 drones the analyser finds no line at any setting, and with 6 or 8
none at `R_COMM` 50 (`formation.design`, reason `fleet`). With these values it gives 5 slots (4 link
and 1 search), a rotation period of 86.0 s and a fill period of 69.9 s. **This exact case has been
flown in the twin**, as the reference: 19 sorties in 1500 s, longest 565.4 s, closest pair 25.02 m,
no hard-constraint event, 99.7 % connected
(`eval_results/b02_review4_20261117/small_fleet/README.md`). At 8 drones the simulator ran at 0.67 of
real time in B03's test (all airborne), so expect about 40 minutes of wall time.

1. **The hook** (`cdawn/backends/uavsim/runner.py`). When the scenario's `policy.mode` is `conveyor`,
   build the schedule as the twin does and attach it to every agent
   (`cdawn/twin/sim.py`, the block under "brief B02 step 3": `schedule_from_scenario(sc, manifest,
   r_comm, r_safe, t_max)` then `agent.attach_conveyor(schedule)`), and take `policy.mode` from an
   override on the command line so the scenario file's default stays `frontier`. The schedule's
   time is the runner's mission time: say in the Result what that clock is and how far apart two
   drones' idea of it can be.
2. **Ending the run with every drone on its pad.** Launches are on the clock, so `--launch-until`
   does nothing for conveyor agents today. If brief B02's end rule has landed on `main` (its
   Progress note says so), use it. If not, make `--launch-until` withhold further turns from drones
   on their pads; every drone already flying then leaves at its own scheduled exit and lands in its
   own landing window, which is the normal schedule and needs nothing new. Say which you used.
3. **Dry run first, in the twin, on this machine or any other:**
   `python eval_results/b02_review4_20261117/small_fleet/fly_small.py --fleet 8 --rcomm 100
   --tmax-min 10 --duration 1500` must reproduce the reference row. Then one drone-free start of
   the runner with the hook (schedule printed, no take-off) before the real flight.
4. **The flight**, detached inside the container (CLAUDE.md §5), with a `params.yaml` holding the
   three values above. Launches stop at about 1000 s; the run ends when the last drone is down.
   Copy the archive to `../uavsim_runs/` on the Mac as B03 does.
5. **If the first flight breaches or cannot be completed**, that is a result: stop the flight, keep
   the archive, and report. One more attempt is allowed after a fix that lies in the files this
   brief owns (the hook, a parameter of the run); not after a change to the autonomy.

## What to measure and report (this is the deliverable)

From the pose log (`tools/uavsim_bag_check.py <archive> --r-safe 20 --t-max-s 600`, extended as
needed) and our own event log, each beside the twin's reference value:

| Quantity | Twin reference | How |
|---|---|---|
| closest airborne pair, and where (on the line, at the gate, at the apron, between layers) | 25.02 m | pose log |
| longest sortie; sorties over 600 s | 565.4 s; 0 | pose log |
| distance of each drone from its scheduled point, by schedule phase: median, 95 %, maximum; and the worst at a turn of the sweep | station 1.2 m median; turn up to 29 m (at 14 slots) | poses against `Schedule.where`; `eval_results/b02_review4_20261117/recompute.py` does this for the twin's log and is the pattern |
| lag behind the schedule in seconds (distance ÷ scheduled speed) on station and on a slide | about 0.5 s (the planned dead time) | same |
| arrival over the pad → disarmed, per landing | 45 s budget; B03 measured 34.25–37.0 s scripted | pose log, `tools/uavsim_landing_times.py` |
| take-off command → at the waiting point | `takeoff_s` 19.0 s | event log and poses |
| height held on each layer: spread about 20 m and about 45 m | not modelled | pose log |
| share of airborne time with a route to the mast, from poses alone at `R_COMM` 100 | 99.7 % | add `--r-comm R --gcs X Y Z` to `uavsim_bag_check.py` (B05 step 1 asks for the same) |
| real-time factor | 0.67 expected | runner log |
| every drone on its pad at the end, and the offsets | | `tools/uavsim_pad_check.py` |

**There is no pass mark on these numbers.** They are the first measurement of the design where it
is scored; a pair below `R_SAFE` or a sortie over the limit is the most valuable thing this brief
can find, and it is reported as found, never tuned away. What must hold is only that the flight is
real and judged honestly: the archive is kept whatever it shows, with its SHA-256.

## Rules

- CLAUDE.md §3: never edit the organisers' repositories, world or logging; never issue RTL; fair
  play; no typed world values. The machine's address, login and the university's name never go
  into the repository.
- Do not change the autonomy to make this flight pass. A fault in `cdawn/autonomy` goes to brief
  B02's worker as a description that can be reproduced in the twin (which drone, which phase, how
  far off, the archive), written into this brief's Result and into "What does not" in STATUS.
- Nothing from this flight is a result for the report until a reviewer has re-run the pose-level
  checks on the archive.
- You decide alone every detail above. Stop and ask the user only for access to the machine.

## Report back

`## Result` at the bottom of this file: the commit flown, the commands, the archive and its
SHA-256, the table above filled in, the list of differences between the twin and the real fleet
with a guess at the cause of each (labelled as a guess), what the autonomy must change, and whether
a larger chain (the analyser's fleet at `R_COMM` 100 is 18) looks flyable. Records as usual: 06 §D,
07, 05 (◐), STATUS. Status **done, awaiting review**.

## Progress

Worker, 2026-11-17 (Mac, simulator machine free: B03's queue ended with `ALL_DONE`).

- **Steps 1–2 done** (07 D103): the hook in `cdawn/backends/uavsim/runner.py`. `--policy-mode conveyor`
  attaches the twin's schedule with its clock origin at `t_start` (the runner's clock at the end of
  `connect()`); `--duration` and `--launch-until` then count from `t_start`; after `--launch-until` a
  drone on its pad gets no further turn (`conveyor_turn_withheld`). B02's end rule is not on `main`.
  `--schedule-only` prints the schedule and stops. Tests: `tests/test_uavsim_conveyor_hook.py`.
- Steps 3–5 done the same day: dry run, schedule-only start, the flight; Result below.

## Result

Worker, 2026-11-17 09:00–13:30 IST, one session on the Mac driving the simulator machine. Status:
**done, awaiting review.** Evidence: [`eval_results/uavsim_conveyor_20261117/`](../../eval_results/uavsim_conveyor_20261117/README.md)
(its README has every command and file).

**Flown:** commit `0a6c27f` (07 D103). Step 2 used the runner's own cut-off (B02's end rule was not
on `main`): after `--launch-until` a drone on its pad gets no further turn. Commands, on the machine,
detached (`b08_flight.sh`): `uavsim up b03_fleet8_headless.yaml`, then `python3 -m
cdawn.backends.uavsim.runner --params b08_params.yaml --policy-mode conveyor --schedule-only`, then the
same with `--launch-until 1000 --duration 2400`, then `uavsim down`, review, pad and bag checks. On
the Mac: `tools/uavsim_bag_check.py <archive> --r-safe 20 --t-max-s 600 --r-comm 100 --gcs -365 0 10
--layers 20,45 --top 8` and `tools/uavsim_conveyor_check.py <archive> flight/events.jsonl.gz
--manifest … --params …`. **Archive** `../uavsim_runs/cdawn_20261117T033206Z.tar.gz`, SHA-256
`f828ba382b9c90ec281b6b41f28ec6a8d93011d1322d721c01f3c62381808cf6`.

**Step 3:** the twin's flight re-flown on the Mac reproduces the reference row exactly; the
schedule-only start on the machine gave 5 slots (4 link, 1 search), period 86.0 s, fill 69.86 s.

**The clock (step 1):** the schedule runs on the runner's mission time, simulation seconds since the
end of `connect()` (`t_start` 18.79 s of SITL time here). The runner's clock is the latest SITL time
over the eight links; the drones' own clocks differed by 0.20 s median, 0.24 s at most, over the
flight. All agents run in one process on that one clock, so here they never disagree; on separate
computers each drone would be off by up to that spread. The judges' pose log runs 0.12 s behind it.

| Quantity | Twin | `uavsim` |
|---|---|---|
| closest airborne pair, where | 25.02 m, between layers | **23.56 m, at the gate** (drone 0 waiting, drone 7 in slot 1), mission 643.1 s; next 25.05 m between layers. None below 20 m |
| longest sortie; over 600 s | 565.4 s; 0 | **553.25 s; 0** (13 sorties) |
| from the scheduled point, median / 95 % / max (m) | station 0.65 / 3.85 / 27.03; take-off 1.39 / 3.76 / 6.46; wait 0.00 / 0.39 / 2.67; climb 1.54 / 8.13 / 13.14 | station 0.14 / 5.61 / 31.09; **take-off 13.32 / 20.77 / 53.3**; wait 0.01 / 2.10 / 48.7; climb 1.51 / 7.25 / 20.57; enter, home, descend ≤ 1.75 / 7.32 / 1.03 max |
| worst at a turn of the sweep | up to 29 m (14 slots) | 95 % 15.34, max 24.78 m (31.09 m station worst, at a turn) |
| lag behind the schedule | about 0.5 s planned | station mean 0.28 s (95 % 2.25, max 5.01); slide mean 0.23 s (95 % 1.35, max 8.16) |
| landing | 45 s budget; scripted 34.25–37.0 s | **descent start → disarm 27.36 s median, 27.86 s max**; touchdown 0.08–0.35 s before plan; drones wait over the pad 47–59 s first, as scheduled |
| take-off | `takeoff_s` 19.0 s | **arming → velocity control 7.0–9.0 s (15.1 s first)**; command → waiting point 14.8–20.8 s; there 2.75 s early to 4.37 s late |
| height on the layers | not modelled | 20 m: 19.97–20.02 (5–95 %), 17.82–21.30; 45 m: 45.00–45.10, 44.85–47.34 |
| route to the mast, from poses | 99.7 % | **94.3 %** overall; 99.7–100 % until the cut-off at 1000 s, **69.7 % after 1100 s** |
| real-time factor | 0.67 expected | **0.34** (1530 s in 76.5 wall min) |
| every drone home | 1 of 8 (no end) | **8 of 8 on own pads, ≤ 0.02 m** |

**Differences between the twin and the real fleet** (causes are guesses unless traced):
1. **Take-off runs late, then overshoots** (traced, `gate_encounter.txt`). The schedule climbs from the
   turn's time; ArduCopter needs 7–9 s from arming to velocity control (GUIDED, arm, `NAV_TAKEOFF`, the
   5 m hand-off). Entrants chase the schedule at full speed: on turn 9 drone 0 overshot the waiting
   point by 7.5 m towards the line, and the waiting point is 26.0 m from slot 1 by design: **23.56 m**
   to drone 7. The twin starts the climb at once.
2. **Turns:** up to 24.8 m (95 % 15.3 m) off the schedule at a turn of the sweep, near the twin's 27 m.
   Guess: the same chase at a corner.
3. **Landing is 17 s inside its budget**: 27.4–27.9 s from descent start to disarm against 45 s (B03's
   45 s timed from over the pad; here the drone is already there).
4. **Connectivity collapses as the run ends**: 69.7 % after 1100 s, with 5 false "drone lost" alarms
   (1210–1353 s). Launches stopped and nothing ordered the chain home (no end rule on `main`).
5. **The simulator is slower than B03's figure**: 0.34, not 0.67, because 2–3 drones sit on their pads
   (B03's fit predicts this).

**What the autonomy must change** (to brief B02; each can be reproduced in the twin by giving the
take-off ArduCopter's 7–9 s arm-to-air delay):
- start a turn's arming that much before its take-off time, or put it in `takeoff_s`;
- approach the waiting point at a speed it can stop from in the distance left, as 07 D79 does for
  other points, or put the waiting point further from slot 1 than 26 m (25 m planned + 1 m);
- the end rule (B02 step 2), so the chain does not unwind from the mast end;
- `apron.landing_budget_s` can fall towards 34 s (27.86 s worst + 20 %, B03's rule); that widens the
  line at `R_COMM` 50, where the apron is the limit.

**A larger chain** (the analyser's 18 at `R_COMM` 100): flyable for wall time, 1500 s in about
2.3 h at a factor of about 0.18 (estimate from B03's fit, 13 airborne and 5 on pads). Not for
separation until the first two changes are in: the gate geometry is the same at any fleet size,
and this flight already spent 3.6 m of the 6 m between the planned 26 m and `R_SAFE`.

Also changed: `tools/uavsim_bag_check.py` now judges `--t-max-s` per sortie, not on total airborne
time (07 D104). The script on the machine printed 5 false FAILs for the drones that flew twice;
judged per sortie there is none.

## Review

Reviewer, 2026-11-17, a fresh session that wrote neither the brief nor the code. Verdict:
**accepted with follow-ups** (07 D105). Plan step W2.7 is ☑. Evidence for everything below:
[`eval_results/b08_review_20261117/`](../../eval_results/b08_review_20261117/README.md).

**Re-run on the Mac at `cd4cc01`; everything reproduces.**
- `python -m pytest -q`: 202 passed, 1 skipped. Archive SHA-256 matches.
- `tools/uavsim_bag_check.py` and `tools/uavsim_conveyor_check.py` with the brief's commands: output
  identical to the committed files.
- Recomputed from the raw `bag_0.db3` with a reader written for this review (no project code):
  13 sorties; closest airborne pair **23.559 m** (drones 0 and 7, pose-log time 661.79 s); no sample
  of any pair below 20 m; every drone ends within 0.022 m of where it started. The organisers' own
  `uavsim review` prints the same pair (23.6 m, `b08_flight.log`).
- Longest sortie by the judges' definition, from poses: **553.14 s**. The Result's 553.25 s is on
  the runner's clock; quote the pose-log figure. Our own event log counts 559–562 s (arming to
  disarm). All are inside 600 s.
- Route to the mast from poses: 94.3 % (93.0 % if a drone on its pad may not relay); 99.8 % either
  way before the cut-off, 69.0 % (62.8 %) after 1100 s.

**Diff read** (`0a6c27f`, `24ac550`, `cd4cc01`). The hook imports only `cdawn.autonomy.conveyor`;
nothing under `cdawn/backends` imports `cdawn.twin`, reads ground truth or commands RTL; no world
value is typed in the runner; no machine address, login, host name or university name is in the
tracked files or the three packed logs. 07 D103 and D104 are sound.

**The traced encounter holds, and the pose log supports the cause** (`arrival_speed.txt`,
`route_overshoot.txt`). Speed 5 m before the waiting point against how far the drone then went past
it towards the line, all 13 take-offs:

| Arrived at | Take-offs | Went past the waiting point by |
|---|---|---|
| 6.6–8.5 m/s | 4: drone 0 twice (7.9, 8.5 m/s), drone 4 twice (6.8, 6.6 m/s) | 6.78 and 7.51 m; 3.07 and 3.99 m |
| 2.4–6.1 m/s | 9 | 0.02–1.52 m |

At `a_max` 2.25 m/s² a drone doing 8.5 m/s needs 16 m to stop; it had 5. The 7–9 s from arming to
velocity control splits into about 3 s of arming on the pad and 4–6 s of the autopilot's own climb
to the 5 m hand-off (entry 9: arming 623.56 s, take-off 626.56 s, velocity control 632.56 s).

**Each finding handed to brief B02: is the gate wrong, or the work?**
1. *An approach to the waiting point that can stop.* The work. Right, and 07 D79 already does it
   for other points. To B02.
2. *The arm-to-air delay: "arm early, or put it in `takeoff_s`".* The work, but the two options do
   not cost the same. The analyser with take-off 26 s instead of 19 s (`apron_sizing.txt`): the
   line covers 59.5 % instead of 67.5 % at `R_COMM` 50, 85.7 % instead of 100 % at 75, 96.2 %
   instead of 100 % at 100. Only the 3 s of arming is spent on the pad; the rest is a vertical
   climb where the schedule plans a slanted one. The first arming of a run took 15.1 s. B02
   chooses the mechanism; this review prescribes none.
3. *The end rule.* The work; it is already B02 step 2. Add to it: one `apron_timeout` (drone 5,
   take-off, mission 1222.8 s) that the Result does not mention: the GCS was waiting for a take-off
   the runner had withheld.
4. *Landing budget towards 34 s.* The measurement stands (13 landings, 27.36–27.86 s from descent
   start to disarm). **"That widens the line at `R_COMM` 50" is not shown.** With landing 34 s and
   take-off 19 s the analyser's design at 50 (19 slots) fails its own timing check (a step needs
   59.5 s, the rotation period is 53.0 s); so do 26 s / 34 s at 50 and at 100. Reported, not
   adopted: B02 decides with the analyser at all three ranges.

**Found by the review, not in the Result.**
- (a) **`formation.design` returns lines that `step_timing` rejects.** `T_MAX_BATTERY` 10 min with
  12, 16 or 18 drones at `R_COMM` 100: 7 slots, a step needs 69.9 s, the period is 64.5 s. At
  `R_COMM` 50 and 10 min there is no line for any fleet up to 18 (reason `apron`). The evaluators
  change `T_MAX_BATTERY` `[S22]`. `next_flight_sizing.txt`. Not checked: what
  `schedule_from_scenario` does with such a line. To B02, with its step 1.
- (b) During the encounter drone 7 left its slot by up to 10.3 m for about 5 s
  (`gate_encounter.txt`, mission 643–648 s). Guess: the safety layer. A slot keeper that moves
  costs link margin at `R_COMM` 50. To B02: say what moved it.
- (c) The organisers' review table prints **total** airborne time per vehicle: 1031–1104 s for
  the five drones that flew twice, against a 600 s limit. 07 D104's per-sortie reading rests on
  `[S58]` and on the assumption that a drone may relaunch (00 §8 row 7), which question 3 of the
  unsent e-mail asks. To the user (send it) and to B07 (the report states sorties, not totals).
- (d) 3 of 10 sites were reported (markers 5, 1 and 0). At 8 drones the line reaches 11.5 % of the
  area. Not a question this brief asked; written down so nobody reads this flight as a mission result.
- (e) The twin's reference flight did not predict the gate: its closest pair was 25.02 m between
  layers, because its take-off starts at once. 07 D106 lets the twin have this one delay.
- (f) STATUS says the line covers 75.5 % at `R_COMM` 50 with landing 45 s and take-off 19 s (an
  estimate of 2026-11-16). Today's analyser gives 67.5 % (15 slots, fleet 19). Not chased: for
  B02's reviewer.

**Not verified.** Nobody has reproduced the overshoot in the twin (the worker says it can be; it
has not been run). No second flight was flown. The cause of (b) is a guess.

**Follow-ups.**

| # | What | Owner |
|---|---|---|
| F1 | Findings 1 and 2: a stoppable approach to the waiting point, and the arm-to-air delay accounted for. Before B02's step 3, because the next flight waits for it. Judged on the closest airborne pair at the gate in the next `uavsim` flight; no figure is set here | B02 |
| F2 | The end rule, including the withheld turn's `apron_timeout` and the five false "drone lost" alarms after the cut-off | B02 step 2 |
| F3 | The landing budget, decided with the analyser at all three ranges; and finding (a) | B02 |
| F4 | Finding (b): what moved drone 7 off its slot | B02 |
| F5 | The twin's take-off gets ArduCopter's measured delay, one value from this flight, not tuned (07 D106) | B02 |
| F6 | Fly again once F1 is on `main`: this case first, then 16 drones | [B09](B09_second_conveyor_flight_in_uavsim.md) |
| F7 | Finding (c): send the e-mail; state sorties in the report | the user; B07 |

**Small fixes made by the reviewer:** in `docs/07`, decision rows D82–D104 sat inside the
change-log table; the change-log heading now follows the last decision.
