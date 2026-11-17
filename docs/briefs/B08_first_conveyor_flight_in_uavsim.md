# B08 · The conveyor's first flight in the organisers' simulator (8 drones)

Status: **in progress** (worker started 2026-11-17) · written 2026-11-17 by the reviewer (07 D102) · plan step **W2.7**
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
- Next: step 3 (twin dry run, then a schedule-only start on the machine), then the flight.
