# B02 · Build the conveyor line on the calibrated twin

Status: **sixth session reviewed 2026-11-18, accepted with follow-ups; kill criterion not met** (07 D131; `## Review, sixth session` at the bottom; the seventh session's task, F6, F8 and F11, is still to be written) · was: done, awaiting review (sixth worker session, 2026-11-18: F1 `1d771bc`, F3 `ebfdc2f` + `24713cf`, the gate batch on `8d8df0a`, F2 and task item 5 `487ddea`; 07 D127–D130; `## Result, sixth session` at the bottom) (fifth session reviewed 2026-11-18, accepted with follow-ups, step 4's fill rejected as it stands, 07 D123; `## Review, fifth session` at the bottom) · written 2026-11-16 by the reviewer, cut down to the
current task on 2026-11-17 (07 D91) · plan steps **W3.3, W3.4, W5.1, W5.2 (twin side), W5.4** in
[05](../05_PLAN.md) · machine: **any** (nothing here needs the organisers' simulator) · decisions
it implements: 07 **D60–D63, D67–D70, D88, D89, D92–D101** · design: [00 §4](../00_STRATEGY.md).

Read first: `CLAUDE.md`, `docs/STATUS.md`, 00 §4 and §8, then this file. Nothing else is needed to
start. Use the project's virtualenv (the bare `python` command does not exist on the Mac).

**Files this brief owns** (brief B03 runs at the same time on the simulator machine and must not
edit these): everything under `cdawn/autonomy/`, `cdawn/twin/`, `cdawn/models/`, `cdawn/comms/`,
`cdawn/eval/`, the `policy`, `vehicle`, `sensors`, `health`, `apron` blocks of `scenarios/*.yaml`,
and `tests/` for those. **Do not edit** `cdawn/backends/uavsim/`, `tools/uavsim_*`, or the
`uavsim:` block of the scenario: those belong to B03.

---

## Where this stands (2026-11-18, after the fifth review)

- **Part 1 (calibrating the twin) is closed** (07 D84). No landing time is taken from the twin.
- **Built** (fifth session, 07 D109–D122; the whole task and Result, word for word:
  [B02_history_20261117_18.md](B02_history_20261117_18.md)): the take-off counts ArduCopter's arm-to-air
  time; a live `T_MAX_BATTERY` change rebuilds the schedule on every drone; the end rule; the entrant follows
  the gate drone in (the mast link at `R_COMM` 50); a fill at the apron's take-off rate; repair by launch turns
  handed over by the GCS; the sweep's turns at a rate every slot can follow, and a safety layer that leaves
  pairs on their schedules to the schedule; the GCS in conveyor mode; one holder per confirm task.
- **Reviewed 2026-11-18: accepted with follow-ups; step 4's fill is rejected as it stands** (07 D123;
  `## Review, fifth session` at the bottom). The check set, gate item 2 and `verify_all` reproduce exactly.
  Two hard-constraint defects lie outside the check set, both in the twin:
  - with the slow first take-off of a run that `uavsim` shows (launch → velocity control up to 20.25 s; the
    schedule plans 9 s), the fast fill breaks `R_SAFE` on the apron: **12.38 m** at `R_COMM` 100. Step 4 did
    this; on `3348fde` the same delay keeps 25.0 m;
  - a live `T_MAX_BATTERY` drop **during rotation** (the check set drops it at 300 s, just after the fill) runs
    **8–15 batteries flat**, and at 900 s breaks `R_SAFE` once (12.78 m). This is older than the session (the
    code before it: 6 violations and 7–8 flat); D113 removed the energy backstop that kept a drone off a flat
    battery.
- **Measured in the twin on `f374eeb`** (seed 1, one flight per case; `eval_results/b02_review5_20261118/`):

  | | `R_COMM` 100 | 75 | 50 (the organisers' default) |
  |---|---|---|---|
  | `baseline`: connectivity, reports inside 10 s, found | 97.5 %, 10 of 10, 10 | 97.0 %, 10 of 10, 10 | 93.6 %, 8 of 10, 8 (the line covers 67.5 % of the width) |
  | `fail1` / `fail3` / `combined` connectivity | 87.5 % / 81.6 % / 78.9 % | | 79.3 % (`fail1`) |
  | closest pair, every check-set flight | 25.0–25.02 m | | 25.01 m |
  | last drone down (`mission.duration_s` 2400 s) | 2935–3015 s | 3018 s | 2955 s |

- **In `uavsim`:** brief B09's flight 1 flew the take-off change (`3348fde`: 25.69 m at the gate, no
  hard-constraint event); its flight 2 flies `9451622`, which carries steps 1–3 and the runner's end rule.
  Steps 4–8 have not flown there.
- **Kill criterion** (00 §4): not met. It is decided on the gate batch, flown on F1's commit by **2026-11-19**,
  and reported at the 05 §2 checkpoint of Fri 2026-11-20 (07 D126).

## Next task, sixth session (worker)

Same way of working as the fifth session (07 D102): no review between steps, a commit per step with its tests
passing, the check set after every step, `## Progress, sixth session` kept current at the bottom of this file
and pushed after every step. **Fly the check set with two more flights from now on**: `baseline` at `R_COMM`
100 and 50 with `uavsim`'s take-off delays in the twin's physics only (the run's first launch 20.25 s, every
later one 7.3 s, launch command → velocity control; B03 review `takeoff_delay.txt`). The pattern is
`eval_results/b02_review5_20261118/fly_extra.py` (`REVIEW_FIRST_ARM_S`, `REVIEW_ARM_S`). A hard-constraint
event in any of the thirteen that the review's flights did not have is fixed before the next step.

1. **F1: the fill and a late take-off** (finding 1; blocks every `uavsim` flight of the fast fill).
   **Gate:** the thirteen flights above at seed 1 with no hard-constraint event, and gate item 2 at 50, 75 and
   100. Report the closest pair of the two delayed flights against 25 m. **Reach:** `3348fde`'s fill holds
   25.0 m at `R_COMM` 100 with the same delays (one flight, `slow_takeoff_3348fde/`). How is yours to choose.
   Say in Progress which commit carries it: brief B09's next flight waits for it (07 D124).
2. **F3: decide `apron.landing_budget_s`** (owed since the B08 review; not in the fifth Result). In `uavsim`
   the conveyor's own landings took 27.3–28.0 s from the scheduled descent start to disarm (34 landings, B08
   and B09), and B03's scripted ones 29.5–36.25 s. Analyser estimate on `f374eeb`: 36–38 s gives 75.5 % of the
   width at `R_COMM` 50 (67.5 % today) and the full width at 75 and 100 (96.25 % today)
   (`budget_sweep.txt`). Decide with the analyser at all three ranges, fly the check set, and say whether B09
   should fly it.
3. **The gate batch (gate item 4)** on the commit that carries F1 (and F3 if done), as written below and with
   07 D126's reading: connectivity ≥ 90 % and reports inside 10 s ≥ 9 of 10 at `R_COMM` 100 are asserted for
   `baseline` and `ber_1e-4` and reported for the other four profiles; zero hard-constraint events in every run
   stays asserted. Add, reported only: the two delayed take-off flights and the four drops of item 4 below, at
   seed 1. Due **2026-11-19**, with `tools/compare_batches.py` against the Part 1 baseline per range. If a run
   breaks a hard constraint, the kill question goes to the review with the trace.
4. **F2: a live `T_MAX_BATTERY` drop at any time** (finding 2). Use `cdawn-ideate` first: write two or three
   options in Progress. Up to four attempts. **Gate:** drop to 15 min at 900 s and at 1200 s, `R_COMM` 100 and
   50, seed 1: **0 separation violations** (reached today at 1200 s, not at 900 s). **Reported, not asserted:**
   flat batteries and overtime sorties against today's 8, 15 and 9 flat, with the twin's `tolerated` count
   beside them. Zero flat batteries is the requirement (CLAUDE.md §3.6) but nobody has shown it can be
   reached after a drop that leaves several drones short at once, with one landing at a time on pads 6 m
   apart: write what limits it, by arithmetic, and the best count. D112(1) is withdrawn (07 D125): the
   order that lands the most drones in time is not oldest first. `endurance_drop` at 300 s must stay at 0.
5. **Small items:** the analyser says "limited by fleet" for the fleet it was asked to size when one more
   drone would change nothing (`analyser_fleets.txt`: at `R_COMM` 50 fleet 19 says `fleet`, 20–24 say
   `apron`); the comment at `cdawn/autonomy/agent.py` (the conveyor backstop) cites D112 for D113; the last
   drone down in STATUS and 01 is the step-2 figure, not 2935–3018 s.
6. **Then stop**, turn Progress into `## Result, sixth session` and set Status to **done, awaiting review**.

**Not in this task** (decided by the review): coverage at `R_COMM` 50 beyond what F3 gives. The line is
limited by the apron at every fleet from 20 to 24, so the markers in the eastern third are never found at
the organisers' default range (mission completion, 25 %). That is a design question for the next review,
after the batch; ideas go to 08 meanwhile.

**You decide alone**, **Never, whatever else**, **Attempts** and **Stop**: as in the fifth session
([history](B02_history_20261117_18.md), "Next task, fifth session"). The rules of this brief below apply.

---

## The three rules (07 D88)

1. **Scheduled moves come from the clock.** A drone's slot is `1 + the number of step times since
   its own entry`. Normal rotation needs no message, so a lost message cannot upset it.
2. **Withdrawn for a chain flown on the clock (07 D93, D98).** It read "a message may always make a
   drone hold or slow". A hold is a move off the schedule, and the drone behind does not hold with
   it: holds on stale beacons closed pairs to 21.73 m. The protocol does not hold on what it hears;
   the safety layer stays underneath as the last line (step 6).
3. **A message, or a silence, may move a drone off its schedule only if the move is safe when the
   message is wrong or the silent drone is still there.** Agreement on slot numbers is needed
   only in the end, never at every instant.

**Why rule 3.** A neighbour that hears nothing cannot tell a drone that is gone from one flying
with its radio off or jammed (the control panel has a radio-off switch and interference zones;
"communication outages" are a stated disturbance `[S58]`), or from a live one whose beacons were
lost: with independent losses a live neighbour is silent for a whole 5 s timeout 0.24 % of the
time at 30 % loss, 7.8 % at 60 % and 33 % at 80 % (arithmetic). The bit-error slider runs from 0
to 1 `[S25]`, so no loss rate is a bound.

**With no repair at all** a hole left by a lost drone rides outward one slot per step and leaves
at the far end; the line outboard of it is cut off until then (up to 16 × 66 s, about 17 min, at
`R_COMM` 50: estimate). Safe at every loss rate, poor for recovery: the floor a repair must beat.

## The conveyor line: required behaviour (W3.3, 07 D60–D63)

The design is in 00 §4. What follows is what the code must do. Steps 1 to 8 above say what to
build first; the rest of this section is for step 3 and for the sessions after it.

**Geometry (`cdawn/autonomy/formation.py`, new, pure functions, no state, no I/O).**
- Inputs: the manifest (extent, GCS pose, pad positions), the live `R_COMM`, `R_SAFE`,
  `T_MAX_BATTERY`, scenario policy values, the camera footprint at `policy.search_agl_m`, the GPS
  time.
- Slot spacing `d = min(policy.relay_spacing_fraction × R_COMM, across-track footprint × (1 −
  policy.lane_overlap))`, and never below `R_SAFE + policy.separation_buffer_m` (if it would be,
  the configuration is infeasible: say so, `[S32]`).
- Search slots: on an east–west line across the forest, enough of them that the footprints cover
  the full width; the line's north–south position is a triangle wave in time at
  `policy.search_speed_mps` between the forest's edges, inset by half the along-track footprint.
- Link slots: slot 1 is a fixed **gate relay**; the rest are the **arm**, one smooth curve of
  constant length with two equal bends (07 D68). Built in `formation.py`: see "What exists
  already".
- Output for slot number `i` at time `t`: position, velocity, and which layer. Also: the number of
  slots, the rotation period, the fleet needed (below).
- Everything is derived; nothing about 500 m, 24 pads, 20 m or 50 m is typed (04).

**Slots and steps (on board; works with no GCS and with lost packets).**
- Each chain drone knows its slot from the clock (rule 1) and broadcasts its position and entry
  step in its beacon.
- **Entry:** one launch per step time. The entrant takes slot 1 as every chain drone moves one
  slot outward, all in the same direction at the same time.
- **A lost drone** leaves a hole, and nobody on the chain moves for it (a move along the chain
  only moves the hole, 07 D97). A spare is given the lost drone's later launch turns (step 5, 07 D99).
- **Exit:** a drone whose slot number exceeds the number of slots leaves: over the last slot it
  climbs straight up to the return layer (first checking, by beacons, that no drone on the return
  layer is within `R_SAFE + buffer` horizontally), then flies home on the return layer at
  `vehicle.v_max_mps` (D67).
- **When to launch.** Normal rotation: one launch every `formation.design().period_s` on the GPS
  clock, flown exactly as the analyser's schedule (`landing_start_s`, `sortie_s`; 07 D69). Start
  of the mission: one launch per apron cycle until the chain is full. The GCS grants take-off when
  it is reachable (existing `Plan.takeoff_clear`); if no plan has arrived for
  `health.fallback_return_s`, pad drones apply the same clock rule themselves.
- A drone must be home within `T_MAX_BATTERY` whatever happens: the existing energy trigger stays
  as a backstop. A mid-chain drone that hits it leaves by the exit procedure from where it is,
  and its slot becomes a hole.

**Traffic (07 D61).**
- Two layers: search (`policy.search_agl_m`) and return (`R_SAFE + policy.separation_buffer_m`
  above it). Replace the four-layer `BAND_LAYER` scheme for this mode; nothing on task flies above
  the search layer.
- Outbound drones travel slot to slot on the search layer. Return-layer traffic is one-way toward
  the apron, on the line's own track then the link segment, in trail.
- Layer changes only over the last slot (or the early-exit point) and over the drone's own pad.
- Count `SafetyLayer` interventions per run as a metric (`safety_interventions`). The target is
  zero in undisturbed runs; each one in a batch is a planner fault to trace.

**Apron (07 D62).**
- Take-off: straight up to the search layer, then out to slot 1.
- Arrival: on the return layer to above the own pad, then straight down. No hold ring in this
  mode. At most one drone over the apron on the return layer at a time; others wait in trail on
  the return track, `R_SAFE + buffer` apart.
- One vertical movement at a time among pads closer than `R_SAFE + buffer` (compute from the
  manifest's pad positions; pads farther apart than that may be used together). A take-off
  counts as finished when the drone is `R_SAFE + buffer` clear of the apron horizontally.
  Landings have priority over take-offs; among landers, least endurance first.
- Scenario block `apron`: `landing_budget_s` (arrival over the own pad → disarmed) **45 s** and
  `takeoff_cycle_s` (take-off command → clear of the apron) **19 s**, measured by B03 in the
  organisers' simulator with this procedure (`eval_results/uavsim_apron_20261116/`). Never take
  them from the twin (07 D72). The 45 s already runs to disarm: the conveyor's period must not
  add the hand-off `vehicle.landing` a second time (07 D80).
- **Apron capacity is a hard limit on the size of the chain, whatever the scheme.** Every airborne
  drone must land once per `T_MAX_BATTERY`, so the apron must complete one landing and one
  take-off per rotation period `P`. If a landing and a take-off cannot overlap, the chain can have
  at most `(T_MAX_BATTERY − take-off − flight home − landing budget − reserve) / (landing_budget_s
  + takeoff_cycle_s)` slots. A take-off and a landing **may** overlap when their two pads are
  farther apart than `R_SAFE + buffer` (compute from the manifest; choose the launch order to use
  it). The analyser must apply this limit and say when it, not the fleet or the radio range, is
  what shortens the line.

**Mission logic.**
- A decoded marker is a find: report it at once with its image and keep the line moving. No
  confirm orbit in this mode (the RGB decode is the confirmation). Duplicate decodes of a known id
  are not re-reported.
- **Emergency region** (existing `GCSBrain.emergency`): the sweep turns toward it at once and
  passes over it; log `emergency_response_s`.
- **End:** when every marker id in the manifest has a delivered report, or at `mission.duration_s`
  minus the time to land the airborne chain at the apron's rate, launches stop and the chain
  unwinds from the far end. Every drone ends on its own pad (metric `all_home`).
- **W3.4:** at `sites.timing.window_s[1]` the chain must be full: do not let the unwinding rule or
  a rotation gap leave the line short at that moment.

**Analyser (07 D63).** Extend `cdawn/autonomy/relay.py::feasibility` (and
`GCSBrain.feasibility`): given the live parameters and the fleet, return search slots, link slots,
airborne, rotation period, fleet needed (`airborne + ceil((flight home + landing budget + swap +
take-off) / P)`), the apron-capacity limit above, and, when the fleet or the apron is too small,
the widest line it can hold and the share of the area that line covers connected. The conveyor is used whenever at least that reduced line is
possible; the uncovered share is searched by the existing frontier mode with whatever drones are
left, or left unsearched and reported. `tools/sweep_line_estimate.py` should call the same
function, so the estimate and the code cannot disagree. Launch only the drones the live `R_COMM`
needs; the rest stay on their pads.

**Live changes.** `R_COMM`, `R_SAFE`, `T_MAX_BATTERY` and the fleet may change during a run
`[S22][S26]`. Slots re-space, slots are added (spares launch) or removed (far-end drones exit),
and the period changes, all through the same functions. An `endurance_drop` must not produce an
overtime sortie: when the limit falls, drones that can no longer fit their remaining slots leave
early from the far end inward.

### Where

New `cdawn/autonomy/formation.py`. `cdawn/autonomy/tasks.py` (a `slot` task kind, or the slot
fields on the plan), `agent.py` (a conveyor branch beside the existing states; keep the existing
states working for the frontier mode and the baseline), `gcs.py` (mode selection in `step`,
launch grants, the end rule), `relay.py` (`feasibility`), `safety.py` (`Airspace`: return track,
apron mutex geometry), `observations.py` (`Beacon`: slot and step counter),
`cdawn/eval/metrics.py` (`safety_interventions`, `all_home`, `emergency_response_s`, planned
against unplanned steps as `relay_reallocations` / `planned_reallocations`), scenarios (`policy.mode:
conveyor | frontier`, the `apron` block). The mode switch must leave `policy.mode: frontier`
bit-for-bit as it is today (replay hashes).

### Gate, Part 2

1. **Unit tests on `formation.py`** (property style, many random times and parameters; written by
   the reviewer as `tests/test_formation.py`, see "What exists already": keep them passing and extend them
   for anything you add):
   neighbour distance ≤ `relay_spacing_fraction × R_COMM` and ≥ `R_SAFE + buffer` for every pair
   of slots at every time; every slot inside the geofence; the union of search footprints covers
   the forest width; a step keeps all of that true while drones are in motion; the rotation period
   never yields a planned sortie above `T_MAX_BATTERY`.
2. **Protocol, in metres (07 D88; replaces 07 D85).** The protocol harness carries positions
   along the chain (`formation.slot_point`; height as well for a drone that is leaving).
   **At every tick the closest pair of flying drones is at least
   `R_SAFE + policy.separation_buffer_m` apart.** Cases: filling the chain, three rotations, a
   drone lost at each slot, one lost during a step, two lost at once (adjacent, and apart), **one
   drone flying with its radio off**, 300 s with no GCS. Each at beacon loss **0 %, 30 %, 60 % and
   100 %**, at least five seeds per lossy case. After the chain has settled, at 0 % and 30 %: no
   slot holds two drones. Whether and how fast a hole is refilled is **reported** per case and
   loss rate, not asserted here.
3. `python -m pytest -q` and `python tools/verify_all.py` pass; `policy.mode: frontier` replays
   bit for bit against a run made before this brief.
4. **The 00 §4 gate**, on the calibrated twin: seeds 1–10, profiles `baseline, fail1, fail3,
   ber_1e-4, combined, endurance_drop`, `R_COMM` 50, 75 and 100, fleet from the analyser, into
   `eval_results/w33_<yyyymmdd>/` with `--keep-logs`. At `R_COMM` 100: connectivity ≥ 90 %,
   reports inside 10 s ≥ 9 of 10; mean appearance → detection ≤ 80 s for sites that appear
   after the chain is first whole; the mean over all sites and the Part 1 baseline's on the same
   seeds reported beside it, with the time the chain is first whole (07 D100, D101). In **every** run at every
   range: 0 collisions, 0 separation violations, 0 geofence exits, 0 flat batteries, 0 overtime
   sorties, every drone landed on its own pad once the chain has unwound (the time is reported, not
   held to `mission.duration_s`: 07 D101). `tools/sortie_duration.py` on the logs exits 0.
5. Recovery time after `fail1` and `fail3`: ≤ 15 s at `R_COMM` 100, ≤ 30 s at 50. These are targets:
   a miss is written down as a miss and is not part of the kill criterion. Estimate: 15 s at
   `R_COMM` 100 leaves no room for any wait (the 5 s timeout plus 80 m at `vehicle.v_max_mps`
   is already about 14 s).
6. `tools/compare_batches.py` against the Part 1 baseline, per range.

### Kill criterion (00 §4)

Three working days after Part 2 started: **2026-11-19**. In the words of 00 §4: if the conveyor does
not beat the baseline on connectivity and in-deadline reports at `R_COMM` 100, or cannot reach zero
separation violations, stop, apply the fallbacks of 00 §4 in order and say so in the Result. A miss
on the detection figure, or a gate met at 100 but not at 50, is not a kill: report it and go on.
Where it stands after the fifth review (07 D126): connectivity and reports are far ahead of the
baseline; zero separation violations holds in every check-set flight and fails in two cases outside it
(a late first take-off on the fast fill, F1; a `T_MAX_BATTERY` drop during rotation, F2). Decided on the
gate batch, flown on F1's commit by 2026-11-19, and reported at the checkpoint of 2026-11-20 (05 §2).

---

## Rules for this brief

- Hard constraints are zero-tolerance (CLAUDE.md §3.6). A change that removes a separation
  violation by flying slower is fine; one that hides it (a looser metric, a shorter log) is not.
- Do not weaken a gate, a test or an audit. If a gate cannot be met, stop and write what you
  tried. If you think the gate itself is wrong, say that, with evidence (CLAUDE.md §8).
- Nothing typed that belongs in the manifest, `params.yaml` or the scenario (04). Fair play: the
  autonomy never imports `cdawn.twin` or reads truth.
- Commit after every step that passes its check (CLAUDE.md §6). Record as you go: 06 §D, 07, 05
  status marks (◐, never ☑: the reviewing session sets ☑), `docs/STATUS.md`, 01 for the design.
- Batches run in the background (`--workers N`; the default leaves two cores free); keep working.
- Not in this brief: bit-error handling, GCS outage polish, the console, the fixed-role baseline,
  anything in the organisers' simulator. They are B04, B06, B05.

## If you are stuck

- Two drones keep getting close during a step: make the step sequential from the far end inward
  (the outermost moves first, each next one starts when its neighbour has cleared `R_SAFE +
  buffer`). Slower, always safe.
- The chain at `R_COMM` 50 needs more drones than there are pads: that is expected (00 §4). Use
  the reduced line and report the covered share.
- The calibrated twin makes the old planner look terrible: expected. Do not spend time on it.

## What exists already: the geometry module (reviewer's head start, 07 D68–D70)

`cdawn/autonomy/formation.py` (geometry, the step, sizing and the apron schedule as pure
functions), `tests/test_formation.py` (**gate item 1: 25 property tests, passing**),
`tools/conveyor_estimate.py` (prints what the analyser derives; `--needs`, `--landing`,
`--takeoff`, `--r-comm`, `--manifest`) and the `apron` block in
`scenarios/forest_1km.yaml` are committed. **Nothing flown imports the module yet.** It was written
by the reviewing model, so the session that reviews this brief reviews the module and its tests
too. Read the module's docstring first: it is the contract.

**What to know about the module. Where it and this brief differ, the module is right.**
1. Slot 1 is a fixed **gate relay**, at most one radio spacing from the GCS and `R_SAFE + buffer`
   clear of every pad. The rest of the link chain is an **arm**: one smooth curve of constant
   length with two equal bends (07 D68), not relays on a straight segment and not the single elbow
   of the first head start. That elbow could not fold at `R_COMM` 100, needed a relay to move at
   up to 59 m/s near full stretch, and let the two drones either side of it pass at 13.4–17.9 m
   during a step (computed from the old module; `R_SAFE` is 20).
2. **A step is two phases.** First the drone in the last slot climbs straight up to the return
   layer; nobody else moves. Then every other drone slides one slot outward along the chain at
   the same fraction of the way: `slot_point(ch, w, slot + f)`, or `slot_state(..., slot + f, t)`
   for position and velocity. Do not fly straight lines between slot positions and do not start
   phase 2 early: with no wait, the drone arriving under the leaver comes within 17.9 m of it in
   3D at 6 m/s at `R_COMM` 50 (estimate from the slot spacing and `vehicle.climb_max_mps`; the
   climb takes 8.3 s).
3. **The rotation period** is not a one-line formula. `design` returns `period_s`,
   `landing_start_s` (how long after the step at which it left the line a drone starts its
   descent: it may hold over its own pad on the return layer), `sortie_s`, `apron_mode` and
   `fleet_needed` (07 D69). Take-offs end at step times. Fly exactly this schedule, or change the
   analyser and its tests in the same commit.
4. `covered_fraction` is the share of the width under the footprints, and `reason` says what
   stopped the line being wider: `apron`, `fleet` or `battery…`.

**What the module does not cover and you must build and test (step 3 and the batch).**
- **Entry.** The new drone must reach slot 1 as the gate drone leaves it. Flown naively (the last
  leg of `departure_track` at the same fraction as the gate drone's slide) the two pass at 5.7 m
  at `R_COMM` 50, 17.9 m at 75 and 23.8 m at 100 (estimate from the geometry, all pads, a whole
  sweep). At `R_COMM` 50 the gate is 31 m from the nearest pad, so there is nowhere on the direct
  line that is `R_SAFE + buffer` from both the pads and the gate drone: the entrant waits at the
  search layer over the front of the apron (that is still its take-off: the apron stays busy),
  then follows the leaving drone in, never closer than `R_SAFE + buffer`. It must be in radio
  range of the leaving drone before that drone passes `R_COMM` from the mast (slot 2 is up to
  77 m from the mast at `R_COMM` 50): add a property test for both conditions.
- **The apron is shared.** Frontier searchers land on the same apron. When `reason` is `apron`
  there is no apron time left for extra drones, so "the uncovered share is searched by the frontier
  mode with whatever drones are left" (above) means: only as many as the apron can still rotate.
  Choose the split between a wider line and frontier searchers from a twin batch (00 §8 row 15).
- The sweep reverses instantly at its edges (`sweep_w`): every slot's velocity flips. Decide,
  with the calibrated vehicle response of Part 1, whether a short ramp is needed; if you add one,
  keep `sweep_w` a pure function of time and re-run the property tests.
- The emergency offset beyond the `offset_m` hook; slots and steps on board; the GCS grants.

**What the analyser says now** (`python tools/conveyor_estimate.py --fleet 24 --needs`; table in
00 §4; estimates, not results), with the scenario's measured 45 s landing and 19 s take-off: the
full width at `R_COMM` 75 and 100 (15 and 14 slots, fleets 19 and 18); 75.5 % of the width at 50,
where the apron is the limit (16 slots, fleet 20). Overlapping a take-off with a landing does not
help on the organisers' apron (8 of 24 pads qualify), so `apron_mode` is `sequential`. A 3 m/s
descent would give a 36 s landing budget and a fleet of 23 at `R_COMM` 50 (B03 trial, four
landings; not adopted).

**Carried over from the first two reviews** (details in the history file):
- `formation.py` has not been read line by line by any reviewer. Its tests pass. The Part 2
  review owes it; if something in it looks wrong while you build on it, say so.
- If the gate batch's zero-breach item fails with the structure alone, give the pairwise
  avoidance (`SafetyLayer._conflict`, `_avoid`) the command dead time. Only if needed.
- The agents' approach to a point holds up to an airframe dead time of 1.2 s and fails at 1.5 s
  (they plan with 0.55 s). B03 is measuring the dead time under load.
- On Windows `pytest` cannot collect `tools/uavsim_scale_test.py` (`os.sysconf`; B03's file).
  Report the suite without that file and say so; do not edit it.

## Report back

Under `## Result, sixth session` at the bottom of this file (after `## Progress, sixth session`), then set Status to **done, awaiting
review** (or **stopped**, with why):
1. Per part: what changed (files), the design chosen where the brief left a choice, commit hashes.
2. Per gate item: pass or fail with the evidence path.
3. The score table of gate item 2 (one row per attempt), the flown runs of each step, and, once
   there is a batch, the comparison against the Part 1 baseline per range: finds, appearance →
   detection, connectivity, reports inside 10 s, recovery, separation, longest sortie, safety
   interventions, fleet used.
4. What you could not verify, what surprised you, and anything outside the brief you noticed.

---

## History

Moved word for word to [B02_history_20261116_17.md](B02_history_20261116_17.md) on 2026-11-17
(07 D91; the fourth session by the fourth review). Where older documents cite a section of this brief, it is there:

| Section | What it holds |
|---|---|
| "Part 1", "Result", "Review" | calibrating the twin: decode curve, velocity response, the landing attempts; the half-second dead time found in review |
| "Result, second session", "Review, second session" | dead time adopted (07 D78–D80), calibration table, the baseline batch, the first slot protocol (07 D81); the confirm livelock (D86) and the every-tick finding (D85) |
| "Result, third session" | three protocol redesigns against D85, none passing (07 D87) |
| "Review, third session" | why D85 was the wrong gate; the re-runs (`eval_results/b02_review3_20261117/`); the text of 07 D88 and D89 as first written |
| "Next task, fourth session", "Result, fourth session" | the harness in metres, clock slots (07 D92–D97), the first two flights in the twin, the repair ideation |
| "Review, fourth session" | the re-runs and twelve review flights (`eval_results/b02_review4_20261117/`); the `endurance_drop` breach, the mast link at `R_COMM` 50, why the 80 s gate was restated; 07 D98–D100 |

The fifth session (2026-11-17), word for word, is in [B02_history_20261117_18.md](B02_history_20261117_18.md):

| Section | What it holds |
|---|---|
| "Next task, fifth session" | the take-off item and steps 1–8 with their gates, as the fourth review wrote them |
| "Result, fifth session" | every step's options, attempts, check sets and harness matrices (07 D109–D122) |

---

---

## Review, fifth session

Reviewer, 2026-11-18, on the Mac, a fresh session (CLAUDE.md §8, `cdawn-review`). Scope: the take-off change and
steps 1–8, `d2c4d97` to `59930d6`; the Result is in [B02_history_20261117_18.md](B02_history_20261117_18.md).
Evidence: [`eval_results/b02_review5_20261118/`](../../eval_results/b02_review5_20261118/README.md). **Every
figure here is from the twin** unless it says `uavsim`; I could not fly `uavsim` from here.

**Verdict: accepted with follow-ups. Steps 1–3 and 5–8 are accepted. Step 4's fill is rejected as it stands**
(follow-up F1): with the slow first take-off of a run that `uavsim` shows, it breaks `R_SAFE` on the apron in
the twin, and CLAUDE.md §3.6 rejects a change that raises a hard-constraint event. It must not fly in `uavsim`
before F1. No plan step is marked ☑: W3.3 waits for the gate batch, W3.4 for a checked `uavsim` flight of the
end rule (B09 flight 2).

### What I re-ran

| Check | Worker | Reviewer | Evidence |
|---|---|---|---|
| `python tools/verify_all.py` | 251 passed, 1 skipped | **same**, exit 0 | `verify_all.txt` |
| Check set, eleven flights, on `f374eeb` (code of `59930d6`) | `check_step8/` | **identical** in connectivity, reports inside 10 s, found, closest pair, violations, flat, overtime, longest sortie, safety-layer command changes, all home, last drone down | `check_head/` |
| `baseline` at 50 and 100 from the raw logs, with no `cdawn` code | 93.6 % / 97.5 %; 8 / 10 of 10; 25.01 / 25.02 m | 93.57 % / 97.48 %; 8 / 10 of 10; 25.04 / 25.05 m (1 s samples); longest sortie 1165.8 s | `recompute_raw.py`, `recompute_raw_baseline.txt` |
| Gate item 2 at `R_COMM` 50 and 100 | 0 failed | **0 failed** of 368 and 336 runs; closest pair 25.01 / 25.00 m | `gate2_rcomm50.md`, `gate2_rcomm100.md` |
| `Schedule.shifted` (what the `uavsim` runner flies) against the twin's schedule | — | the same to 0.000000 m over 4000 samples at 50, 75 and 100 and B08's and B09's fleets; longest planned sortie 1180 s of 1200 (580 of 600) | `shifted_check.txt` |

### What I flew that the check set does not (seed 1, one flight each)

| Case | Code | Closest pair | Separation violations | Flat batteries | Evidence |
|---|---|---|---|---|---|
| Run's first launch 13.25 / 15.25 / 17.5 / 18.5 s, later 7.3 s, `R_COMM` 100 | `f374eeb` | 25.02 m | 0 | 0 | `slow_takeoff/` |
| First launch **19.5 s**, later 7.3 s, 100 | `f374eeb` | **17.64 m** | **1** | 0 | same |
| First launch **20.25 s**, later 7.3 s, 100 | `f374eeb` | **12.38 m** (23.2 s: `uav_0` on its out leg over the next pad at about 10 m, `uav_1` lifting off 6 m away on the fill's 21.8 s turn; from the raw logs with no `cdawn` code, 1 s samples: 14.42 m at 23.6 s, both in TAKEOFF) | **1** | 0 | same |
| First launch 20.25 s, later 7.3 s, 50 | `f374eeb` | 24.05 m | 0 | 0 | same |
| Every launch 20.25 s, 100 | `f374eeb` | 24.70 m (2637 command changes) | 0 | 0 | same |
| First launch 20.25 s, later 7.3 s, 100 | **`3348fde`** (fill 69.7 s) | **25.0 m** | 0 | 0 | `slow_takeoff_3348fde/` |
| `T_MAX_BATTERY` to 15 min at 1200 s, 100 | `f374eeb` | 21.6 m | 0 | **8** (5 tolerated overtime) | `drop_rotation/` |
| same, 50 | `f374eeb` | 25.11 m | 0 | **15** (6 tolerated) | same |
| same at 900 s, 100 | `f374eeb` | **12.78 m** | **1** | **9** | same |
| same at 1200 s, 100 | `7f08087` (before the session) | 1.03 m | 6 | 7 | `drop_rotation_pre5/` |
| same at 900 s, 100 | `7f08087` | 12.49 m | 6 | 8 | same |

The twin's take-off delay was changed in its physics only (`fly_extra.py`); the schedule still plans the
scenario's 9 s.

### Findings, by weight × size of the gap

1. **Step 4's fill leaves no margin for the run's first take-off** (safety, hard constraint; blocks `uavsim`).
   In `uavsim` the first launch of a run takes 17.5–20.25 s from launch command to velocity control, median
   19.5 s (B03 review, `takeoff_delay.txt`, 11 runs); later launches 6.95–7.30 s. The schedule plans 9 s
   (07 D106) and the fill now launches every 22.2 s at `R_COMM` 100. From 19.5 s on, the first drone's out leg
   crosses the next pad as that drone lifts off. D109's option (a) was chosen because it kept the ~52 s wait
   at the waiting point "as margin for a slower arming"; step 4 spent that margin, and its own note asked for a
   `uavsim` flight but no twin flight with the measured spread. **The work, not the gate:** the check set
   gives every take-off the scenario's 9 s. → F1, and the check set gains two flights.
2. **A live `T_MAX_BATTERY` drop during rotation still gives hard-constraint events** (safety; the evaluators
   change parameters without a restart from the control panel, `[S25]`, `[S22]`). The check set's
   `endurance_drop` drops at 300 s; after step 4 that is just after the fill, the one moment every drone is
   young. Step 1's twin gate passes there only. The session did not raise these events: separation is far
   better than before (0–1 violations against 6), flat batteries about the same (8–15 against 7–8). But D113
   removed the energy backstop that the brief's required behaviour keeps ("A drone must be home within
   `T_MAX_BATTERY` whatever happens"), and the drones that log `conveyor_battery_short` are the ones that run
   flat (8 and 15 here). **D112(1) is withdrawn** (07 D125): its "no order can do better" was contradicted a
   step later by D117's unwind (10 of 13 over the limit against 13), and the order that lets the most drones
   land in time is not oldest first: a drone that will overrun whatever happens should not take a landing
   window from one that need not (estimate, by the arithmetic of a one-machine schedule; not flown). → F2.
3. **At `R_COMM` 50 a third of the width is never searched** (mission completion 25 %, at the organisers'
   default range `[S22]`). Step 3's two misses are markers at x = 105.2 and 184.7 m; the line's drones reach
   x = 56.5 m (1 s samples). Every marker that was found was reported within 0.2 s, so step 3's target (≥ 9 of
   10 inside 10 s) mixed coverage with latency: **the gate was wrong, not the work**, and the link part of
   the step passed (93.6 %). The analyser says the apron limits the line at any fleet from 20 to 24
   (`analyser_fleets.txt`). A measured landing budget would widen it (analyser estimate, `budget_sweep.txt`):
   36–38 s gives 75.5 % at 50 and the full width at 75 and 100 (96.25 % today). The brief asked for that
   decision; the Result does not mention it. At 50 the calibrated frontier baseline finds 9.8 of 10 (five seeds,
   `compare_w31_metrics.md`) and the conveyor 8 of 10 (seed 1): at the organisers' default range the conveyor
   finds fewer sites today. → F3; the rest of the gap at 50 is the next review's design question.
4. **The batch's connectivity gate cannot be met per profile in the failure profiles** (fault recovery 15 %).
   On the conveyor a seed moves only the markers, so connectivity is the same for every seed: `fail1`, `fail3`
   and `combined` at 100 are 87.5 %, 81.6 % and 78.9 % on `f374eeb`, against ≥ 90 %. With a fleet of
   `fleet_needed` there is no spare for a lost drone's turns (Result, step 5). → 07 D126 (the reading of gate
   item 4). Whether a fleet with spares (all 24 pads) should be flown is B05's question.
5. **In `uavsim` the GCS judges losses on a schedule that is not the one flown** (relay and roles 20 %). The
   GCS builds its own schedule from mission time 0 (`cdawn/autonomy/gcs.py`, `__init__`); the runner gives the
   drones `base.shifted(t_start)` (`cdawn/backends/uavsim/runner.py`, `_attach_conveyor`). Since step 7 the
   GCS judges a silent drone lost from where its schedule puts it, so there it judges against positions
   `t_start` seconds off, and the hand-over of step 5 stays off. → F5 (brief B09's file).
6. **D119 (what the safety layer now leaves alone) is sound.** Two drones each within a quarter of the buffer
   of scheduled points that are at least `R_SAFE + buffer` apart are at least `R_SAFE` + half the buffer apart;
   a neighbour whose last beacon was off its point, or that this drone cannot place, stays traffic, and so does
   every neighbour while the drone itself is off its point (`Agent._conv_traffic`). Two limits matter in
   `uavsim`: the neighbour is judged by position at its beacon's time, not by its velocity or the beacon's age;
   and `uavsim` tracks worse than the 1.25 m tolerance much of the time (B09 scouting flight: on station 95 %
   within 17.24 m), so the layer will act there far more often than the twin's 0. Measured in B09's next flight.
7. **D110 (what the analyser returns):** it never returns an untimeable line (every feasible row of
   `analyser_fleets.txt` and `budget_sweep.txt` is timed). But asked to size the fleet it was given, it says
   "limited by fleet" when one more drone would change nothing: the provenance of every `R_COMM` 50 flight says
   so of a line the apron limits. Minor. → item 5 of the task.
8. **Docs.** The last drone is down at 2935–3018 s on `f374eeb` (535–618 s after 2400 s), not the 2951–2972 s
   of step 2 that STATUS and the Result give; the sweep's ramp added 3.4 s a pass. Corrected in STATUS here.

**Leads I was given, checked after my own pass.** D119: finding 6, sound. D112: finding 2; of its three
restatements, (1) is withdrawn, (2) (`R_SAFE` 20 → 25: the line in the air cannot respace at once) and (3)
(nothing leaves early under D113) stand, with D113 itself part of F2. The note that `d2c4d97` raised
`endurance_drop`'s events: true (8 violations and 2 flat at 50, `check_takeoff/`), removed by step 1 for the
300 s drop only (finding 2); sending `d2c4d97` to B09 was right, it flew 25.69 m at the gate. D110: finding 7,
minor. Step 3's missed gate: finding 3, a coverage limit, not the link.

**Not verified:** anything in `uavsim` (B09's flight 2 was still flying or unchecked); the harness matrices of
steps 1, 2 and 5 beyond gate item 2; frontier mode (step 8) beyond reading the diff; that the organisers count a
pair as airborne while one drone is still lifting off its pad (our twin and `tools/uavsim_bag_check.py` do).

### Kill criterion and the next checkpoint

The conveyor beats the Part 1 baseline at `R_COMM` 100 by far (97.5 % connectivity and 10 of 10 reports inside
10 s on `f374eeb`, against the calibrated baseline's 43.4 % and 3.8 of 10, five seeds: `eval_results/w33cal_20261116/compare_w31_metrics.md`).
Zero separation violations holds in every check-set flight, and fails in two cases outside it (findings 1 and 2),
each with a traced cause; F1 is shown reachable, and neither fallback of 00 §4 removes either cause (frontier mode
breaks `R_SAFE` in 21 of 25 calibrated runs). **Not killed** (07 D126): the question is decided on the gate batch,
flown on F1's commit by 2026-11-19 and reported at the 05 §2 checkpoint of Fri 2026-11-20.

### Brief B09's next flight (07 D124)

**Not `59930d6` as it is**: its fill must not fly before F1. B09's flight 2 already flies steps 1–3 (`9451622`).
**Flight 3 flies the first `main` commit that carries F1** (B02's Progress names it; F3 too if it is there by then),
at `R_COMM` 50 with the analyser's fleet, `T_MAX_BATTERY` 20 min, `R_SAFE` 20, the end rule, until every drone is
home; its twin dry run on the same commit beside it. Before it, the runner gives the GCS the drones' schedule
(F5). No pass mark; what it must measure, beside the twin: hard-constraint events from poses; closest pair at the
apron during the fill (with the first launch's launch → velocity control time), at the gate and between layers;
each fill slide's overshoot past the standing slot and the chain's first whole time (twin 367.8 s); tracking error
at the sweep's turns and its start from rest (`uavsim` scouting: up to 25.67 m; twin after step 6: 1.9 m);
safety-layer command changes and how far they move a slot keeper; the entrant's distance from the gate drone during
its lead, and the seconds a step has no route to the mast (twin: route 93.6 % of airborne time); sites found and
reported inside 10 s of detection, with the line's reach in x; scheduled descent start → disarm for every landing
(F3); the last drone down and the route to the mast during the unwind; GCS loss alarms, hand-overs and withheld
turns. If F1 is not on `main` when flight 2 has been checked, the machine waits: there is no fallback flight.

### Follow-ups

| # | What | Owner | Blocks |
|---|---|---|---|
| F1 | The fill with a late first take-off: no hard-constraint event with `uavsim`'s delays | B02, task 1 | every `uavsim` flight of step 4; the gate batch |
| F2 | A live `T_MAX_BATTERY` drop at any time: 0 separation violations; flat batteries reported, with what limits them | B02, task 4 | B04's `endurance_drop` work |
| F3 | Decide `apron.landing_budget_s` with the analyser at all three ranges | B02, task 2 | B09 flight 3 if done in time |
| F4 | D112(1) withdrawn | reviewer: done here (07 D125) | — |
| F5 | The runner gives the GCS the drones' shifted schedule (`gcs.attach_conveyor`), so loss judgement and hand-over run on the schedule flown | B09 | flight 3 |
| F6 | Coverage at `R_COMM` 50 beyond F3 | next B02 review, after the batch | mission completion at the default range |
| F7 | Analyser's "limited by" label, the D112/D113 comment | B02, task 5 | — |

---

## Result, sixth session

Worker, 2026-11-18, on the Mac (macOS arm64, `.venv`). Every figure is from the **twin** unless it says `uavsim`;
nothing in this session was flown in `uavsim`. Evidence:
[`eval_results/b02_worker6_20261118/`](../../eval_results/b02_worker6_20261118/README.md) and the gate batch
[`eval_results/w33_20261118/`](../../eval_results/w33_20261118/README.md). This section was the Progress note; the
parts below are in the order they were done.

**In short.**

| Task item | Outcome | Commit | Decision |
|---|---|---|---|
| 1. F1, the fill and a late take-off | **gate met**: the thirteen-flight check set has no hard-constraint event; with `uavsim`'s take-off delays 25.02 m at `R_COMM` 100 (was 12.38 m) and 25.01 m at 50; gate item 2 passes at 50, 75, 100 | `1d771bc` | 07 D127 |
| (found on the way) the analyser let a lander hold over its pad while the next one arrived: 11.43 m at `R_COMM` 80 with the 45 s budget, no disturbance | fixed | `ebfdc2f` | 07 D128 |
| 2. F3, `apron.landing_budget_s` | **36.5 s**: 16 slots, 75.5 % of the width at `R_COMM` 50 (67.5 %), full width at 100; check set clean | `24713cf` | 07 D129 |
| 3. the gate batch (gate item 4, read as 07 D126) | **PASS**: 180 runs, 0 hard-constraint events in every run; `baseline` and `ber_1e-4` at 100: 98.0 %, 10 of 10 inside 10 s | flown on `8d8df0a` | |
| 4. F2, a `T_MAX_BATTERY` drop at any time | **gate met**: 0 separation violations in all four drops (was 15.25 m and 10.47 m); flat batteries 3–5 (was 8–10; best possible by arithmetic 1–4) | `487ddea` | 07 D130 |
| 5. small items | the `fleet` label, the D113 comment; the last-drone figure needed no edit | `487ddea` | 07 D130 |

**Kill criterion (00 §4): not met.** At `R_COMM` 100 the conveyor beats the Part 1 baseline on connectivity and
in-deadline reports by far (paired, seeds 1–5: 93.5 % against 43.3 %, 9.6 of 10 against 3.5), and zero separation
violations holds in every one of the 180 batch runs and, after F2, in every drop flight. The two separation failures
of the batch's reported drop flights were on `8d8df0a`, before F2. The decision is the review's (07 D126).

**For brief B09:** flight 3 should fly `487ddea` (or a later `main` commit); with no `T_MAX_BATTERY` drop it flies
exactly as `24713cf`. At `R_COMM` 50 the analyser's fleet is 20 and the line 16 slots. Watch `conveyor_launch_held`
and `conveyor_takeoff_late` beside the apron's closest pair, and every landing (scheduled descent start → disarm)
against D129's 34.5 s tripwire.

### F1: the fill and a late take-off: done (07 D127)

**Commit: `1d771bc`** on `main`. Brief B09's flight 3 should fly it (07 D124); F3 is not in it.

**Cause** (the review's trace, confirmed): the drone whose autopilot hands over late chased the clock: at hand-over
its setpoint was already on the out leg, so it flew out while still climbing, at about 10 m over the next pad, as
that pad's drone lifted off on its turn. The fill launches every 22.2 s at `R_COMM` 100, exactly the apron's hold of
one take-off, so nothing absorbed the lag.

**Options weighed.** (a) Plan a margin into the fill for the slowest first take-off (a scenario value of 20.25 s):
deterministic, but it costs about 11 s on every fill step (13 × 11.25 s at `R_COMM` 100) and covers only the delay
we happen to have measured. (b) Plan the margin for the run's first launch only: cheap, but rests on a `uavsim`
habit (only the run's first arming is slow). (c) **Chosen:** react to the lag as it happens, in two parts that are
each safe when the message behind them is wrong: the late drone flies its own take-off late instead of chasing, and
the next drone holds on its pad while the late one is near. No margin is paid when nobody is late.

**What was built** (`cdawn/autonomy/conveyor.py`, `agent.py`):
- `Schedule.where_late(t, e, pad, late)`: the take-off, out leg and wait `late` seconds behind the plan; the drone
  leaves the waiting point when the plan says or as soon as it is there (`enter_start_late`), and from the gate on it
  is on the clock. `late_limit_s(e)`: the latest it may run and still hold slot 1 before slot 1 next moves (fill:
  14.8 s at 100, 13.8 s at 50). `apron_path_m`: distance from a pad to the rest of a take-off's way out.
- `Agent._conv_takeoff_late`: the lag is fixed when its height reaches `handoff_m` less 0.5 m (the `uavsim`
  runner's own test). `Agent._conv_apron_held`: a pad drone does not launch while it hears a drone in TAKEOFF that is
  off its schedule (by more than a quarter of the buffer, as D119) and whose rest of the way out is within `R_SAFE +
  buffer` of its pad. A held turn survives a GCS roster (the first try lost it: the roster re-picked the next turn
  from "now", uav_1 skipped its turn silently and the chain was whole only at 475.8 s). The missed-turn rule ends a
  hold at the earlier of half the take-off and `late_limit_s`.

**Gate** (thirteen flights at seed 1, no hard-constraint event; gate item 2 at 50, 75, 100): **met.**

| Check | Result | Evidence |
|---|---|---|
| Thirteen-flight check set | 0 hard-constraint events in all thirteen | `check_f1/table.md` |
| `baseline`, `uavsim`'s take-off delays, `R_COMM` 100 | closest pair **25.02 m** (was 12.38 m on `f374eeb`; reach: `3348fde` 25.0 m), chain whole 293.8 s, 10 of 10 inside 10 s, 67 safety-layer command changes (during take-offs, drones off their schedules) | `check_f1/delayed/` |
| same, `R_COMM` 50 | closest pair **25.01 m**, chain whole 367.8 s, 8 of 10, 4 command changes | same |
| The eleven flights of the fifth check set | **identical to `f374eeb`** in connectivity, found, closest pair, violations, flat, overtime, longest sortie, command changes, chain whole, all home, last down, hand-overs | `check_f1/`, against `../b02_review5_20261118/check_head/` |
| Gate item 2 | 0 failed of 368 / 352 / 336 runs (the harness flies `ClockPilot`, which this change does not touch) | `gate2_f1_rcomm{50,75,100}.md` |
| `tests/test_conveyor_late_takeoff.py` (new, 6 tests) | B08's fleet with the first launch 20.25 s: **8.11 m** with the fix switched off in-process, ≥ 22.5 m with it | |
| `python tools/verify_all.py` | exit 0, 259 passed, 1 skipped (2 of them brief B09's tests, uncommitted at the time) | `verify_all_f1.txt` |

**Changed test:** `tests/test_conveyor_takeoff.py` (`first_arming_15s`) judged "reached the waiting point" before the
clock's entry time; a late drone now arrives later and leaves when it is there, so the test judges each drone by its
own entry time (`enter_start_late`). The check, at most 2 m past the waiting point, is unchanged.

**Not covered:** a late take-off during rotation meeting a planned landing (the hold watches take-offs only;
`uavsim`'s relaunches took 9.0 s, the planned value); a late drone whose beacons are not heard (its neighbour
launches on the clock, as before); a lag beyond `late_limit_s` once airborne (logged as `conveyor_takeoff_late`
with its limit; it would chase slot 1). In `uavsim` the take-off is measured, not proven, by B09's flight 3.

**For brief B09:** flight 3 should fly `1d771bc` (or a later `main` commit that carries it). Watch `conveyor_launch_held` and
`conveyor_takeoff_late` in the event log beside the apron's closest pair.

### F3: the landing budget, and a defect in the analyser found on the way (07 D128, D129)

**Twin landings** (`landing_times.py` on `check_f1`'s logs; scheduled descent start → touchdown): 23.1–25.7 s at
`R_COMM` 100, 23.7–26.4 s at 75, 31.0–31.4 s at 50. `uavsim`: 27.3–28.0 s for the conveyor's own landings (B08, B09;
34), 29.5–36.25 s for B03's scripted ones.

**The defect (07 D128, commit `ebfdc2f`).** With 38 s, gate item 2 failed (`lost_slot_8`, no loss: 5.93 m). The plain
`rotations` case fails too: the analyser had each lander hold over its own pad on the return layer for 53.6 s, until a
later step, and the next leaver arrived over the next pad, 6 m away, while the first was still there or descending.
**The scenario's own 45 s does the same at other ranges the evaluators may set: 11.43 m at `R_COMM` 80 and 13.42 m at 90,
`T_MAX_BATTERY` 20 min, no disturbance** (`hold_gate2_45.txt`). At 50, 75 and 100 it plans no long hold, which is why
no check-set flight showed it. Fixed in the analyser (`formation._period`, `_apron_reach`): the next leaver may come
within `R_SAFE + buffer` of any pad only after the previous lander is `R_SAFE + buffer` below the return layer. After:
all ten points re-flown at 25.02–26.00 m, 0 breach ticks; the three check-set lines unchanged.

**The decision (07 D129): `apron.landing_budget_s` 36.5 s** (was 45 s), counted from the scheduled descent start to
disarm. The analyser after D128 (`budget_f3.txt`, estimate):

| budget | `R_COMM` 50 | 75 | 100 |
|---|---|---|---|
| 45 s (before) | 15 slots, 67.5 %, fleet 19 | 14, 96.25 %, 18 | 13, 96.25 %, 17 |
| 40 / 38 / 37 s | 15, 67.5 %, 19 | 14, 96.25 %, 18 | 14, **100 %**, 18 |
| **36.5 s** | **16, 75.5 %, 20** | 14, 96.25 %, 18 | 14, **100 %**, 18 |
| 35 s | 16, 75.5 %, 20 | 15, 100 %, 19 | 14, 100 %, 18 |

36.5 s is the longest budget that widens the line at the organisers' default range and covers every landing measured
(`uavsim` worst 36.25 s, the conveyor's own 28.0 s; twin 31.7 s). 35 s would give the full width at 75 too, but is
below a measured landing. **Tripwire:** should a conveyor landing in `uavsim` take more than 34.5 s from its scheduled
descent start, go back to 40 s.

| Check (36.5 s, twin, seed 1) | Result | Evidence |
|---|---|---|
| Thirteen-flight check set | 0 hard-constraint events, closest pair 25.00–25.02 m | `check_f3/table.md` |
| `baseline` at 50 / 75 / 100 | 92.5 % / 96.5 % / 98.0 %; 9 / 10 / 10 of 10 inside 10 s (45 s: 93.6 / 97.0 / 97.5 %, 8 / 10 / 10) | same |
| `fail1` / `fail3` / `combined` at 100 | 95.8 % / 83.0 % / 92.8 % (45 s: 87.5 / 81.6 / 78.9 %) | same |
| Delayed take-offs at 50 / 100 | 25.01 / 25.01 m, chain whole 391.8 / 315.8 s | `check_f3/delayed/` |
| Last drone down (`mission.duration_s` 2400 s) | 2668–3015 s | `check_f3/*.json` |
| Gate item 2 | 0 failed of 384 / 352 / 352 runs | `gate2_f3_rcomm{50,75,100}.md` |
| Twin landings | 22.3–31.7 s from the scheduled descent start | `landing_times_f3.txt` |
| `python tools/verify_all.py` | exit 0, 334 passed, 1 skipped. The first run failed 2 pinned figures, both updated: `test_formation.py::test_infeasible_configurations_say_why` (a 120 s battery read `apron`, not `battery`, with a 36.5 s landing: the limit is now derived from the scenario's own take-off, landing and reserve) and `test_uavsim_conveyor_hook.py` (the B08 case's period 85.66 → 87.08 s) | `verify_all_f3_first.txt`, `verify_all_f3.txt` |

**For brief B09:** flight 3 should fly **`24713cf`** (F1, D128 and D129; or a later `main` commit), not `1d771bc` alone: at
`R_COMM` 50 with 36.5 s the analyser's fleet is 20 and the line 16 slots. Measure every landing from the scheduled
descent start to disarm against the 34.5 s tripwire.

### F2: a live `T_MAX_BATTERY` drop at any time (07 D130; `487ddea`)

Done before the gate batch had finished, on a branch, while the batch flew `8d8df0a` from the main checkout.
Evidence in `eval_results/b02_worker6_20261118/` (`f2_before/`, `f2_try1/`, `f2_try2/`, `check_f2/`, `f2_bound.py`).

**The problem, measured on `8d8df0a`** (drop to 15 min, seed 1; flat batteries with the twin's `tolerated` count):

| Drop | `R_COMM` | separation violations (closest) | flat (tolerated) | `f374eeb` (review) |
|---|---|---|---|---|
| 900 s | 100 | 0 (24.14 m) | 8 (0) | 1 violation (12.78 m), 9 flat |
| 900 s | 50 | **1 (15.25 m)** | 9 (0) | not flown |
| 1200 s | 100 | **1 (10.47 m)** | 8 (6) | 0, 8 flat |
| 1200 s | 50 | 0 (24.72 m) | 10 (7) | 0, 15 flat |

**Cause.** Both breaches are a drone that ran flat on its way home and fell past a drone on the line (`uav_0` past
`uav_1` at 1547.2 s, 1.4 s after it ran flat; `uav_12` past `uav_1` at 1177.2 s). The flat drones are mostly ones
that could have landed in time: at 900 s none is past the new limit at the drop. The unwind (07 D117) took its first
leaver a full period after the drop's effect step, oldest first, about 42 s a landing; the oldest drones needed to
leave within about 43 s of the drop, and a drone that could not make it still took a window from one that could. One
drone on its pad, with more than the new limit already used, read an empty battery, did not see the drop until its
swap 48 s later and built a different schedule (successor clock 1995.3 s against 1918.4 s).

**What limits it, by arithmetic** (`f2_bound.py`, from each flight's own state at the drop: each drone's flight time
left, its trip home if it left at once, the twin's measured landing; one landing per 36.5 s; the best order, giving up
whoever must be given up): at best **2** drones run flat at 900 s and `R_COMM` 100 (16 airborne), **1** at 900 s and
50 (18), **2** at 1200 s and 100 (16), **4** at 1200 s and 50 (17). Zero is out of reach because several drones are
short at once and the apron lands one at a time. Estimate, not flown.

**Options** (`cdawn-ideate`; 08 I21–I23):
(a) nothing: 8–10 flat, a breach in two of four;
(b) the energy backstop of D94 back (leave off-window when short): it broke `R_SAFE` on the apron (D94: 19.74 m,
8.19 m), so no;
(c) **chosen**: re-plan the unwind, first exit as soon as the step under way ends, order by the latest moment each
drone may leave (its deadline less its trip home), a drone late anyway moved to the end where it holds its slot (D125),
and a pad drone that reads an empty battery keeps the moment its charge vanished;
(d) two landings at once on corner pads 25–35 m apart (I21): not built;
(e) land a drone that cannot make it in open ground (I22): not built.

**Attempts** (drop to 15 min, seed 1; flat (tolerated) / separation violations (closest)):

| Attempt | 900 s, 100 | 900 s, 50 | 1200 s, 100 | 1200 s, 50 | `endurance_drop` 300 s, 100 / 50 |
|---|---|---|---|---|---|
| before (`8d8df0a`) | 8 (0) / 0 (24.14 m) | 9 (0) / **1 (15.25 m)** | 8 (6) / **1 (10.47 m)** | 10 (7) / 0 (24.72 m) | 0 / 0 |
| 1: start at once, latest-departure order, late detection | 7 (0) / **2 (5.08 m)** | 7 (0) / **1 (15.19 m)** | 7 (6) / **1 (19.70 m)** | 8 (7) / **1 (7.11 m)** | 0 / 0 |
| **2: + a drone late anyway goes last and holds its slot** | **3 (0) / 0 (25.06 m)** | **3 (0) / 0 (25.01 m)** | **4 (6) / 0 (25.02 m)** | **5 (7) / 0 (25.01 m)** | 0 / 0 |
| best by arithmetic | 2 | 1 | 2 | 4 | |

Attempt 1 alone was worse: on this geometry the latest-departure order is oldest first, so it changed only the start,
and drones still ran flat on their way home over the line. **Attempt 2 meets F2's gate: 0 separation violations in
all four.** Every flat drone in attempt 2 is one the schedule gave up (it ran flat on its slot, on the search layer,
25 m from its neighbours); every drone it meant to land landed in time. **One overtime sortie** (900 s, `R_COMM` 100):
a given-up drone holding its slot used less than hover power and lasted 902 s before it ran flat, so that one sortie
counts as both flat and overtime. `endurance_drop` at 300 s: 0 events at both ranges; at 100 it finds 8 sites, not 9.
The gap to the bound: the first exit waits for the step under way (up to its climb and slide, about 52 s at 100), and
the unwind spaces landings by the slowest and fastest pad, not the leaver's own (I23).

**Check set on F2** (`check_f2/`): 0 hard-constraint events in all thirteen; identical to F3's flights except
`endurance_drop` (above).
**Gate item 2 on F2**: 0 failed of 384 / 352 / 352 runs at `R_COMM` 50 / 75 / 100 (`gate2_f2_rcomm*.md`; flown
while the batch used the CPU, so the wall times are long). New tests: `tests/test_conveyor_tmax_unwind.py` (5). `python tools/verify_all.py`: exit 0, 339 passed, 1 skipped (`verify_all_f2.txt`). Task
item 5 is in the same commit: `formation.design` says `fleet` only when more drones would lengthen the line (at
`R_COMM` 75 a fleet of 18 now says `apron`; at 50 a fleet of 19 still says `fleet`, as 20 gives 16 slots); the
agent's backstop comment cites D113. The last drone down in STATUS and 01: neither carries the step-2 figure any
more (the fifth review corrected STATUS), so nothing to change.

### The gate batch (gate item 4, 07 D126)

`eval_results/w33_20261118/`: seeds 1–10 × `baseline, ber_1e-4, fail1, fail3, combined, endurance_drop` × `R_COMM`
100, 75, 50, fleet from the analyser (18 / 18 / 20), each run flown until every drone is home, code `8d8df0a` (F1, D128,
F3; F2 was not yet in). 180 runs; logs kept locally. The first launch of the script ran without the virtualenv and
failed at once; it was relaunched.

| Gate item 4, as read by 07 D126 | Result | Evidence |
|---|---|---|
| `R_COMM` 100, `baseline` and `ber_1e-4`: connectivity ≥ 90 %, reports inside 10 s ≥ 9 of 10 (asserted) | **98.0 %, 10.0 of 10** (both) | `gate4.md` |
| Every run at every range: 0 collisions, separation violations, fence exits, flat batteries, overtime sorties; every drone home (asserted) | **0 in all 180**, all home; closest pair 24.99 m (`endurance_drop` at 75) to 25.04 m | `gate4.md` |
| `tools/sortie_duration.py` on the logs exits 0 | **exit 0**, longest sortie 19.59 min, none over | `sortie_duration.txt` |
| Mean appearance → detection ≤ 80 s for sites after the chain is first whole, `R_COMM` 100 (target) | **52.2 s** (`baseline`, mean of per-run means, 63 sites; chain whole at 315.8 s); all sites 146.4 s | `detection.md` |
| The other profiles at 100 (reported) | `fail1` 95.8 %, 9.9; `fail3` 83.0 %, 8.6; `combined` 92.8 %, 8.9; `endurance_drop` 99.4 %, 7.7 | `gate4.md` |
| Recovery after `fail1` / `fail3` (targets: ≤ 15 s at 100, ≤ 30 s at 50) | **missed at 100**: 35.0 s / 109.0 s; at 50: 18.0 s (met) / 72.0 s (missed) (seconds until every slot is held again) | `gate4.md` |
| Safety-layer command changes | 0.0 a run in every group | `gate4.md` |

Per range (`gate4.md`; mean over 10 seeds, connectivity, reports inside 10 s of 10, found):

| `R_COMM` | `baseline` | `fail1` | `fail3` | `combined` | `endurance_drop` |
|---|---|---|---|---|---|
| 100 | 98.0 %, 10.0, 10.0 | 95.8 %, 9.9, 10.0 | 83.0 %, 8.6, 9.8 | 92.8 %, 8.9, 10.0 | 99.4 %, 7.7, 7.7 |
| 75 | 96.5 %, 9.9, 9.9 | 85.0 %, 8.6, 9.9 | 78.4 %, 7.5, 9.4 | 75.9 %, 7.3, 9.9 | 98.2 %, 7.4, 7.4 |
| 50 | 92.5 %, 7.6, 7.7 | 78.6 %, 6.9, 7.7 | 72.7 %, 6.0, 7.4 | 70.4 %, 5.5, 7.7 | 97.8 %, 4.1, 4.1 |

**Against the Part 1 baseline** (`tools/compare_batches.py`, paired: seeds 1–5, Part 1's five profiles; the
calibrated old planner, `eval_results/w33cal_20261116/`):

| | `R_COMM` 100: Part 1 | conveyor | `R_COMM` 50: Part 1 | conveyor |
|---|---|---|---|---|
| found (of 10.2) | 8.9 | **10.0** | **9.5** | 7.9 |
| reports inside 10 s | 3.5 | **9.6** | 0.0 | **6.9** |
| connectivity | 43.3 % | **93.5 %** | 14.5 % | **81.3 %** |
| appearance → detection, all sites | 281.0 s | **166.8 s** | 413.5 s | **250.1 s** |
| closest pair, worst run | 4.7 m | **25.0 m** | 10.9 m | **25.0 m** |
| separation violations (total) / runs with any | 575 / 21 of 25 | **0 / 0** | 38 / 13 of 25 | **0 / 0** |
| longest sortie | 1147.2 s | 1174.4 s | 1108.8 s | 1174.8 s |
| fleet | 8 (the scenario's default) | 18 | 8 | 20 |

The fleets differ: Part 1 flew the scenario's default 8 drones, the conveyor the analyser's 18–20, so this is the comparison gate item 6 asks for, not a like-for-like one at equal fleet. Recovery is not compared: the old planner's measure counted to its next planning cycle (07 D121). At `R_COMM` 50 the
conveyor finds fewer sites than the old planner (7.9 against 9.5): the line covers 75.5 % of the width there, so
markers in the eastern quarter are never found. That is F6, the next review's design question.

**Reported only, seed 1** (`extra/table.md`): `baseline` with `uavsim`'s take-off delays: 25.01 m at 50 and 100, no
hard-constraint event. The four `T_MAX_BATTERY` drops on `8d8df0a` (before F2): 1 separation violation at 900 s / 50
(15.25 m) and at 1200 s / 100 (10.47 m), flat 8–10; after F2 (`487ddea`, `f2_try2/`): 0 violations, flat 3–5. No
batch run broke a hard constraint, so no trace goes to the review under task item 3.

### What I could not verify, what surprised me, and what lies outside the brief

- **Nothing here has flown in `uavsim`.** The late take-off (D127) rests on the twin's stand-in for ArduCopter's
  slow first arming (`fly_extra.py`); B09's flight 3 is the test. The hand-over height test (`handoff_m` less 0.5 m)
  copies the runner's own; in the twin it fixes the lag about 2 s early on a 20.25 s arming, and the drone then
  chases those 2 s straight up over its own pad.
- **The analyser defect (D128) was on `main` until `ebfdc2f`** (shown on `1d771bc`) and is not covered by the check
  set's three ranges: any `R_COMM` the evaluators set between them could have produced it (80 and 90 did). Gate item
  2 runs at one range per call; a sweep over `R_COMM` (and `T_MAX_BATTERY`) of its `rotations` case would have found
  it earlier. Worth adding to the review's checks.
- **F2's flat batteries are deliberate**: a drone that cannot land in time is left on its slot and runs flat there
  (in the twin it falls straight down, 25 m from its neighbours). No flat drone fell past another after F2, but zero
  flat batteries after a drop with several drones short at once is out of reach with one landing at a time
  (`f2_bound.txt`). 08 I21 (two landings at once on corner pads) and I22 (landing in open ground) are the ideas left.
  How `uavsim` would enforce a `T_MAX_BATTERY` drop on a battery is not known.
- `endurance_drop` at 300 s after F2: still 0 events, but one site fewer at `R_COMM` 100 (8 against 9, seed 1).
- Landing budget: the tripwire is mine (34.5 s); B03's worst scripted landing (36.25 s) is 0.25 s inside the budget.
- The branch worktree: F2 was built on `b02-f2` and fast-forwarded into `main`; the branch can be deleted.

---

## Review, sixth session

Reviewer, 2026-11-18, on the Mac, a fresh session (CLAUDE.md §8, `cdawn-review`). Scope: F1, D128, F3 (D129), the gate
batch, F2 (D130) and task item 5, `f374eeb` to `487ddea` (code: `agent.py`, `conveyor.py`, `formation.py`, the scenario's
`apron` block, five test files; `runner.py`'s three lines are brief B09's F5). Evidence:
[`eval_results/b02_review6_20261118/`](../../eval_results/b02_review6_20261118/README.md). **Every figure here is from the
twin** unless it says `uavsim`; I could not fly `uavsim` from here.

**Verdict: accepted with follow-ups.** F1, D128, D129, F2 (D130) and task item 5 are accepted; the gate batch passes gate
item 4 as 07 D126 reads it, and I reproduce it. **Kill criterion (00 §4): not met** (below). W3.3 is marked ☑ in 05 for its
twin gate; separation, take-off and landing are still proven only in `uavsim` (07 D72): B09's flight 3, then B05.

### What I re-ran

| Check | Worker | Reviewer | Evidence |
|---|---|---|---|
| Gate item 4 from `w33_20261118/runs.jsonl` alone (no `gate4.py`, no `cdawn` import) | PASS | **PASS, every figure the same**: 180 runs, 18 groups × 10 seeds, no duplicate; 0 collisions, separation violations, fence exits, flat batteries, overtime sorties (0 tolerated), all home; closest pair 24.99 m; longest sortie 1174.8 s; `baseline` and `ber_1e-4` at 100: 97.96 % in every seed, 10 of 10 inside 10 s | `recompute_gate4.txt` |
| Two batch runs from their raw logs, no `cdawn` code (`fail3` at 50 seed 3, `endurance_drop` at 75 seed 7) | — | connectivity 72.66 % / 98.18 %, reports inside 10 s 6 / 6, longest sortie 1174.8 / 874.2 s: **equal to `runs.jsonl`**; closest pair 25.03 / 25.02 m at 1 s samples | `recompute_raw_batch.txt` |
| The kill criterion's comparison, paired (seeds 1–5, Part 1's five profiles), from the two `runs.jsonl` | 43.3 → 93.5 %, 3.5 → 9.6 | **same**: at 100, connectivity 43.3 → 93.5 %, inside 10 s 3.52 → 9.60, separation violations 575 → 0 (worst pair 4.71 → 25.01 m); at 50, 14.5 → 81.3 %, 0.00 → 6.92, found **9.48 → 7.88** | `recompute_kill.txt` |
| `python tools/verify_all.py` on `487ddea` | 339 passed, 1 skipped | **same**, every audit passes, no upstream drift | `verify_all.txt` |
| `ber_1e-4` identical to `baseline` in connectivity and finds: is the profile applied? | — | yes: the disturbance is logged at 300 s and the report latency doubles (median 0.43 → 0.89 s); every packet arrives after retries, so connectivity does not move. Not a defect | logs of seed 1 at 100 |

### What I flew (twin, seed 1, a clean worktree of `487ddea`)

| Case | Closest pair | Hard-constraint events | Beside the worker's | Evidence |
|---|---|---|---|---|
| `baseline` at 100 and at 50 | 25.01 / 25.01 m | 0 / 0 | **identical** to the batch's seed 1 on `8d8df0a` in all 16 fields: with no drop `487ddea` flies as the batch did, so the batch stands for `487ddea` | `table.md` |
| `baseline` at 100 and 50, `uavsim`'s take-off delays (first launch 20.25 s, later 7.3 s) | 25.01 / 25.01 m | 0 / 0 | identical to `w33_20261118/extra/delayed/` and `check_f2/delayed/` (67 and 4 command changes, chain whole 315.8 / 391.8 s) | same |
| First launch **24.0 s** (beyond F1's limit: 15 s late against `late_limit_s` 14.83 s), later 7.3 s, 100 | **25.01 m** | 0 | not flown by the worker. The hold cascades and the lag dies out: measured lag 12.8 → 9.17 → 5.33 → 1.9 s over four launches (the hand-over height test reads it about 2 s short, as the Result says); 122 command changes; chain whole 315.8 s, as with no delay | `runs/delayed24` events, `recompute_raw_flights.txt` |
| `T_MAX_BATTERY` to 15 min at 900 s, 100 | 25.06 m | 0 separation; **3 flat, 1 overtime** (the same drone) | identical to `f2_try2/` | `table.md` |
| same at **600 s**, 50 | 25.00 m | **0** | not flown by the worker: 0 flat, 7 found (`endurance_drop` at 50: 4 to 5) | same |
| same at **1500 s**, 100 | 25.01 m | 0 separation; **4 flat** | not flown by the worker; 4 given up, 14 alive at the end | same |
| `baseline` at **`R_COMM` 85** (a range between the check set's, where D128's defect lived) | 25.01 m | 0 | not flown by the worker; 14 slots, fleet 18; **16 safety-layer command changes** in an undisturbed flight: the 15 I dumped fall one per fill step, 76–318 s, each by the drone that has just reached station, closest approach 25.2–26.4 m | `r85_interventions.jsonl` |

### Findings, by weight × size of the gap

1. **At `R_COMM` 50, the organisers' default `[S22]`, the conveyor finds fewer sites than the old planner** (mission
   completion 25 %): 7.88 of 10 against 9.48, paired; 7.7 over the batch's `baseline` seeds. The line covers 75.5 % of the
   width, so the eastern quarter is never searched. Reports inside 10 s are 6.92 against 0.00, so the score at 50 is a
   trade, not a loss everywhere. This is F6, owed to this review: it is the largest gap left and the seventh session's
   task (follow-up F6 below). After a `T_MAX_BATTERY` drop at 300 s the line finds 4.1 of 10 at 50 and 7.7 at 100
   (`endurance_drop`): the same question under a shorter battery.
2. **D129: the 36.5 s budget leaves no time at run time for a slow landing at `R_COMM` 50** (safety 10 %, a hard
   constraint). From the analyser's own schedule (`apron_slack.txt`, estimate): at 50 a landing that takes more than
   **36.8 s** from its descent start still runs when the next take-off from the apron begins (with 45 s: 45.8 s); at 75 and
   100 there are 11.1 and 6.5 s more. With 36.5 s the drone with the farthest trip home starts down the moment it arrives
   at every range (at 50 with 45 s it held 2.3 s first). B03 saw the slowest landings in that case, the first drones home
   overshooting their pads (34–36.25 s from descent start, 3 of 12, scripted with harder braking). The conveyor's own 34
   `uavsim` landings (27.3–28.0 s, all at `R_COMM` 100, where the analyser has the farthest-pad drones descend on arrival too) leave 8.8 s, so **the budget is accepted**. But
   the tripwire (34.5 s) is read after a flight, and nothing in the code holds a launch for a slow lander: F1's hold
   (`Agent._conv_apron_held`) skips every beacon not in `TAKEOFF`, as the Result's "Not covered" says. One slow landing
   in the scored run would be a separation event on the apron. **The work, not the gate.** → F8.
3. **The seeds do not vary the flight** (every criterion; the strength of the evidence). On the conveyor a seed moves only
   the markers: closest pair, longest sortie and connectivity are the same to the last digit in all ten seeds of every
   group (`recompute_gate4.txt`). The batch's "0 hard-constraint events in 180 runs" is 0 in **18 distinct flights**, with
   ten marker layouts each. That meets gate item 4 as written; it should be stated so, and a seed should also vary the
   vehicle (the take-off delays B03 measured, response jitter) so that a batch tests safety, not only search. → F9.
4. **D130 makes some drones run flat on purpose** (safety, a hard constraint). Accepted: after a drop with several drones
   short at once it is the best order found, it removes every separation event in six drop flights (the worker's four and
   my 600 s and 1500 s), and it lowers the drones with a hard-constraint event from 8–10 to 3–5 per flight. One counter
   rises: at 900 s / 100 one overtime sortie appears (0 before), and it is one of the three flat drones, so the drones
   with an event fall from 8 to 3. CLAUDE.md §3.6 is read per drone here, and the zero it requires is still not met.
   Two things to know: in `uavsim` nothing empties a battery (03 C6), so a given-up drone holds its slot and comes home
   late. The organisers would log that as an overtime sortie, not a flat one (estimate; they judge battery from logs,
   `[S27]`). And `all_home` counts only drones still alive (`cdawn/twin/sim.py:665`), so a run with flat drones reads
   "all home" (drop at 1500 s: 4 flat, `all_home` true). → F10.
5. **D128 is sound and was worth finding.** With both budgets, from `R_COMM` 50 to 100 in steps, the next leaver reaches
   the apron 40–55 s after the lander is `R_SAFE + buffer` down (`apron_slack.txt`), so a slow descent does not undo it.
   The flight at `R_COMM` 85 is clean. The worker's point stands: gate item 2's `rotations` case, swept over `R_COMM` and
   `T_MAX_BATTERY`, would have found it earlier. It goes into the check set of B04 (F9).
6. **F1 holds beyond the measured spread** (24 s first launch, above). Its limits are the ones the Result names: a late
   drone whose beacons are lost, and a late take-off meeting a planned landing (F8 covers the second).
7. **Command changes in an undisturbed flight at `R_COMM` 85** (16, all during the fill). Small, and no pair came close.
   But the brief's target is zero in undisturbed runs, and each one is a planner fault to trace. → F11.
8. **Docs.** STATUS's scoreboard twin column still quotes the fourth review's flights. I updated it with this review.
   Commits `1b94d3f` (the worker's Result) and `6dbccaf` (B09's twin dry run of flight 3) are on local `main`, not on
   `origin`.

**Not verified:** anything in `uavsim`; the slow-landing breach of finding 2 itself, which is an analyser estimate (I did
not slow the twin's landings); F2's bound (`f2_bound.py`) beyond reading it; the GCS changes of F5 (B09's); the harness
matrices of gate item 2 beyond the worker's files.

### Kill criterion and the Fri 2026-11-20 checkpoint

**Not met.** The conveyor beats the Part 1 baseline at `R_COMM` 100 by far on connectivity (93.5 % against 43.3 %) and on
reports inside 10 s (9.60 against 3.52, paired, recomputed). It reaches zero separation violations in every batch flight,
in every drop flight after F2 and in all ten flights of this review. The fleets differ (18 against the scenario's 8), as
the Result says. That does not weaken the case: the old planner breaks `R_SAFE` in 21 of 25 runs at 100 whatever its
fleet. No fallback of 00 §4 applies; the conveyor stays. The miss at `R_COMM` 50 on sites found is not a kill by 00 §4
("a gate met at 100 but not at 50 is not a kill"); it is finding 1. One thing would reopen this before the checkpoint: a
separation violation in brief B09's flight 3 (`uavsim`, `487ddea`, `R_COMM` 50) whose cause no fix in B02's files can
remove.

### Brief B09's flight 3

**Fly `487ddea`** (this review's code; B09's twin dry run on it is `6dbccaf`). Add to what it measures (07 D124): for every
landing, the scheduled descent start → disarm against D129's 34.5 s, and the start of the next take-off from any pad
within `R_SAFE + buffer` of the lander's pad. That gap is the margin of finding 2: at least 0.3 s at `R_COMM` 50 by the
analyser.

### Follow-ups

| # | What | Owner | Blocks |
|---|---|---|---|
| F6 | **Coverage at `R_COMM` 50.** Start with `cdawn-ideate`: two or three options, each with the analyser's covered share at 50 and what it costs at 100. Ideas already in 08: I21 (two landings at once on far pads, more apron throughput, so a longer line). Gate: sites found at 50 against the old planner's 9.48 (paired seeds 1–5) **reported, not asserted** (no design has been shown to reach it); 0 hard-constraint events in every flight asserted; connectivity and reports inside 10 s at 100 no worse than this batch | B02, seventh session | mission completion at the default range |
| F8 | **A launch waits for a slow lander.** Today nothing holds a take-off for a landing that overruns its budget. Gate, on the quantity: with every landing slowed in the twin's physics to 42.5 s (the budget + 6 s), `baseline` at 50, 75 and 100 and the delayed take-offs give 0 hard-constraint events. First show the breach with today's code. Reach (arithmetic, not flown): a 6 s hold is inside F1's `late_limit_s` (13.8 s at 50 during the fill), so F1's late take-off absorbs it. How is the worker's to choose; rule 3 of D88 holds for any hold on the pad | B02, seventh session | B05's full fleet; not B09's flight 3 |
| F9 | Seeds that vary the vehicle (take-off delays from B03's spread, response jitter), and gate item 2's `rotations` case swept over `R_COMM` and `T_MAX_BATTERY` | B04 (sketch, rewritten by its reviewer) | the B06 final batch |
| F10 | After a `T_MAX_BATTERY` drop: the given-up drones (08 I22, landing off the apron, needs a rule reading in 03 first); `all_home` to count every drone not lost to an injected failure; `endurance_drop`'s finds | B04 | — |
| F11 | Trace the 16 command changes during the fill at `R_COMM` 85 | B02, seventh session, beside F8 | — |
| D129 tripwire | Stays: a conveyor landing above 34.5 s from its descent start in `uavsim` → budget back to 40 s, and F8 before any further flight | B09 flight 3 measures it | — |
