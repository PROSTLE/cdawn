# B09 · The conveyor's second flight in the organisers' simulator: the gate after the fix, then 16 drones

Status: **reviewed 2026-11-18, accepted with follow-ups** (07 D137; `## Review` at the bottom; the next flight is brief [B10](B10_split_chain_flight_in_uavsim.md)). Was: done, awaiting review (four flights flown and checked; flight 3, 20 drones at `R_COMM` 50 on `487ddea`, no hard-constraint event) · written 2026-11-17 by the reviewer of B08
(07 D105), scouting flight added the same day on the user's decision (07 D108) · plan step **W2.8** in [05](../05_PLAN.md) ·
machine: **the simulator machine** (campus network or VPN; Docker only; one flight at a time).

Read first: `CLAUDE.md` (§3.1 and §5), `docs/STATUS.md`, `docs/10_UAVSIM_BACKEND.md`, the Result and
Review of [B08](B08_first_conveyor_flight_in_uavsim.md), then this file. B08's working rules for the
machine and its "Rules" section apply here unchanged.

**Files this brief owns:** `cdawn/backends/uavsim/runner.py` (the conveyor hook only), `tools/uavsim_*`,
`eval_results/uavsim_conveyor2_<yyyymmdd>/`, a paragraph in `docs/10`. **Do not edit**
`cdawn/autonomy/`, `cdawn/twin/`, `cdawn/eval/` or their tests (brief B02).

---

## Why

The first flight (B08) had no hard-constraint event, but its closest pair was 23.56 m at the gate
against 26 m planned: drones 0 and 4 arrived at the waiting point at 6.6–8.5 m/s and went 3–7.5 m
past it (`eval_results/b08_review_20261117/arrival_speed.txt`). Brief B02 is changing the take-off
(B08 follow-up F1). Whether that change works is a statement about an ArduCopter, so it is
measured here and nowhere else (CLAUDE.md §3.1). Eight drones also say nothing yet about a line
long enough to search the area.

## What to fly

**Scouting flight, now, with the code on `main` as it is (07 D108): 16 drones, `R_COMM` 100,
`T_MAX_BATTERY` 20 min, `R_SAFE` 20.** The simulator machine is free and the take-off change may take
days; this flight gives the first mission-scale figures in `uavsim` meanwhile. The analyser gives 13
slots (4 link), 96.2 % of the area covered, a rotation period of 79.7 s and a fill of 69.9 s, and
the line can be timed (`eval_results/b08_review_20261117/next_flight_sizing.txt`). **This case has not
been flown in the twin with 16 drones**: fly it there first and put the two side by side. Use B03's
16-drone headless scenario on the machine, or make one the way B08's 8-drone one was made. Launch
to about 1500 s (estimate: the chain is whole after 13 fills of 69.9 s and the first drone rotates
out after a sortie of about 1180 s), then run until every drone is home, ended as B08 did
(`--launch-until`). Estimate, not measured: about 2700 simulated seconds, 3 to 4 hours of wall time
(B03: 0.317 of real time with 16 airborne, lower with drones on pads). Start it detached.
- **It is a scouting flight, not a result.** The take-off overshoot of B08 is still in the code, and
  pads further from the line may overshoot more, so a pair below `R_SAFE` at the gate is possible
  and would not be a new finding. Let the run finish, keep the archive, and report it under that
  label; nothing from it goes into the report or the scoreboard's result column as a safety figure.
- **What it is for:** everything else in the table below at 13 slots, and above all what 8 drones
  could not show: sites found and reported, the route to the mast over a whole chain, neighbours'
  distances and hops over `R_COMM` at the turns of the sweep, landings and take-offs when the apron
  is busy. A fault it finds goes to brief B02 at once, as a description that can be reproduced in
  the twin; do not wait for the Result.
- Do not use a 10-minute battery with more than 8 drones: the analyser's line cannot be timed
  there (B08 review, finding a).

**Flights 1 and 2: start only when B02's Progress note says the take-off change is on `main`.** If
B02's end rule is on `main` too, use it; otherwise end the run as B08 did (`--launch-until`).

1. **Flight 1: B08's case again**, so the two flights differ only by the code. 8 drones, `R_COMM`
   100, `T_MAX_BATTERY` 10 min, `R_SAFE` 20, launches to 1000 s, run until every drone is home;
   B08's commands and `params.yaml`. About 76 minutes of wall time (B08: 0.34 of real time).
   Twin dry run first, as B08 step 3.
2. **Flight 2, only if flight 1 has no pair below `R_SAFE` and no sortie over the limit: the
   scouting flight's case again** (16 drones, `R_COMM` 100, `T_MAX_BATTERY` 20 min, same launches),
   so that the two 16-drone flights differ only by the code.
3. **If a flight breaches or cannot be completed**, that is a result: keep the archive and report.
   One more attempt is allowed after a fix that lies in the files this brief owns.
4. **Flight 3, added by B02's fifth review on 2026-11-18 (07 D124): the first `main` commit that carries B02's
   follow-up F1, not `59930d6`.** B02's Progress note names it. `59930d6`'s fill (B02 step 4) breaks `R_SAFE` on
   the apron in the twin when the run's first take-off is as slow as B03 measured here (12.38 m with 20.25 s;
   `eval_results/b02_review5_20261118/slow_takeoff/`). Case: `R_COMM` 50, the analyser's fleet, `T_MAX_BATTERY`
   20 min, `R_SAFE` 20, the end rule, until every drone is home; twin dry run on the same commit beside it.
   Before it, the runner gives the GCS the drones' shifted schedule (`self.gcs.attach_conveyor(s)` in
   `_attach_conveyor`): since B02 step 7 the GCS judges a silent drone lost from where its own schedule puts it,
   and its schedule starts at mission time 0, not `t_start` (B02 review, finding 5). What to measure is in
   B02's `## Review, fifth session`, "Brief B09's next flight". If F1 is not on `main` once flight 2 is
   checked, the machine waits.

## What to measure and report

B08's table again for each flight (the scouting flight included), each value beside B08's and
beside the twin's, plus:

| Quantity | B08's value | How |
|---|---|---|
| per take-off: speed 5 m before the waiting point, and how far past it towards the line | drone 0: 7.9 and 8.5 m/s, 6.78 and 7.51 m; drone 4: 6.8 and 6.6 m/s, 3.07 and 3.99 m; the other nine: under 6.2 m/s, under 1.6 m | `eval_results/b08_review_20261117/recompute_*.py` are the pattern (they hold B08's waiting point as typed values: take yours from the schedule) |
| closest airborne pair at the gate | 23.56 m | pose log |
| a slot keeper's distance from its slot while another drone enters | drone 7: up to 10.3 m | poses against `Schedule.where` |
| between neighbours in the line: smallest and largest distance, and seconds any hop of the chain is longer than `R_COMM` | not measured | pose log |
| arming → velocity control, per take-off | 7.0–9.0 s (15.1 s on the run's first) | event log |
| sites reported to the GCS, and appearance → report for each (16-drone flights) | 3 of 10 (8 drones, 11.5 % of the area in reach) | event log; the archive's `roi_schedule.json` only after the run has ended `[S17]` |

**There is no pass mark.** A pair below `R_SAFE`, a sortie over the limit or a hop over `R_COMM` is
reported as found, with the archive and its SHA-256, and goes to brief B02 as a fault that can be
reproduced in the twin. Nothing from these flights is a result for the report until a reviewer has
re-run the pose-level checks.

## Report back

After the scouting flight write a dated `## Progress` note with its table and push, so brief B02's
worker can read it without waiting. `## Result` at the bottom of this file, in B08's format: the commits flown, the commands, each
archive and its SHA-256, the tables, the differences from the twin with a guess at each cause
(labelled as a guess), what the autonomy must change, and whether the analyser's fleet at `R_COMM`
50 looks flyable. Records as usual: 06 §D, 07, 05 (◐), STATUS. Status **done, awaiting review**.

---

## Progress (2026-11-17, worker)

**Scouting flight: flown and checked. A scouting flight, not a result** (07 D108): the take-off overshoot
of B08 is still in this code, and nothing here is a safety figure until a reviewer re-runs the pose checks.
Commit `fbb6132`, 16 drones, `R_COMM` 100, `T_MAX_BATTERY` 20 min, `R_SAFE` 20, launches to 1500 s, run
until all were home (mission time 2659.8 s). Archive `cdawn_20261117T074647Z.tar.gz`, SHA-256
`7e6155894bd6fbc886e78a1d05a7ebe178e53e0e23155b6a7680f51e13439a33`. Commands, files and the rebuilt
manifest (exact: it reproduces the hash in the run's provenance event):
[`eval_results/uavsim_conveyor2_20261117/README.md`](../../eval_results/uavsim_conveyor2_20261117/README.md).
The checks ran from a checkout of `fbb6132`, the code that flew. The twin column is the same case in
the twin (seed 1, launching to the end: the twin has no cut-off): `twin_fleet16_r100_tmax20_d2700.json`.

| Quantity | B08 (`uavsim`, 8 drones, 10 min) | Twin (16 drones, 20 min) | **`uavsim`, scouting flight (16 drones, 20 min)** |
|---|---|---|---|
| Hard-constraint events | none | none (0 separation, 0 collisions, 0 geofence, 0 flat, 0 overtime) | **none**: closest pair 25.08 m, no sortie over 1200 s, every drone on its own pad |
| Closest airborne pair, where | 23.56 m at the gate | 25.01 m | **25.08 m at the gate**, mission 157.8 s: drone 2 waiting (turn 3) against drone 1 in slot 1. Next 25.22, 25.25 m between layers (home over station) |
| Longest sortie; over the limit | 553.25 s of 600; 0 (13 sorties) | 1165.4 s of 1200; 0 (36 sorties, no cut-off) | **1153.17 s of 1200; 0** (21 sorties: 1028.5–1153.2 s) |
| Speed 5 m before the waiting point; distance past it towards the line | drone 0: 7.9, 8.5 m/s, 6.78, 7.51 m; drone 4: 6.8, 6.6 m/s, 3.07, 3.99 m; others under 6.2 m/s, 1.6 m | not modelled | 21 take-offs: median 5.0 m/s, 0.05 m along the line. Over 6.2 m/s or 1.6 m: drone 0 turn 1 (the run's first) **8.84 m/s, 5.64 m**; drone 10: 7.03 m/s, 3.36 m; drone 4 turn 21: 6.44 m/s, 2.57 m; drone 2: 7.62 m/s, 0.92 m; drone 4 turn 5: 6.80, 1.32; drone 0 turn 17: 6.82, 0.18. Largest straight-line distance from the waiting point after reaching it: 8.87 m (corrected 2026-11-17: this row first gave 0.07 and 8.87 m, the straight-line figures, as distances along the line) |
| Arming → velocity control | 7.0–9.0 s (15.1 s the first) | — | median 7.0, 95 % 9.0 s, **13.25 s the first** (drone 0) |
| Slot keeper's distance from its slot while a drone enters | slot 1 up to 10.97 m (line check) | — | **slot 1: median 0.12, 95 % 2.05, max 3.84 m**; any slot max 36.27 m (drone 0 at slot 3.86, mission 1457.4 s, at a turn of the sweep) |
| Neighbours in the line: smallest, largest; seconds a hop is over `R_COMM` | to the cut-off 23.56 / 85.43 m, 0 s; after it max 270.29 m, 265.5 s | — | **to the cut-off (1500 s): 25.27 / 85.49 m, 0 s**; after it max 610.1 m (mast to the last drone), **896.5 s over** (mission 1634.9–2530.9 s) |
| Route to the mast at `R_COMM` 100 | 94.3 % of airborne time | 98.35 % (no cut-off) | **74.6 %** of airborne time from poses (to the cut-off: no hop over `R_COMM`). The chain unwinds from the mast end once launches stop, as in B08; 31 `drone_lost_detected` alarms at 1639.6–1977.8 s, from that |
| Sites reported to the GCS | 3 of 10 | 10 of 10 found, 10 inside the deadline | **10 of 10**, every one that appeared; appearance → report median 94.7 s, 95 % 549.4 s, max 2216.2 s (marker 4, far corner, present from the start); report position error 3.1–6.2 m |
| Distance from the scheduled point, median / 95 % / max (m) | station 0.14 / 5.61 / 31.09; take-off 13.32 / 20.77 / 53.3 | — | station 0.33 / 17.24 / 36.22; take-off 11.94 / 19.70 / 47.05; wait 0.01 / 1.44 / 36.52 (the first take-off); enter 0.19 / 1.10 / 2.12; climb 1.69 / 6.67 / 23.43; home 0.81 / 2.91 / 3.99; descend 0.41 / 0.85 / 1.20 |
| At a turn of the sweep | 721 samples: 0.36 / 15.34 / 24.78 m | — | 2917 samples: 0.89 / 18.77 / **25.67 m** |
| Lag behind the schedule | station mean 0.28 s, slide 0.23 s | — | station mean 0.37 s (max 5.37), slide 0.37 s (max 7.88) |
| Scheduled descent start → disarm | 27.36 s median, max 27.86 (13) | — | 27.34 s median, max 27.98 (21 landings); pad error 0.00–0.03 m |
| Height on each layer | 20 m: 20.01, min 17.82, max 21.30; 45 m: 45.01, 44.85–47.34 | — | 20 m: median 20.01, 5–95 % 19.99–20.02, min 17.42, max 21.32; 45 m: 45.01, 45.00–45.11, 44.84–45.94 |
| Turns flown | 13, 0 missed, 0 early exits | 36 sorties, 0 missed | 21, 0 missed, 0 early exits, 15 withheld after the cut-off, 0 runner errors |
| Real-time factor | 0.34 | — | **0.16** (2660 mission s in 272.8 wall min, 07:49–12:22 UTC). B03 measured 0.317 with 16 hovering; guess, not checked: our runner's 16 camera streams and ArUco decoding, or other users on the shared machine |

**What it shows (scouting, not a result).**
1. At 13 slots the line held: no hop over `R_COMM` until the launch cut-off, every site reported, no
   pair below 25 m. The gate's closest pair is 25.08 m against B08's 23.56 m, but the overshoot is still
   there (drone 0's first take-off 8.84 m/s, 5.64 m past; drone 10 3.36 m). Guess, not checked: the fast
   arrivals did not coincide with a slot-1 drone near the gate. It is not evidence that the gate is fixed.
2. **Fault for brief B02, the same as B08's and already its step 2:** after the cut-off the chain unwinds
   from the mast end (896.5 s with a hop over `R_COMM`, 31 lost-drone alarms). B02's end rule (`77e4ed2`,
   07 D114) shortens the line from the far end instead. It came after flight 1's code (`3348fde`), so
   flight 1 ends as B08 did; flight 2 (16 drones) should fly it. Twin reproduction: any twin conveyor
   flight with launches stopped (`--launch-until`) before the end.
3. The real-time factor of 16 drones in the conveyor is about half of B03's for 16 drones; a 16-drone
   flight of 2700 s takes about 4.5 hours.

**Flight 1** (B08's case on `3348fde`) started automatically after the scouting flight (12:32 UTC);
it is running (0.28–0.38 of real time so far). A copy of it in a second container (bridge network), to
measure whether two flights at once keep their real-time factor, **failed twice at start-up** (12:37 and
12:54 UTC): that container's Gazebo froze at 3.9 s of simulated time and our runner stopped with
`LinkStalled` before any take-off. One drone runs there, at 0.27 of real time; four showed lockstep warnings
(`Drained n packets`, `Duplicate input frame`) that the main container does not show. Cause not found;
flight 1's rate did not change while the second container ran. Flights stay one at a time for now.

### Flight 1 (2026-11-17): B08's case on B02's take-off change, checked

Commit `3348fde` (B02's take-off change, 07 D109; not its end rule `77e4ed2`, which came later, so the run
ended as B08's did, `--launch-until 1000`). 8 drones, `R_COMM` 100, `T_MAX_BATTERY` 10 min, `R_SAFE` 20,
B08's `params.yaml` and scenario. Flown 12:32–13:53 UTC; the second container's smoke tests ran beside it
from 12:37 to 13:06 UTC (its rate did not change). Archive `cdawn_20261117T123259Z.tar.gz`, SHA-256
`3f99fabee73abdb228756d91f02afe59e6070267370d2c683afc55af90973abf`; its manifest was copied after the run from
the main container and reproduces the provenance hash. Checks run from a checkout of `3348fde`; files
`*_flight1.*` and `flight1/` in the evidence folder. Twin column: flight 1's twin dry run
(`twin_flight1_fleet8_r100_tmax10_3348fde.json`, 1500 s, no cut-off).

| Quantity | B08 (`uavsim`, `0a6c27f`) | Twin (`3348fde`) | **`uavsim`, flight 1 (`3348fde`)** |
|---|---|---|---|
| Hard-constraint events | none | none | **none**: no pair below 20 m, no sortie over 600 s, 8 of 8 on their own pads (0.00–0.02 m) |
| Closest airborne pair, where | **23.56 m at the gate** | 25.03 m | **25.07 m between layers** (drone 5 home on 45 m over drone 1 on station, mission 834.7 s); **at the gate 25.69 m**, then 25.74, 25.98, 25.99 m (26 m planned) |
| Speed 5 m before the waiting point; distance past it along the line | drone 0: 7.9 and 8.5 m/s, 6.78 and 7.51 m; drone 4: 6.8, 6.6 m/s, 3.07, 3.99 m | — | 13 take-offs: median 3.19 m/s, max **6.73 m/s**; along the line median 0.02, max **1.08 m** (drone 4, both turns: 6.57 and 6.73 m/s, 1.08 and 1.04 m); straight-line max 2.45 m |
| Take-off point tracking, median / 95 % / max | 13.32 / 20.77 / 53.3 m | — | **1.95 / 7.91 / 15.88 m** (the schedule now waits for ArduCopter's arming time: take-off 25.64 s, was 19.0) |
| Arming → velocity control | 7.0–9.0 s (15.1 s the first) | — | median 7.0, 95 % 9.0, max 15.25 s (the first); arming → take-off command 0.25–3.0 s, 9.25 s the first |
| Slot keeper's distance from its slot while a drone enters | slot 1 up to 10.97 m | — | **slot 1: median 0.14, 95 % 1.31, max 1.51 m**; any slot max 30.17 m (drone 5 at the far end, at a turn, mission 703.6 s) |
| Neighbours in the line: smallest, largest; seconds a hop is over `R_COMM` | to the cut-off 23.56 / 85.43 m, 0 s; after it 270.29 m, 265.5 s | — | to the cut-off **25.86 / 85.52 m, 0 s**; after it max 271.2 m, **263.0 s over** (mission 1099–1416 s; no end rule in this code) |
| Route to the mast at `R_COMM` 100 | 94.3 % of airborne time | 99.76 % (no cut-off) | 94.2 % |
| Longest sortie; over the limit | 553.25 s; 0 (13) | 566.0 s; 0 (19) | 553.22 s; 0 (13) |
| Sites reported | 3 of 10 | 2 of 9 | **1 of 10** (8 appeared in the run; marker 1, 336.0 s after it appeared, 5.99 m off). The line reaches 11.5 % of the area; another layout seed |
| Station tracking, median / 95 % / max; at turns | 0.14 / 5.61 / 31.09 m; turns max 24.78 m | — | 0.21 / 5.02 / 30.17 m; turns (707) median 0.39, 95 % 14.96, max 24.60 m |
| Scheduled descent start → disarm | median 27.36, max 27.86 s | — | median 27.32, max 27.75 s (13) |
| Turns | 13 flown, 0 missed, 7 withheld | 19 sorties | 13 flown, 0 missed, 0 early exits, 7 withheld, 4 `drone_lost_detected` (after the cut-off), 0 runner errors |
| Real-time factor | 0.34 | — | **0.33** (1543.5 mission s in 77.7 wall min) |

**What it shows.** The take-off change works at the gate in `uavsim`: the gate's closest pair is 25.69 m
against 23.56 m in B08 (26 m planned), the fastest arrival 6.73 m/s against 8.5, at most 1.08 m past the
waiting point against 7.51, and the slot-1 keeper stays within 1.51 m against 10.97. The closest pair of
the flight is now between layers (25.07 m), as in the twin. Unchanged: the chain unwinds after the cut-off
(this code has no end rule), and the sweep turns (24.6 m off the schedule at worst). **No pair below
`R_SAFE` and no sortie over the limit, so flight 2 is allowed** (brief, "What to fly" 2).

**Flight 2** (the scouting flight's case on today's `main` with B02's steps 1–3) needs the runner to fly the
end rule: B02's step 2 note says the runner rebuilt the schedule from its parts and so dropped it. Commit
`9451622` (this brief's runner hook): the runner takes `Schedule.shifted(t_start)`, and without
`--launch-until` it ends when the schedule's last landing window is over and every drone is home; new test
`tests/test_uavsim_runner_end_rule.py`, full suite 222 passed. Its twin dry run on that code: no
hard-constraint event, 25.0 m, longest sortie 1166.2 s of 1200, 10 of 10 sites, route to the mast 97.85 %,
25 sorties. `9451622` is on `main` through the merge `ec6cdba` (pushed on the user's word; full suite on the merge with B02's step 4: 229 passed). Flight 2 started on the simulator machine at 14:28 UTC from that commit
(`b09_flight2.sh`, which also keeps the run's manifest): schedule check passed (13 slots, 4 link, period
79.46 s, fill 69.71 s, take-off 26.19 s). Estimate: about 3000 mission seconds at about 0.16 of real time,
so it ends after midnight IST; it runs detached.

### Flight 2 (2026-11-17/18): the scouting flight's case on today's code, checked

Commit `9451622` (on `main` through `ec6cdba`): `main` at `971f6b7` (B02's take-off change and steps 1–3: live
changes, the end rule, the entrant following the gate drone in) plus this brief's runner change, which flies
the end rule. 16 drones, `R_COMM` 100, `T_MAX_BATTERY` 20 min, `R_SAFE` 20, the scouting flight's scenario
and `b09_params.yaml`, **no `--launch-until`**: the run ended on the schedule's own end
(`all_home_after_line_end`, mission time 2976.1 s; scheduled last landing 2970.1 s). Flown 14:28–19:39 UTC.
Archive `cdawn_20261117T142822Z.tar.gz`, SHA-256
`e975e5416b8680ef09e5cdbf604a1f36b0787ee408a867ebe9ac7c3480756416`; manifest kept by the script, reproduces
the provenance hash. Checks from a checkout of `9451622`, line check split at the line end (1875.5 s:
`sites.timing.window_s[1]` 1800 + one pass 75.5 s; last take-off 1790.1 s). **The two schedule-rebuilding
checks needed a fix** (this brief's `tools/`): like the runner, they rebuilt the schedule from its parts and
so dropped the line end; they now take `Schedule.shifted` where it exists and rebuild as before where it does
not (code before the end rule), which reproduces the scouting flight's check files byte for byte. Twin column:
the dry run on `9451622` (`twin_flight2_fleet16_r100_tmax20_main.json`, 3600 s).

| Quantity | Scouting flight (`uavsim`, `fbb6132`) | Twin (`9451622`) | **`uavsim`, flight 2 (`9451622`)** |
|---|---|---|---|
| Hard-constraint events | none | none | **none**: no pair below 20 m, no sortie over 1200 s, 16 of 16 on their own pads (0.01–0.04 m) |
| Closest airborne pair, where | 25.08 m at the gate | 25.0 m | **25.02 m between layers** (drone 9 home on 45 m over drone 2 on station, mission 1712.2 s); the next five 25.04–25.37 m, all between layers, so nothing at the gate comes closer than 25.37 m |
| Longest sortie; over the limit | 1153.17 s; 0 (21) | 1166.2 s; 0 (25) | **1153.23 s; 0** (25 sorties) |
| Arrival at the waiting point | median 5.0 m/s, max 8.84 m/s; up to 5.64 m past along the line | — | **median 3.66, max 5.83 m/s; none over 6.2 m/s**. Distance past the waiting point is no longer a measure: since B02 step 3 the entrant leaves it for the gate (26 m on) before its entry by design, so the line check reports about 26 m for every take-off. Against the schedule instead: wait median 0.01, 95 % 2.73, max 7.93 m; enter 0.24 / 2.18 / 3.30 m |
| Take-off point tracking, median / 95 % / max | 11.94 / 19.70 / 47.05 m | — | **1.15 / 6.84 / 14.49 m** (the run's first take-off: 14.49 m) |
| Arming → velocity control | median 7.0, 95 % 9.0, first 13.25 s | — | median 7.0, 95 % 9.01, first 13.5 s |
| Slot keeper's distance from its slot while a drone enters | slot 1: 0.12 / 2.05 / 3.84 m | — | **slot 1: 0.09 / 0.96 / 2.10 m**; any slot max 33.49 m (drone 6 at the far end, at a turn, mission 701.9 s) |
| Neighbours in the line: smallest, largest; seconds a hop is over `R_COMM` | to the cut-off 25.27 / 85.49 m, 0 s; after it max 610.1 m, **896.5 s over** | — | to the line end **25.98 / 83.31 m, 0 s**; while the line shortens 49.91 / 80.65 m, **0 s over** |
| Route to the mast at `R_COMM` 100 | 74.6 % of airborne time | 97.85 % | **98.2 %** of airborne time; 4 `drone_lost_detected` (scouting: 31) |
| Sites reported to the GCS | 10 of 10; appearance → report median 94.7, max 2216.2 s | 10 of 10 | **9 of 10**; median 65.3, 95 % 337.5, max 964.7 s (marker 8, present from the start); report error 2.9–6.0 m. Not reported: marker 6 (far corner, 232, 192 m), appeared at 1516.8 s |
| Station tracking, median / 95 % / max; at turns | 0.33 / 17.24 / 36.22 m; turns max 25.67 m | — | 0.35 / 15.48 / 33.44 m; turns (3336) median 1.02, 95 % 18.18, max 24.71 m |
| Climb and home while the line shortens | — | — | climb max 27.12 m, home max 25.85 m (drone 13 at the far corner, mission 1985 s); 95 %: 16.71 and 4.15 m |
| Scheduled descent start → disarm | median 27.34, max 27.98 s (21) | — | median 27.40, max 28.03 s (25) |
| Turns | 21, 0 missed, 15 withheld after the cut-off | 25 sorties, 0 missed | 25, 0 missed, 0 early exits, 0 withheld, 0 runner errors. 8 `apron_timeout` (GCS bookkeeping: after the line end a drone on its pad, 9 and later 0, kept asking for take-off clearance and the grant lapsed every 120 s; nobody took off) |
| Real-time factor | 0.16 | — | **0.168** (2976.1 mission s in 294.7 wall min); the runner's running figure was 0.11–0.12 over the first 400 s, and the rate was about 0.12 from mission 2467 to 2811 s |

**What it shows.** With B02's changes the 16-drone line in `uavsim` keeps its route to the mast for the
whole run, the end included (0 s with a hop over `R_COMM`, against 896.5 s in the scouting flight), lands
every drone on its own pad when the schedule says, and no pair comes within 25 m at the gate; every close
pair is between the two layers, as in the twin. Arrivals stay under 6 m/s. Still open: the sweep turns
(about 25 m off the schedule at worst, unchanged) and the far end while the line shortens (27 m on the climb
at the far corner). For brief B02, not a fault: a drone on its pad asks for take-off clearance after the line
has ended (the `apron_timeout` events); in the twin, a flight run past its line end should show the same.

### Before flight 3 (2026-11-18): the GCS gets the drones' schedule (B02 review, finding 5)

`_attach_conveyor` in `cdawn/backends/uavsim/runner.py` now hands the GCS the same `base.shifted(t_start)` it
gives every drone (`self.gcs.attach_conveyor(s)`). Test `tests/test_uavsim_runner_gcs_schedule.py` (fake fleet,
8 drones, `R_COMM` 100, 10 min): the GCS's schedule has the drones' tag, clock origin, line end and take-offs;
its `conveyor_schedule` event is replaced, not doubled; after 400 s every drone holds a roster for its own
schedule and steps 1–8 launch in order. Both tests fail on the runner without the line. Full suite: see the
06 row of this date.

**What it changes in `uavsim`** (found while writing the test). The GCS tags its rosters with its schedule's
clock origin, and a drone keeps only rosters with its own schedule's tag (`agent.py`, `_on_roster`). Before
this change the two differed by `t_start` (in the fake fleet the GCS's origin was 25.6 s, the drones' 57.4 s),
so **in every `uavsim` conveyor flight so far no drone held a roster**: each launched by the manifest
(`Schedule.may_launch` lets a drone with no roster fly its own turn), and no hand-over of a launch turn by the
GCS could reach a drone. Flight 2's log confirms it: no `roster_h` anywhere. From flight 3 on, drones hold
rosters, so a drone whose last roster is older than `T_eff` skips its turn (07 D99): the twin's behaviour, not
yet flown in `uavsim`. Flight 2 logged 4 `drone_lost_detected` (`silent_while_route_expected`, drones 7–10,
1565–1782 s); **a guess, not checked**: they come from the GCS's schedule running 21.1 s (`t_start`) ahead of
the drones'. Flight 3's loss alarms will show it.

Flight 3 waits for B02's Progress note to name the commit that carries F1; the twin dry run flies on that
commit first.

---

## Result

Worker, 2026-11-18, one session on the Mac driving the simulator machine. Status: **done, awaiting review.** Flights 1
and 2 and the scouting flight are in the Progress notes above (their evidence:
[`eval_results/uavsim_conveyor2_20261117/`](../../eval_results/uavsim_conveyor2_20261117/README.md)); this Result adds
flight 3 and closes the brief. Flight 3's evidence, with every command:
[`eval_results/uavsim_conveyor2_20261118/`](../../eval_results/uavsim_conveyor2_20261118/README.md). **Every figure is
from `uavsim` unless it says twin; none is a result for the report until a reviewer re-runs the pose checks.**

### The four flights

| Flight | Commit | Case | Archive (`../uavsim_runs/`) | SHA-256 |
|---|---|---|---|---|
| Scouting | `fbb6132` | 16 drones, `R_COMM` 100, 20 min, launches to 1500 s | `cdawn_20261117T074647Z.tar.gz` | `7e6155894bd6fbc886e78a1d05a7ebe178e53e0e23155b6a7680f51e13439a33` |
| 1 | `3348fde` | 8 drones, `R_COMM` 100, 10 min, launches to 1000 s (B08's case) | `cdawn_20261117T123259Z.tar.gz` | `3f99fabee73abdb228756d91f02afe59e6070267370d2c683afc55af90973abf` |
| 2 | `9451622` | 16 drones, `R_COMM` 100, 20 min, the end rule | `cdawn_20261117T142822Z.tar.gz` | `e975e5416b8680ef09e5cdbf604a1f36b0787ee408a867ebe9ac7c3480756416` |
| **3** | **`487ddea`** | **20 drones (the analyser's fleet), `R_COMM` 50, 20 min, `R_SAFE` 20, the end rule** | `cdawn_20261118T041357Z.tar.gz` | `fd1c7c812bf1ff17f15500c92431477f3e04955eb0a3bf27eefce748b23fb10a` |

### Flight 3

**Flown:** `487ddea` (B02's F1 `1d771bc`, the analyser's apron rule D128, the 36.5 s landing budget D129, F2 D130; the
runner hands the GCS the drones' schedule, F5 `bd717d5`), 2026-11-18 04:13:57–10:32:08 UTC, detached
(`b09_flight3.sh`): `uavsim up b03_fleet20_headless.yaml`; the runner with `--schedule-only` (the script flies only if it
gives 16 slots and `fleet_needed` 20: it gave 16 slots, 7 link, period 65.57 s, fill 23.63 s, take-off 27.34 s); the
runner with `--params b09_params_r50.yaml --policy-mode conveyor --duration 3600`, no `--launch-until`; `uavsim down`,
review, pad and bag checks. The run ended on the schedule's own end (`all_home_after_line_end`, mission time 3001.3 s).
**Twin dry run first**, same commit, seed 1 (`twin_flight3_fleet20_r50_tmax20_487ddea.json`): 16 slots, 7 link, 75.5 %
of the width, no hard-constraint event. Checks from a checkout of `487ddea` with this brief's two tool changes
(`a7d5ae2`, `d48cbc8`).

| Quantity (D124's list, and D131's two) | Twin (`487ddea`, seed 1) | **`uavsim`, flight 3** |
|---|---|---|
| Hard-constraint events | none (0 separation, collisions, fence, flat, overtime) | **none**: no pair below 20 m, no sortie over 1200 s, 20 of 20 on their own pads (0.01–0.07 m) |
| Closest airborne pair, where | 25.01 m | **24.94 m between layers over the apron** (drone 1 climbing out on the 20 m layer under drone 4 coming home on 45 m, mission 767.3 s); the next three 24.97–25.00 m, the same situation. **During the fill** (to 355.7 s): 26.13 m, neighbours in the line. **At the gate**: none of the eight closest (24.94–25.08 m) is there |
| Longest sortie; over the limit | 1174.8 s; 0 (38 sorties) | **1161.53 s; 0** (38 sorties) |
| First launch: arming → velocity control; how late; held | — | 9.15 s; armed 0.82 s after `takeoff_at`; `conveyor_takeoff_late` 0.96 s, held 0 s (limit 13.8 s). All 38: arming median 0.13 s, max 0.82 s after the schedule; 19 `conveyor_takeoff_late` of 0.01–0.96 s, none held; **0 `conveyor_launch_held`** |
| Arming → velocity control | — | median 7.01, 95 % 9.24, max 9.24 s |
| Arrival at the waiting point | — | 5 m before it: median 4.69, max **5.02 m/s** (flight 2: max 5.83). Against the schedule: wait median 0.01, 95 % 0.15, max 1.14 m |
| Take-off tracking, median / 95 % / max | — | **0.78 / 4.07 / 9.89 m** (the worst: the run's first take-off; flight 2 1.15 / 6.84 / 14.49) |
| Slot keeper's distance from its slot while a drone enters | — | **slot 1: 0.01 / 0.10 / 0.36 m**; any slot max 1.39 m (flight 2: 2.10 and 33.49 m) |
| Station tracking; at the sweep's turns | after B02 step 6: 1.9 m at turns (B02 review) | station 0.16 / 0.87 / **2.80 m**; turns (4332 samples) 0.12 / 0.58 / **1.44 m** (flight 2: 33.44 and 24.71 m; the scouting flight 25.67 m at turns). Climb max 4.86, home max 6.95, enter max 8.72 m. Lag: station mean 0.05 s (max 0.67), slide 0.02 s (max 0.56) |
| Neighbours in the line: smallest, largest | — | between drones 26.13 / 64.24 m (64.24 m: drone 2 → drone 1, a slide, mission 860.8 s); after the line end 27.15 / 41.31 m |
| Seconds with a hop over `R_COMM` (line check, drones ordered by slot) | — | 632 s before the line end, **0 s after it**. **483 s of the 632 are the mast → slot-0 hop**, i.e. the entrant at the waiting point, which at `R_COMM` 50 is 59 m from the mast and 53.9 m from the gate, and about 85 s the entrant → slot 1. Not a broken relay: the line check counts the waiting entrant as a link, the radio graph below does not need it |
| Route to the mast (radio graph of airborne drones) | connectivity 92.54 % | **92.5 %** of airborne time (bag check); 91.1 % at 1 Hz, split by phase: station 1485, home 1356, wait 320, enter 102, climb 102, take-off 61 drone-seconds without a route, spread over the whole run (about one drone on station at a time), not only the fill |
| Chain first whole | 391.8 s at `R_COMM` 50 with `uavsim`'s take-off delays (B02 `check_f3/delayed/`, `24713cf`); 367.8 s (D124, `59930d6`) | **355.7 s** (first `topology` event with 16 airborne, all connected) |
| Landing: scheduled descent start → disarm (D129, tripwire 34.5 s) | 22.3–31.7 s (B02 F3, `landing_times_f3.txt`) | **median 27.35, max 27.99 s, 0 of 38 over 34.5 s**; to the ground median 23.15, max 23.52 s |
| Disarm → next arming from another pad within 25 m (D131 item 1) | analyser estimate about 0.3 s | **20 landings followed by one: 8.97–10.01 s, median 9.47 s**; take-off command 9.51–12.77 s; lift-off 14.26–17.01 s after the disarm. 0 negative |
| Take-off climbs overlapping a nearby landing (D131 item 2) | twin with landings 11 s slower: 54 command changes during take-offs at 50 (B02 review 6) | **0**: no climb from a pad within 25 m overlaps any descent (scheduled descent start → disarm). See "Item (2)" below |
| Sites reported to the GCS; inside 10 s of detection; the line's reach | 9 of 10 found, 9 inside the deadline (layout seed 1) | **6 of 10**, each 0.03–0.17 s after its detection (6 of 6 inside 10 s); appearance → report median 186.5, max 440.3 s; error 2.44–5.76 m. **The four not reported (markers 0, 1, 6, 9) lie at x 154–221 m; the line's furthest pose on the search layer was x 96.6 m** (analyser: 75.5 % of the width). Another layout than the twin's |
| GCS loss alarms, hand-overs, withheld turns | — | 4 `drone_lost_detected` (`silent_where_route_expected`, drones 11, 19, 5, 9, silent 7.0–46.0 s), each followed by `drone_recovered`; 0 hand-overs; 0 withheld; 38 turns, 0 missed, 0 early exits, 0 runner errors |
| Last drone down; unwind | last drone down 2668–3015 s (B02 F3) | drone 17 landed at 2988 s (pose time), run ended 3001.3 s; no hop over `R_COMM` after the line end |
| Height on each layer | — | 20 m: median 20.01, 5–95 % 20.00–20.01, min 17.21, max 20.97; 45 m: 45.01, 44.99–45.14, 44.82–48.04 |
| Real-time factor | — | **0.14** (3001.3 mission s in 356 wall min); about 0.085 over the last 300 mission s with one drone airborne |

**Item (2), the safety layer during take-offs near a landing (D131).** The runner on `487ddea` keeps
`SafetyLayer.interventions` in memory and never writes them to its event log (the twin's `mission_end` has them; the
runner's does not), so this flight cannot show a command change directly. What it shows instead (agreed with B02's
reviewer, 2026-11-18): no take-off from a pad within 25 m started while a nearby lander was still descending; every one
started 8.97 s or more after that lander's disarm. A parked drone is not traffic for the safety layer
(`SafetyLayer.filter`), so a command change on a take-off because of a nearby lander cannot have happened in this flight.
Other command changes during take-offs (because of airborne traffic overhead, as at 767.3 s) are **not measured**.

**For B02's F8: not triggered.** No landing above 34.5 s (worst 27.99 s), and no take-off near a landing drone. The
landing budget stays 36.5 s (D129). Why the gap is 9 s, not the analyser's 0.3 s (a guess, not checked): the budget
counts 36.5 s from the descent start, `uavsim`'s landings take 27.0–28.0 s to the disarm, so about 8.5–9.5 s of the
budget is unused, which matches the measured gap.

### Differences from the twin, each with a guess at its cause (guesses, not checked)

1. **Closest pair 24.94 m against 25.01 m**, 0.06 m under the 25 m between layers that the schedule plans. Heights in
   `uavsim` were 20.24 m and 45.17 m at that instant: the layers' own height error. 4.94 m above `R_SAFE`.
2. **Sites 6 of 10 against 9 of 10.** Not comparable: `uavsim up` draws a fresh layout every run (the twin's is seed 1),
   and all four misses lie beyond the line's reach at `R_COMM` 50. B02's F6 (`7110f51`, 07 D135, after this flight)
   widens the line at 50 to 87 % of the area.
3. **Chain whole at 355.7 s against 391.8 s.** Not the same measure: the twin's figure is its own chain-whole event; this
   one is the first runner `topology` event with 16 airborne drones all connected.
4. **Tracking is now tight everywhere**, the turns included (1.44 m against 24.71 m in flight 2): B02 step 6 (07 D120,
   the sweep's turns) is in `487ddea` and not in flight 2's `9451622`.
5. **4 false loss alarms remain**, so flight 2's guess (the GCS's schedule `t_start` ahead of the drones') is **not
   supported**: the GCS now has the drones' schedule and the alarms are still there. They fit the measured gaps in the
   route to the mast (about one on-station drone at a time has none at `R_COMM` 50): the GCS expects a route where the
   radio graph has none for 7–46 s.

### What the autonomy must change, and follow-ups

| # | What | Owner |
|---|---|---|
| a | The `uavsim` runner should write `SafetyLayer.interventions` (count, acting count, and the list with `tag`) into its `mission_end` event, as the twin does, so the next flight measures D131 item (2) directly | B09's file (`runner.py`); for the next `uavsim` flight's brief |
| b | GCS loss alarms at `R_COMM` 50: `silent_where_route_expected` fires while the radio graph has no route for that drone (4 alarms, all recovered) | B04 step 2 (false "drone lost" alarms) |
| c | Coverage at `R_COMM` 50: 6 of 10 here, the four misses beyond x 96.6 m | B02 F6, built (`7110f51`): the next `uavsim` flight should fly it |
| d | The waiting point at `R_COMM` 50 is out of radio range of the mast (59 m) and of the gate (53.9 m), so an entrant waiting there has no route (320 drone-seconds) | reported, not a fault; B02 may decide |
| e | F5's effect (drones holding rosters) is not visible in the log: `conveyor_entry` has no `roster_h`, and with 0 hand-overs and 0 withheld turns nothing depended on a roster | the next flight with a failure injected (B05) |

**Does the analyser's fleet at `R_COMM` 50 look flyable? Yes, for this case.** 20 drones flew the full mission
at the organisers' default range in `uavsim` with no hard-constraint event, every drone home on its own pad, every
landing inside the budget with about 9 s to spare, and tracking within 3 m on station and at the turns. It
takes about 6 wall hours (real-time factor 0.14). What it does not yet do there is cover the area (75.5 % of the
width, 6 of 10 sites in this layout), which is B02 F6.

### For the reviewer

- The pose checks to re-run: `bag_check_flight3.*`, `apron_gap_flight3.*`, `pairs_by_window_flight3.txt` (README).
- `tools/uavsim_line_check.py` gained `over_r_comm_where_s` (`d48cbc8`); its other figures are unchanged (the
  flight 3 run before and after the change gave the same 632 s).
- **Not verified:** command changes of the safety layer (not logged, above); whether the drones held rosters (e);
  any disturbance (none was injected).
- Two flights at once on the machine were not tried again (B05's time-boxed side step, 07 D134, is B05's).

---

## Review

Reviewer, 2026-11-18, a fresh session on the Mac (`cdawn-review`). **Verdict: accepted with follow-ups.** Flight 3's
pose-level figures reproduce from the raw pose log with a decoder and scripts of my own (no project code: the CDR
messages of `/uavsim/poses` are read straight from `bag_0.db3`, the judges' definitions of `uavsim/review.py`, S47).
The two figures where my definition differs from the worker's differ in the safe direction. Nothing was flown. Evidence,
with every command: [`eval_results/b09_review_20261118/`](../../eval_results/b09_review_20261118/README.md).

### What I re-ran

The archive's SHA-256 (`fd1c7c81…b23fb10a`) and every entry of its `SHA256SUMS` match. The pose log: 29728 samples,
20 vehicles in every sample, one every 0.101 s, no gap over 0.5 s. Times below are **pose time**, which is also the
runner's event time; the Result's "mission" times are that minus `t_start` (24.13 s).

| Quantity | Result | Recomputed (`uavsim`, flight 3) | |
|---|---|---|---|
| Closest airborne pair | 24.94 m, drones 1 / 4, "mission 767.3 s" | **24.937 m**, drones 1 / 4, pose time 791.3 s (= mission 767.2 s): 20.05 m and 44.97 m above their pads, 0.80 m apart horizontally, over the apron. The next three 24.97–25.00 m, the same one-over-the-other. 0 samples under 20 m; the 8 under 25 m are all between the two layers | reproduces |
| Longest sortie; over 1200 s | 1161.53 s; 0 of 38 | **1161.53 s** (drone 17, 514.66–1676.19 s); 38 sorties, 0 over, 38.47 s to spare; drones 18 and 19 fly once, the rest twice | reproduces |
| Every drone home | 20 of 20, 0.01–0.07 m | 20 of 20 on the ground at the end, 0.012–0.069 m from the first pose; none airborne at the end | reproduces |
| Landings against D129's 34.5 s tripwire | max 27.99 s, 0 of 38 over | **scheduled descent start → ArduPilot's own `Disarming motors`: 26.29–26.98 s, median 26.58, 0 over.** The Result's "disarm" is the runner's `sortie_end`, 0.17–1.36 s after ArduPilot's, so its 27.99 s is conservative. → touchdown (pad + 0.3 m): 23.93–24.77 s. The flown descent starts 0.64 s (max 0.92) after the schedule | reproduces, conservatively |
| Route to the mast at `R_COMM` 50 | 92.5 % | **92.51 %** (36141.6 of 39068.6 airborne s; every vehicle relays, mast at (−365, 0, 10)) | reproduces |
| Take-off climbs over a nearby landing (D131 item 2) | 0; next arming 8.97–10.01 s after the disarm | **0** climbs (below 19.5 m, rising) from a pad within 25 m during any descent; closest lander–neighbour while both airborne in a descent 31.13 m; ArduPilot arming ≥ 10.16 s after ArduPilot disarm (the Result's figure, `sortie_end` → our command, is the conservative one) | reproduces |
| Sites; the line's reach | 6 of 10; misses at x 154–221 m; line to x 96.6 m | Reported markers 2, 3, 4, 5, 7, 8. Ground truth, read after the run (S17): the misses 0, 1, 6, 9 lie at x 214.1, 221.3, 184.5, 154.2 m; furthest pose on the 20 m layer x 96.6 m; the analyser on `487ddea` plans slots to x 96.5 m (`gate_check_b10_487ddea.txt`) | reproduces |
| Geofence | not in the Result | Poses x −374.1 … 96.6 m, y −226.7 … 226.8 m: inside the analyser's fence (`ChainInputs.fence`, x −399 … 250, y −250 … 250) by at least 23.2 m. No exit | added |

`python tools/verify_all.py` on `main` (`3c9499f`): see "Audits" below.

### Findings, by weight × size of the gap

1. **Mission completion (25 %): the line's reach, not the flight, lost the four sites.** Every miss is 57–125 m east of
   the furthest search pose, and the plan put that edge at x 96.5 m. B02's split chain (07 D135) plans slots to
   x 223.5 m at 50 (`gate_check_b10_3c9499f.txt`). At each missed plate's own sweep row (`reach_3c9499f.txt`,
   arithmetic) it reaches three of the four: markers 0, 1 and 9 lie 4.9–19.1 m from a search slot; **marker 6 (188, 205)
   does not** (the line ends at x 99.0 m on that row, near the sweep's end, where the arm is longest). Marker 0 appears at
   1800 s, one pass (97.7 s) before the line end. So this layout tests the split chain's reach directly: at most 9 of
   10 (estimate). It has flown only in the twin. **Follow-up: brief B10 flies it**, on this layout
   (`uavsim up --seed 836204161`).
2. **Safety (10 %): the closest pair of every conveyor flight in `uavsim` is now the layer crossing over the apron,
   0.06 m under the 25 m the two layers plan** (24.94 m; heights 20.05 / 44.97 m). 4.94 m above `R_SAFE`. The split
   chain keeps both layers, so B10 will meet the same crossing; it is a gate there only at `R_SAFE`. Not a fault.
3. **Communication and relay (25 % + 20 %): the safety layer's interventions are still not logged in `uavsim`** (Result
   follow-up a; 07 D136), so command changes on take-offs because of airborne traffic, and anywhere else, are
   unmeasured. The split chain adds new motion (the line slides along itself, the arm straightens at the sweep's ends),
   which is where they would show. **Follow-up: brief B10, step 1.**
4. **Records (small).** The Result mixes two clocks: "mission" (runner time − 24.13 s) in the brief's tables and pose
   time in `bag_check_flight3.txt` (791.3 s for the 767.3 s encounter), and calls the runner's `sortie_end` "disarm".
   Both are conservative or harmless here; B10 names the clock and uses ArduPilot's `Disarming motors` for the disarm.
   The hard-constraint row listed no geofence check; it is above, and B10's gates list all five.
5. Follow-ups (b) false loss alarms → B04 step 2, as the Result says; (d) the waiting point out of radio range at 50 →
   B10 measures it again on the split chain (its arm keeps a slack so that a waiting point exists, 07 D135); (e) rosters
   → B05. Accepted as assigned.

### Audits

`python tools/verify_all.py` on `main` at `3c9499f` (code unchanged since B02's seventh session), macOS arm64: **PASS**, 348 passed, 1 skipped (14 min 24 s), hardcode and fair-play audits pass, every cited `S#` in the ledger, no upstream drift (`verify_all_3c9499f.txt`).

### Plan

W2.8 ☑ (`docs/05_PLAN.md`). The new task is a brief of its own: [B10](B10_split_chain_flight_in_uavsim.md), plan step
W2.9 (07 D137). Not verified: anything in the safety layer (not logged), and any disturbance (none was injected).
