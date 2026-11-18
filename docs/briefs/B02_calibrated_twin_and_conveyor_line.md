# B02 · Build the conveyor line on the calibrated twin

Status: **closed: seventh session reviewed 2026-11-18, accepted with follow-ups** (07 D138; `## Review, seventh session` at the bottom; the split chain flies at `R_COMM` 50; follow-ups to brief B04, rewritten the same day, and brief B10) · seventh session done 2026-11-18 (`## Result, seventh session`; F6 adopted, 07 D135) (task written 2026-11-18 by the sixth review, 07 D132: F6, coverage at `R_COMM` 50, and two small items) · sixth session reviewed 2026-11-18, accepted with follow-ups, kill criterion not met (07 D131; `## Review, sixth session` at the bottom) · written 2026-11-16 by the reviewer, cut down to the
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

## Where this stands (2026-11-18, after the sixth review)

- **Part 1 (calibrating the twin) is closed** (07 D84). No landing time is taken from the twin.
- **Built and accepted** through the sixth session (07 D109–D130; the sessions, word for word, are in the history files
  listed under "History"): the conveyor line on clock slots, the end rule, repair by handed-over launch turns, the GCS in
  conveyor mode; the late take-off (F1, D127), one lander at a time over the apron in the analyser (D128), the 36.5 s
  landing budget with its 34.5 s tripwire (D129), the unwind after a `T_MAX_BATTERY` drop (D130).
- **Sixth review, 2026-11-18: accepted with follow-ups. The kill criterion is not met and the conveyor stays** (07 D131;
  `## Review, sixth session` at the bottom). W3.3 is ☑ for its twin gate.
- **Measured in the twin**, gate batch (`eval_results/w33_20261118/`, seeds 1–10, code `8d8df0a`, which flies as `487ddea`
  when the battery limit does not drop; reproduced by the review):

  | `baseline` | `R_COMM` 100 (fleet 18, 14 slots) | 75 (18, 14) | 50, the organisers' default (20, 16) |
  |---|---|---|---|
  | connectivity, reports inside 10 s (of 10), sites found | 98.0 %, 10.0, 10.0 | 96.5 %, 9.9, 9.9 | 92.5 %, 7.6, **7.7** |
  | the old planner, paired (seeds 1–5, Part 1's five profiles) | 43.3 %, 3.5, 8.9 | | 14.5 %, 0.0, **9.5** |
  | closest pair, every run | 25.01 m | 25.02 m | 25.01 m |

  The seeds move only the markers: the batch is 18 distinct flights, each with ten marker layouts.
- **In `uavsim`:** brief B09's flight 3 flies `487ddea` at `R_COMM` 50 (the first `uavsim` flight of F1, D128, D129 and
  the 16-slot line), with its twin dry run on the same commit (`6dbccaf`).

## Next task, seventh session (worker)

Same way of working as the fifth and sixth sessions (07 D102): no review between steps, a commit per step with its tests
passing, `## Progress, seventh session` kept current at the bottom of this file and pushed after every step. **The check
set is now seventeen flights at seed 1:** the thirteen of the sixth session, plus F2's four drops (`T_MAX_BATTERY` to
15 min at 900 s and at 1200 s, `R_COMM` 100 and 50; `eval_results/b02_review5_20261118/fly_extra.py`). Fly gate item 2
at 50, 75 and 100 beside it. A hard-constraint event in any of the seventeen that `check_f2/` and `f2_try2/` did not have
is fixed before the next step (F2's drops already run 3–5 drones flat on purpose: only more than that counts).

1. **F6: coverage at `R_COMM` 50** (mission completion, 25 %). At the organisers' default range the conveyor finds 7.88
   of 10 sites against the old planner's 9.48 (paired; `eval_results/b02_review6_20261118/recompute_kill.txt`): the line
   covers 75.5 % of the width and the eastern quarter is never searched.
   **What limits it** (analyser, `eval_results/b02_review6_20261118/f6_limits.txt`; estimate, not flown): every drone
   rides every slot of the line, and a step at `R_COMM` 50 takes at least 59.5 s, so a 20 min sortie holds 16 steps on
   station. The full width needs 20 slots, which the analyser gives only from a 30 min battery. **It is not the apron:**
   with a 15 s landing budget, or that and a 10 s take-off cycle, the line still stops at 17 slots (83.5 %). So no
   change of the apron's figures closes the gap. It needs a change in design.
   **First `cdawn-ideate`:** write two or three options in Progress, each with its covered share at 50 (by the analyser
   or by arithmetic), what it costs at 100, and how it keeps every hard constraint. Directions nobody has run: a drone
   that serves only part of the line; a shorter step at 50; searching the strip beyond the line and reporting on return
   (store-and-forward; 08 P12 chooses the carrier on purpose); anything better. Fly up to three options in the twin; build one.
   **Gate.** Asserted: no hard-constraint event in the thirteen flights; in F2's four drops 0 separation violations and
   no more flat batteries or overtime sorties than `f2_try2/` (3 / 3 / 4 / 5 flat, 1 overtime: drones given up on purpose,
   07 D130); at `R_COMM` 100, `baseline` and `ber_1e-4`
   keep connectivity ≥ 90 % and reports inside 10 s ≥ 9 of 10 (07 D126's asserted items; today 98.0 %, 10 of 10).
   **Reported, not asserted** (no design has been shown to reach it): at 50, sites found, reports inside 10 s and
   connectivity, on seeds 1–5 and Part 1's five profiles, against the old planner's 9.48 and today's 7.88 (the review's
   `recompute_kill.py` does the pairing). **Adopt the option only if, at 50, sites found rise and reports inside 10 s do
   not fall** (both criteria weigh 25 %); otherwise keep the 16-slot line and say why. If you adopt one, fly gate item 4's
   batch again on its commit (`eval_results/w33_20261118/run_batch.sh`, about an hour on eight workers).
   **Time-box: end of 2026-11-21.** If no option meets the adoption rule by then, stop F6, keep today's line and report
   the covered share (W5.4): the autonomy freeze is Wed 2026-11-25 (05 §2), and B04 and B05 need the design before it.
2. **Small items.** (a) The analyser's `reason` says `apron` where the step time is what binds (`f6_limits.txt`: the
   15 s landing and the 10 s take-off cycle still say `apron`): make it name what binds, with a test. (b) **F11:** trace
   the 16 safety-layer command changes during the fill of `baseline` at `R_COMM` 85
   (`eval_results/b02_review6_20261118/r85_interventions.jsonl`: one per fill step, 76–318 s, by the drone that has just
   reached station, closest approach 25.2–26.4 m). Gate: that flight with 0 command changes, or the cause written down
   with why it is not a planner fault.
3. **Then stop**, turn Progress into `## Result, seventh session` and set Status to **done, awaiting review**.

**Not in this task.** F8 (a launch that waits for a slow lander) is built only if brief B09's flight 3 shows a conveyor
landing above D129's 34.5 s, or a safety-layer command change on a take-off near a landing drone. In the twin, today's
code with every landing 11 s slower keeps 25.01 m at `R_COMM` 50, 75 and 100; at 50 the safety layer changes 54
commands during take-offs to do it (`eval_results/b02_review6_20261118/slowland.md`). F9 and F10 are brief B04's.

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

Under `## Result, seventh session` at the bottom of this file (after `## Progress, seventh session`), then set Status to **done, awaiting
review** (or **stopped**, with why):
1. Per part: what changed (files), the design chosen where the brief left a choice, commit hashes.
2. Per gate item: pass or fail with the evidence path.
3. F6's options with their covered share by the analyser and their flown figures (one row per attempt), the
   check set and gate item 2 of each step, and, if there is a new batch, the comparison against the Part 1 baseline per range: finds, appearance →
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

The sixth session (2026-11-18), word for word, is in [B02_history_20261118.md](B02_history_20261118.md):

| Section | What it holds |
|---|---|
| "Where this stands (2026-11-18, after the fifth review)", "Next task, sixth session" | F1, F3, the gate batch, F2 and the small items with their gates, as the fifth review wrote them |
| "Review, fifth session" | the fifth review: the re-runs, the slow first take-off and the drops during rotation, findings 1–8, F1–F7 (07 D123–D126) |
| "Result, sixth session" | F1 (D127), the analyser's apron defect (D128), the landing budget (D129), the gate batch, F2's options and attempts (D130) |

---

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
   **Corrected the same day (this review, 07 D132):** I then flew it. With today's code and every landing slowed in
   the twin's physics by 11 s (about 42.4 s, past the 36.8 s above), no flight breaks a hard constraint: 25.01 m at
   `R_COMM` 50, 25.02 m at 75, 25.01 m at 100. At 50 the safety layer changes 54 commands on drones taking off to keep
   it; with 6 s nothing interacts (`slowland.md`). The longest sortie rises to 1185.8 s of 1200. So the analyser's margin
   is conservative, and the sentence above, "one slow landing would be a separation event", is not what the twin
   shows. What stands: no code plans for a slow landing, and in `uavsim` our safety layer cannot move a drone before
   the autopilot hands its take-off over. F8 is therefore built only if B09's flight 3 shows it is needed.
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

**Not verified:** anything in `uavsim`; finding 2's breach, which the twin does not show (flown afterwards: see its correction); F2's bound (`f2_bound.py`) beyond reading it; the GCS changes of F5 (B09's); the harness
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
| F6 | **Coverage at `R_COMM` 50.** Task and gate: "Next task, seventh session", item 1 (written after this review: the limit there is the battery against the step time, not the apron, `f6_limits.txt`, so I21's extra apron throughput does not widen the line) | B02, seventh session | mission completion at the default range |
| F8 | **A launch waits for a slow lander**, built only if brief B09's flight 3 shows a conveyor landing above 34.5 s from its descent start, or a safety-layer command change on a take-off near a landing drone (corrected the same day: in the twin, landings 11 s slower break nothing, `slowland.md`). If built, its gate is that flight's case with 0 hard-constraint events and no such command change | B02, after B09's flight 3 | B05's full fleet |
| F9 | Seeds that vary the vehicle (take-off delays from B03's spread, response jitter), and gate item 2's `rotations` case swept over `R_COMM` and `T_MAX_BATTERY` | B04 (sketch, rewritten by its reviewer) | the B06 final batch |
| F10 | After a `T_MAX_BATTERY` drop: the given-up drones (08 I22, landing off the apron, needs a rule reading in 03 first); `all_home` to count every drone not lost to an injected failure; `endurance_drop`'s finds | B04 | — |
| F11 | Trace the 16 command changes during the fill at `R_COMM` 85 | B02, seventh session, task item 2(b) | — |
| D129 tripwire | Stays: a conveyor landing above 34.5 s from its descent start in `uavsim` → budget back to 40 s, and F8 before any further flight | B09 flight 3 measures it | — |

---

## Result, seventh session

Worker, 2026-11-18, on the Mac. **Every figure is from the twin or the analyser; nothing here flew in `uavsim`.** Commits
(none pushed, as the user asked): `aa34029` (F6 ideation), `7110f51` (F6 code; flown as `b4176e8`, the same code),
`22cdc1a` (F6 record), `8b051ae` (item (a)), `f59ad92` (items' record), `404c78d` (gate item 4 again), and this
Result. Evidence: `eval_results/b02_worker7_20261118/`, `eval_results/w33f6_20261118/`. The sections below
("Progress" as kept during the work) hold every option, attempt and table.

**1. What changed.**
- **F6, adopted (07 D133, D135): the split chain.** `cdawn/autonomy/formation.py`: where today's line cannot cover the
  width, `design` also tries one chain of slots one hop apart whose arm is only as long as its reach to the line's
  start at each sweep position (4 % slack, a fixed minimum, the same Z fold below it); the relays the arm does not need
  extend the line. Used only where it covers more of the area; its slide is never longer than today's line's, so the
  sweep slows (4.8 m/s at 50). `agent.py` (relay / sweep label follows the sweep), `relay.py` (note), tests
  (`test_formation_split.py`, three restated in `test_formation.py`, one pinned to `_design_classic` in
  `test_formation_apron_hold.py`). Choices made alone: O2 over O0, O1, O3, O4 (ideation in Progress); the slack and
  the slide rule (from attempts 0 and 1); split lengths only from today's down by 3.
- **Item (a)** (`8b051ae`): `_sizing` names `step`, `apron` or `battery` by sizing again with one limit lifted.
- **Item (b), F11:** traced, no code change (cause below).

**2. Gates.**

| Gate | Result | Evidence |
|---|---|---|
| No hard-constraint event in the thirteen check-set flights (after each step) | **PASS** both steps (`b4176e8`, `8b051ae`; identical tables) | `check_f6/table.md`, `check_items/table.md` |
| F2's four drops: 0 separation violations, no more flat / overtime than `f2_try2/` (3/3/4/5 flat, 1 overtime) | **PASS**: 0 violations; 4 / 4 / 3 / 3 flat (`f2_try2/` read per flight: 5 / 4 / 3 / 3), 1 overtime | same |
| At 100, `baseline` and `ber_1e-4`: connectivity ≥ 90 %, inside 10 s ≥ 9 of 10 | **PASS**: 98.0 %, 10 of 10 (check set and all ten seeds of the batch) | same, `w33f6_20261118/gate4.md` |
| Gate item 2 at 50 / 75 / 100 beside each check set | **PASS**: every run passed both times, closest pair 25.00 / 25.01 / 25.00 m | `gate2_f6_rcomm*.md`, `gate2_items_rcomm*.md` |
| Adoption rule at 50 (sites found rise, inside 10 s do not fall) | **met**: 7.88 → 9.80, 6.92 → 8.36 | `pair50.txt` |
| Gate item 4 flown again on the adopted commit | **PASS** as 07 D126 reads it, 180 runs, 0 events, all home, 25.00 m, sortie check exit 0 | `w33f6_20261118/` |
| Item (a): the reason names what binds, with a test | **PASS** | `f6_limits_after_item_a.txt`, `test_the_analyser_names_what_holds_the_line` |
| Item (b): 0 command changes, or the cause and why it is not a planner fault | **cause written down** (below) | `f11_r85_trace.jsonl` |
| `verify_all` | **PASS**: 348 passed, 1 skipped, every audit, no drift | `verify_all_items.txt` |

**3. F6's options and flown figures** (twin unless marked estimate):

| Option / try | Covered at 50 (analyser, estimate) | Flown | Verdict |
|---|---|---|---|
| O0 today's line | 75.5 % of the width, 16 slots | 7.88 found, 6.92 inside 10 s, 81.3 % (seeds 1–5, five profiles) | replaced |
| O1 a shorter step | 75.5 % (still 16 slots: the apron binds) | not flown | rejected by arithmetic |
| O3 spare drones on the strip | 0 (no apron time) | not flown | rejected by arithmetic |
| O4 wider hops | about 84 % | not flown | rejected (link margin) |
| O2 try 0: straight arm | — | not flyable: no waiting point | dropped |
| O2 try 1: 4 % slack, sweep 5.4 m/s | 87.0 % of the area, 15 slots, fleet 19 | `baseline` seed 1: 10 found, 10 inside 10 s, **89.9 %** (chain cut at the mast 134 s against 62 s) | dropped |
| **O2 try 2: slide ≤ today's, sweep 4.8 m/s** | 87.0 %, 15 slots, fleet 19 | seeds 1–5 × five profiles: **9.80 found, 8.36 inside 10 s, 80.2 %**, 0 events; gate batch below | **adopted** |

Gate batch on the adopted commit against the Part 1 baseline, per range (paired, seeds 1–5, Part 1's profiles;
`compare_part1_paired.md`, `recompute_kill.txt`): at 100 unchanged (43.3 → 93.5 %, inside 10 s 3.52 → 9.60, found 8.88 →
9.96, separation violations 575 → 0); at 50: connectivity 14.5 → 80.2 %, inside 10 s 0.00 → 8.36, found 9.48 → 9.80,
separation violations 38 → 0, worst pair 10.86 → 25.00 m. Appearance → detection at 50, `baseline`, all ten seeds:
200.2 → 172.2 s over found sites, 50.2 → 50.8 s after the chain is whole. Recovery at 50: `fail1` 18 → 64 s (missed,
target 30 s), `fail3` 72 → 64 s. Separation 25.00 m minimum, longest sortie 19.59 min, safety-layer command changes 0 in
every undisturbed run (5.0 mean in `endurance_drop` at 75, as before), fleet 18 / 18 / 19.

**4. Not verified, surprises, outside the brief.**
- **Nothing flew in `uavsim`.** The split chain's line slides along itself and its arm straightens at the sweep's ends;
  separation there is proven only in `uavsim` (CLAUDE.md §3 rule 1). It needs a `uavsim` flight at 50 before the hand-in
  relies on it. B09's flight 3 flew `487ddea`, as it should (Progress, "For brief B09").
- **Costs at 50, written down:** `fail1` connectivity 78.6 → 75.0 % and recovery 18 → 64 s; `combined` connectivity
  70.4 → 65.5 %; connectivity over Part 1's five profiles 81.3 → 80.2 %; the last drone down 62 s later. The `fail1`
  hole is a lost turn with no spare at fleet 19 (Progress); a fleet one above the analyser's is B05's to choose.
- The shorter step the review pointed to (O1) adds nothing alone: once the step is short the apron binds (both limits
  hold the line at 16–17). The review's "it is not the apron" and the F6 ideation's "the apron binds" are both true.
- The split chain is chosen in 52 of the 60 feasible random cases of `test_formation.py`: it is not only an `R_COMM` 50
  matter. It is chosen after a live `T_MAX_BATTERY` drop at 100 too (the 900 s drop: 25.02 m).
- The full test suite now takes 8.7–20 min (the split search runs in every random analyser case); `design` at 50 takes
  about 4 s.
- F11: the D119 threshold (1.25 m) is crossed by a fill slide's tracking lag (1.30–1.36 m); harmless (36.7 m planned) but
  it is why undisturbed flights at 85 still show changes. 08 I20's full form (the layer reads the schedule's curve)
  would remove them.
- A process slip, corrected before any push: one commit briefly took in another session's uncommitted lines in 06, 07,
  STATUS, 05 and the B09 brief (shared checkout); it was undone and recommitted with only this session's lines
  (`404c78d`); their edits are back in the working tree, uncommitted, as they were.
- 05: no plan mark changed (W5.4's analyser output now names the binding limit and the area share; the reviewer marks).

### Progress, as kept during the work

Worker, 2026-11-18, on the Mac (macOS arm64, `.venv`), a fresh session. Started from `9b833fd` (code `487ddea`).
Evidence: [`eval_results/b02_worker7_20261118/`](../../eval_results/b02_worker7_20261118/). Every figure is from the
twin or the analyser unless it says `uavsim`. Development in a git worktree on a branch; every batch flies a worktree of
a fixed commit, so no batch mixes two trees.

### F6: ideation (`cdawn-ideate`), 2026-11-18

**The number.** Mission completion (25 %), `R_COMM` 50, the organisers' default: 7.88 of 10 sites found against the
old planner's 9.48, paired (`b02_review6_20261118/recompute_kill.txt`). The line covers 75.5 % of the width.

**The cause, measured in the analyser** (`f6_o1_step.py` → `f6_o1_step.txt`, estimate). At 50 the 16 slots are
**7 link relays (the gate and 6 on the arm) and 9 search slots**. Two limits bind together:
- the step (59.5 s; 28.0 s of it is the slide, which has only 9.09 − 6.95 = 2.14 m/s left over by the sweep), and
- the apron: a landing (36.5 s) and a take-off's hold (23.6 s, longer than the 19 s cycle because our out leg must
  clear the pads) one after the other, 60.1 s a period. With a fixed launch phase a lander must start inside the
  period's free window or wait a whole period, so 17 slots do not fit in 1200 s whatever the step.

Shortening the step alone changes nothing: with the sweep at 4.5 or 3.5 m/s the step falls to 47.0 / 43.4 s and the
line is still 16 slots, limited by the apron. (The review's `f6_limits.txt` found the step binding with short apron
figures; with a short step the apron binds. Both are true: each alone holds the line at 16–17.) Only with a 15 s
landing as well does the line reach 19 slots. **So at 50 about 16–17 drones can be on station whatever the scheme
(estimate), and 7 of them relay.** The lever is the share of them that searches.

**Options** (recorded in 08 §7 as I24–I27):

| # | Option | Covered at 50 (estimate) | Cost at 100 | Hard constraints | Verdict |
|---|---|---|---|---|---|
| O0 | Do nothing: keep the 16-slot line | 75.5 % of the width | none | as today | the fallback |
| O1 | A shorter step (slow the sweep, or hold it during the slide) | **75.5 %**: still 16 slots, the apron binds (`f6_o1_step.txt`) | none | as today | **rejected by arithmetic** |
| O2 | **The split between arm relays and search slots follows the sweep.** One chain of 16 slots one hop (40 m) apart along gate → line start → east. The arm is as long as the reach from the gate to the line's start (249 m at the sweep's ends, 101.5 m in the middle), but at least `A_min` = (chain length − the line's full length) = 153 m, folded in today's Z where the reach is shorter. Where the arm is short the freed relays extend the line east | **94.0 % of the area** (worst row 76.3 %; 17 slots 97.4 %, 15 slots 88.5 %; `f6_o2_estimate.txt`) | none: used only where the analyser finds it covers more (at 100 the line is already full width) | the same checks in `design` (every pair at rest and in a step over a whole sweep, hops, pads, fence, slot speed); the line now also slides east–west with the arm (up to 5.5 m/s at a 6 m/s sweep), so the sweep must slow to keep speed for the slide (about 4.5 m/s): a pass takes longer | **build** |
| O3 | Spare drones (24 pads, 20 used) search the uncovered strip and carry finds home (store-and-forward, 08 P12) | 0: the apron is busy 60.1 s of every 65.6 s period in rotation, and an extra sortie needs 60.1 s more | none | an extra lander would break the apron's one-at-a-time rule | **rejected by arithmetic** |
| O4 | A wider hop at 50 (spacing fraction 0.9 instead of 0.8) | about 84 % (estimate) | the link margin at every range | none, but the margin against position error is what keeps reports inside 10 s (B08 saw up to 24.8 m off the schedule at sweep turns in `uavsim`) | **rejected**: trades the 25 % communication criterion |

The reviewer's "a drone that serves only part of the line" is O3's arithmetic: any scheme that puts more drones on
station needs more apron time. **Chosen: O2** (07 D133): the only option that raises the share searched within the
apron's limit. It changes only `formation.py`'s geometry (the agents fly `slot_point`), so a design that fails is cheap
to drop. Kill: if `design` cannot hold O2 at 50 with every check passing at a sweep speed that still gives a step no
longer than the period, or if the flown line at 50 finds no more sites than today on seeds 1–5, keep O0.

### F6: building O2 (attempts), 2026-11-18

Code: `cdawn/autonomy/formation.py` (the split chain: `Chain.split`, `split_hop_m`, `arm_min_m`, `u_join`, `arm_slack`,
`sweep_mps`; `_geometry_split`, `_design_split`, `_split_grid`, `_covered_split`, `is_link`, `sweep_speed`;
`entry_point` remembered per geometry), `agent.py` (the relay / sweep label follows the sweep), `relay.py` (the note),
tests `tests/test_formation_split.py` (8) and three tests of `test_formation.py` restated for a chain whose line length
follows the sweep (the covered share as an area scan; "never shorter" against the next split length; better inputs
never lower the covered share). Commit **`b4176e8`** on branch `b02-f6`, cherry-picked onto `main` as **`7110f51`**
(the same code: `f6_commit.txt`). `design` is unchanged wherever today's line covers the width, so `R_COMM` 75 and 100
fly as before.

| Try | What changed | Analyser at 50 (estimate) | Flown, `baseline` at 50, seed 1 (twin) | Kept? |
|---|---|---|---|---|
| 0 | the arm straight at the sweep's ends | — | not flown: no waiting point for the entrant (`step_timing`: slot 2 fans ±66° round the gate and blocks every leg in) | no |
| 1 | the arm 4 % longer than its reach (it bends like today's Z); split lengths from today's down by 3 (a longer split chain flies farther home on the same apron) | **15 slots, 87.0 % of the area** (worst row 76 %), fleet 19, sweep 5.4 m/s, slide 36.3 s, closest planned pair 32.6 m | 10 of 10 found, 10 of 10 inside 10 s, closest 25.0 m, 0 events, all home; **connectivity 89.9 %** (today 92.5 %): the whole chain cut at the mast 134 s against 62 s (`conn_by_state.txt`), the gate hand-over: the entrant can follow the gate drone in only so early, and longer the longer the slide (`mast_gap_speed.txt`: 7.2 s a step against today's 4.4 s) | no |
| 2 (**`b4176e8`**) | the split chain's slide no longer than today's line's (28.0 s), so the sweep slows to 4.8 m/s (pass 97.7 s; today 78.9 s) | 15 slots, 87.0 %, fleet 19, slide 24.2 s, scheduled chain cut 2.9 s a step | **10 of 10 found, 10 of 10 inside 10 s, connectivity 93.4 %**, closest 25.0 m, 0 events, 0 command changes, all 19 home | **yes** |

Also tried, not kept: a gate relay nearer the mast (0.85 of a hop sits 25.2 m from a pad and leaves no waiting
point). A slower sweep shortens the cut further (2.9 / 1.9 / 1.6 / 0.8 s a step at 80 / 75 / 70 / 60 % of the policy
speed) at the cost of a longer pass; the rule above takes the fastest that keeps the hand-over no worse than today's.

**Check set on `b4176e8`** (`check_f6/table.md`; seventeen flights, twin, seed 1):
- the thirteen: **no hard-constraint event**. `R_COMM` 75 and 100 are identical to `check_f2/` (today's line). At 50:
  `baseline` 10 found (was 9), 93.4 % (92.5 %), 10 of 10 inside 10 s (9); `fail1` 10 found (9), 75.0 % (78.6 %), 9 of
  10 inside 10 s (9); `endurance_drop` 5 found (4), 96.2 % (97.8 %); the delayed take-offs at 50: 0 command changes (4).
- F2's four drops: **0 separation violations; 4 / 4 / 3 / 3 flat** (`drop_rot1200` 50 / 100, `drop_rot900` 50 / 100)
  against `f2_try2/`'s 5 / 4 / 3 / 3, **1 overtime** as before (the same drone, given up on purpose, 07 D130). At 100
  the 900 s drop now flies a split chain after the drop (a 15 min battery no longer covers the width): 25.02 m.
- Gate item 2 at 50 / 75 / 100 (`gate2_f6_rcomm*.md`): **every run passed** (368 / 352 / 352 runs), closest pair
  25.00 / 25.01 / 25.00 m.
- `python tools/verify_all.py`: exit 0, 347 passed, 1 skipped, every audit passes, no upstream drift
  (`verify_all_f6.txt`). The suite now takes 8.7 min (the random analyser cases run the split search too).

**Reported, not asserted: `R_COMM` 50, seeds 1–5, Part 1's five profiles** (`batch50/runs.jsonl`, paired by `pair50.py`
→ `pair50.txt`; 25 runs each, from the `runs.jsonl` files alone):

| | old planner (Part 1) | 16-slot line (gate batch) | split chain (`b4176e8`) |
|---|---|---|---|
| sites found | 9.48 | 7.88 | **9.80** |
| reports inside 10 s | 0.00 | 6.92 | **8.36** |
| connectivity | 14.5 % | 81.3 % | 80.2 % |
| appearance → detection | 413.5 s | 250.1 s | 204.6 s |
| separation violations, collisions, flat, overtime, fence (sums) | 38, 0, 0, 0, 0 | 0, 0, 0, 0, 0 | **0, 0, 0, 0, 0** |
| closest pair | 10.86 m | 25.01 m | 25.00 m |

**Adopted** (07 D135): at 50 sites found rise (7.88 → 9.80, above the old planner's 9.48) and reports inside 10 s rise
(6.92 → 8.36). Connectivity is 1.1 points lower over the five profiles (it was higher in `baseline`, 93.4 against
92.5 %): what is left of the hand-over gap, written down. Gate item 4's batch flew again on `b4176e8` (below).

**Gate item 4 again on `b4176e8`** ([`eval_results/w33f6_20261118/`](../../eval_results/w33f6_20261118/README.md); 180
runs, the same batch as `w33_20261118/`): **PASS** as 07 D126 reads it. 0 collisions, separation violations, fence
exits, flat batteries or overtime sorties in any run, every drone home, closest pair 25.00 m; `sortie_duration.py` exit
0 (19.59 min); `baseline` and `ber_1e-4` at 100: 98.0 %, 10.0 of 10 inside 10 s. `R_COMM` 75 and 100 are identical to
the gate batch row for row. At 50, against the 16-slot line (ten seeds each):

| `R_COMM` 50 | sites found | inside 10 s | connectivity | recovery (mean) | appearance → detection |
|---|---|---|---|---|---|
| `baseline` / `ber_1e-4` | 7.7 → **9.7** | 7.6 → **9.7** | 92.5 → 93.4 % | – | 200.2 → 172.2 s |
| `fail1` | 7.7 → 9.7 | 6.9 → 7.8 | 78.6 → **75.0 %** | 18 → **64 s** (target 30 s) | 202.5 → 173.6 s |
| `fail3` | 7.4 → 9.6 | 6.0 → 7.7 | 72.7 → 73.5 % | 72 → 64 s | |
| `combined` | 7.7 → 9.7 | 5.5 → 5.7 | 70.4 → **65.5 %** | 600 → 759 s | |
| `endurance_drop` | 4.1 → 6.0 | 4.1 → 6.0 | 97.8 → 96.2 % | – | |

Written down as costs: `fail1` connectivity and its recovery (64 s against 18 s; the target of 30 s was met before and
is missed now), and `combined` connectivity. The last drone is down at 3033.8 s (2971.6 s). Partly traced (`fail1` at 50, seed 1, `check_f6`; the seeds move only
the markers, so every seed is this flight): uav_1 is lost at 600 s while it lands (descent from 570.8 s), not on the
chain; no later turn of its is handed over (0 hand-overs: the fleet is 19, exactly what the analyser needs, so no drone
has slack for it, as 07 D118 found at 100), and from 775 s to 1844 s the chain has a hole riding out
(`eval_results/b02_review4_20261117/recompute.py`). The 16-slot line lost the same drone at another point of its
cycle; that flight's logs are not kept, so the difference is not traced further. A fleet one above the analyser's
(24 pads, 19 used) is the obvious remedy and brief B05's choice (the real fleet).

**For brief B09:** `7110f51` changes the analyser at `R_COMM` 50 (a 15-slot split chain, fleet 19, sweep 4.8 m/s).
Flight 3 should still fly `487ddea` as the sixth review set it: that flight measures the landings and F1, and the split
chain has not flown in `uavsim`. The split chain needs its own `uavsim` flight at 50 (its line slides along itself and
the arm straightens at the sweep's ends: separation there is proven only in `uavsim`, CLAUDE.md §3 rule 1).

### Small items, 2026-11-18

**(a) The analyser names what binds** (`formation._sizing`; test `test_the_analyser_names_what_holds_the_line`).
When no period fits, the reason is now found by asking the same sizing again with one limit lifted: **`step`** if the
line fits once the period may be shorter than a step (`step_timing`); **`apron`** if it fits with no step floor and an
apron that takes no time; else `battery` (in practice only the existing "no time on station" case reaches it: with
neither limit any line with time on station fits). It runs the same apron modes and launch-order search as the sizing
itself (a first version that skipped the launch-order check called today's line at 50 `step`, wrongly: only 8 pads
can overlap). The review's `f6_limits.py` again (`f6_limits_after_item_a.txt`; `design` now returns the split chain at
50, whose label is today's line's): scenario **`apron`**; landing 15 s, and that with a 10 s take-off cycle,
**`step`** (they said `apron`); battery 25 min `apron`. Today's line at 50 is held by the apron (a landing then a
take-off's hold, 60.1 s a period), as the F6 ideation found.

**(b) F11: the 16 command changes during the fill at `R_COMM` 85: the cause, not a planner fault.** Flown again with
a trace of the neighbour behind each change (`f11_trace.py` → `f11_r85_trace.jsonl`; `baseline`, seed 1, 14 slots,
fleet 18; the same 16 at the same times as the review's dump). In all 16 the drone changing its command is one sliding
outward along the folded arm in a fill step (its desired velocity, 7.3–7.6 m/s, points back north-west along the
bend), and the neighbour is the drone two entries later, entering the gate at 1.0–1.5 m/s, 57.7–59.0 m away. The safety
layer extrapolates both in straight lines over its 6 s horizon (`policy.cpa_horizon_s`) and predicts 20.0–23.4 m; the
two drones' clock schedules over the same 6 s never come closer than **36.7–38.2 m**, and the chosen avoidance keeps
the prediction at 25.2–26.4 m. The pair reaches the layer at all because D119 leaves a pair to the schedule only while
both drones are within a quarter of the buffer (1.25 m) of their scheduled points: the sliding drone is **1.30–1.36 m**
behind its point (a fill slide is the fastest motion on the schedule, 07 D116, and the twin's dead time leaves that
lag), the entrant 0.56–0.59 m. So the plan is clear by 11.7 m or more, and the change comes from a tracking lag 0.05–0.11 m
over D119's threshold meeting the layer's straight-line model of a drone on a curve: not a planner fault. Not changed:
loosening D119's threshold spends the half-buffer its proof keeps for the dead time, and the layer is the last line under
every mode. Re-flown with the offsets recorded (the file above is that run). The flight's closest pair is 25.01 m.

---

## Review, seventh session

Reviewer, 2026-11-18, on the Mac, a fresh session (CLAUDE.md §8, `cdawn-review`). Scope: F6's split chain (07 D133, D135),
small items (a) and (b), the re-flown gate batch; the diff `1b94d3f..9a769af` (code: `formation.py`, `agent.py`, `relay.py`,
three test files; `tools/uavsim_line_check.py` and `tools/uavsim_apron_gap.py` are brief B09's). Evidence:
[`eval_results/b02_review7_20261118/`](../../eval_results/b02_review7_20261118/README.md). **Every figure here is from the
twin** unless it says `uavsim`; nothing was flown in `uavsim`.

**Verdict: accepted with follow-ups.** F6 (D135), item (a) and item (b) are accepted, and the split chain flies at `R_COMM`
50. The two costs the Result names are weighed below: one is not a cost, the other is real and small. **Brief B02 is closed.**
Its follow-ups go to brief B04 (rewritten with this review) and brief B10 (the split chain's first `uavsim` flight, written
by B09's reviewer). B10 flies `main` at this review's commit: the code is `9a769af`'s.

### What I re-ran

| Check | Worker | Reviewer | Evidence |
|---|---|---|---|
| `pair50.txt` from the three `runs.jsonl` files alone (no `cdawn` import, not `pair50.py`) | 9.80 found, 8.36 inside 10 s, 80.2 % | **same to the last digit**: 25 paired runs, 9.48 / 7.88 / 9.80 found, 0.00 / 6.92 / 8.36 inside 10 s, 14.5 / 81.3 / 80.2 %, 0 hard-constraint events, 25.00 m. `batch50/` and the gate batch's seeds 1–5 at 50 are identical run for run | `recompute_tables.txt` §1 |
| Gate item 4 from `w33f6_20261118/runs.jsonl` alone | PASS | **PASS, every figure the same**: 180 runs, 18 groups × 10 seeds, no duplicate; 0 events, 0 tolerated overtime, all home; closest pair 25.00 m; longest sortie 1174.8 s; `baseline` and `ber_1e-4` at 100 97.96 % in every seed, 10 of 10. Still one flight per group (finding 3) | `recompute_tables.txt` §2 |
| Two batch runs from their raw logs (`fail1` seed 1 and `combined` seed 4 at 50) | — | connectivity 75.01 / 65.53 %, closest pair 25.00 / 25.00 m, 10 / 10 found, 9 / 5 inside 10 s, longest sortie 1174.6 s: **equal to `runs.jsonl`** | `recompute_raw.txt` |
| Re-flown on a clean worktree of `9a769af`: `baseline` and `fail1` at 50 (check set), `combined` at 50 (batch) | — | **identical in all 82 fields** to `check_items/` and to the batch's seed 1 | `compare_refly.txt` |
| `python tools/verify_all.py` on `9a769af` | 348 passed, 1 skipped | **same**: 348 passed, 1 skipped (8 min 27 s), every audit passes, no upstream drift | `verify_all_9a769af.txt` |
| The diff, line by line (`_design_split`, `_geometry_split`, `_split_grid`, `_covered_split`, `is_link`, `_sizing`'s reason, the cached `entry_point`) | — | no defect found. The split chain goes through the same `_check` (every pair at rest and in a step over a whole sweep, hops, pads, fence, slot speed) as today's line. It is used only where it covers ≥ 1 % more. `_covered_split` counts line slots only (not optimistic) | `git diff 1b94d3f 9a769af -- cdawn` |

### What I flew (twin, `R_COMM` 50, seed 1)

**`fail1` with the loss at eight times**, both commits (`failtimes_table.md`). `fail1` fails the first airborne drone at
600 s. A seed moves only the markers (sixth review, finding 3). So the batch's ten `fail1` runs at 50 are **one failure**,
and "18 → 64 s" is one pair of numbers. This sweep gives the first spread:

| Loss at (s) | 450 | 525 | 600 | 675 | 750 | 825 | 900 | 1050 | mean |
|---|---|---|---|---|---|---|---|---|---|
| connectivity, line → split (%) | 78.5 → 75.2 | 78.4 → 75.2 | 78.6 → 75.0 | 79.1 → 75.9 | 78.8 → 76.0 | 81.3 → 78.2 | 82.9 → 80.7 | 85.2 → 85.0 | 80.3 → **77.7** |
| sites found | 9 → 10 | 9 → 10 | 9 → 10 | 9 → 10 | 9 → 10 | 9 → 10 | 9 → 10 | 9 → 10 | 9.00 → **10.00** |
| reports inside 10 s | 9 → 9 | 9 → 9 | 9 → 9 | 8 → 9 | 9 → 9 | 9 → 9 | 9 → 9 | 9 → 10 | 8.88 → 9.12 |
| recovery, the driver's "whole again" (s) | 27 → 9 | 16 → 74 | 18 → 64 | 74 → 56 | 1037 → 1033 | 962 → 958 | 887 → 883 | 737 → 733 | |
| recovery, 07 D121's measure (s) | 1312 → 1320 | 1246 → 1250 | never → 1181 | never → never | 984 → 973 | 918 → 903 | 852 → 834 | 721 → 695 | |

0 hard-constraint events in all sixteen; closest pair 25.00 m; 0 hand-overs in every one.

**With spare drones on the pads** (`spares_table.md`; the analyser's fleet + 1, and + 2 once). This was to test the
Result's "a fleet one above the analyser's is the obvious remedy". `fail1` at 600, 750 and 900 s, `fail3` and `baseline`
at 50: the spares fly 2–4 hand-overs, and connectivity, finds, reports and both recovery figures are **identical** to the
analyser's fleet. At 50 a drone lost after the fill has no later launch turn before the line ends, so a spare has nothing
to take over. The hole it leaves rides outward one slot per step (rule 3, 07 D97) and cuts every drone outboard of it off
the mast until it leaves the far end. The run of short windows is 695–1320 s (`conn_windows_batch.txt`). **A spare is not
the remedy at 50.** `fail1` at 100 with a spare logged **20.67 m**: the failed drone's wreck falling from the return
layer past a drone on its slot below (`spare_r100_pair.txt`). That is not a planner fault and not caused by the spare
(the same drone fails at the same moment in both runs; only where its neighbours are differs). It is finding 4.

### Findings, by weight × size of the gap

1. **The recovery figures in `gate4.md`, in STATUS and in the Result are not 07 D121's measure** (fault recovery 15 %).
   `gate4.md`'s column is the flight driver's `recovery_whole_again_s`: the first instant after the loss at which the count
   of drones on station is back to the slots. D121 replaced that kind of measure with `conveyor_recovery_s`: until every
   slot is held in a whole period-long window. By D121's measure **no single or triple loss in the gate batch, at any range,
   is recovered before the line ends** (`recompute_tables.txt` §3, both batches). The one exception is the split chain's
   `fail1` at 50, at 1181 s. So the Result's cost "`fail1` recovery 18 → 64 s" **is not a cost**. The driver's figure
   swings 27 → 9 and 16 → 74 s with the loss time; by D121 the split chain is the same or a few seconds better at every
   time. The sixth review reproduced the same column without catching this; neither did I until I read the metric.
   **What stands is the real gap:** a lost drone cuts the chain outboard of it for 700–1300 s at 50. Spares do not help
   there. The targets of 15 s / 30 s (gate item 5) are missed by an order of magnitude at every range, by both designs.
   → **F12**, brief B04 step 2. I corrected STATUS's fault-recovery row with this review. The worker's evidence files are
   left as they are (append-only).
2. **The split chain's connectivity cost under a loss is real, systematic and small** (communication 25 %). It is lower in
   8 of 8 loss times, by 0.2–3.6 points (mean 2.6). In `baseline` it is 0.9 points **higher** (93.4 against 92.5 %). Over
   Part 1's five profiles the paired figure is −1.1 point. `combined`'s −4.9 points at 50 is one flight. Its windows show
   the same mechanism, a hole cutting the arm (`conn_windows_batch.txt`), and its two losses fall on different drones in
   the two designs (`uav_11` / `uav_12` at 600 s: the relay label now follows the sweep).
   **Against the gain:** sites found at 50 rise by 1.92 of 10 (paired), and by exactly 1 in every one of the eight loss
   times. Reports inside 10 s rise by 1.44 (paired) and 0.25 under a loss. Appearance → detection falls 250 → 205 s.
   Mission completion and communication weigh 25 % each. One more site of ten is worth far more than 2.6 points of
   airborne connectivity under an injected loss. Neither cost touches a hard constraint. **Adopted, as the Result
   decided.**
3. **The seeds still do not vary the flight** (every criterion; the strength of the evidence). Every gate-batch group is
   one flight with ten marker layouts. The trade-off in finding 2 is the first one measured over more than one flight, and
   only because I moved the failure time by hand. → F9, B04 step 0.
4. **A drone failed over the line falls through the search layer** (safety 10 %, a hard constraint in the organisers'
   reading). In the twin `fail` drops the drone where it is. A drone failed on the return layer, which runs over the line's
   own track (07 D61), falls past the slot below it (20.67 m, `R_SAFE` 20). In `uavsim` brief B05 plans "switch off" as a
   landing where it is, radio silent. That is a slower descent through the same layer. Whether the organisers count a
   switched-off drone in their separation is not in 03. → F13, B04 step 2.
5. **Brief B09's follow-up (d), the waiting point at `R_COMM` 50** (asked by the user). **The split chain does not change
   it**: the analyser puts it at (−339, 52) on both commits, 58.1 m from the mast and 53.9 m from the gate, out of radio
   range of both. At 60, 75 and 100 it is in range (`waiting_point.txt`, estimate; B09 measured 59 m in `uavsim`). The
   point is the nearest grid point clear of every pad and of every slot at every time. Slot 2 fans ±66° round the gate as
   the sweep goes (try 0 above), and that, not the pads (40.7 m away), keeps it out. **Cost:** an entrant waiting there
   carries no data (it has not searched yet), but it counts as an airborne drone with no route, in our metric and in B09's
   bag check: 0.72 % of airborne time on the 16-slot line, 0.81 % on the split chain (`unrouted_by_state.txt`, `ENROUTE`).
   The largest share without a route at 50 is drones flying home (4.25 %). **B02 should not act on it:** it is not a fault,
   it is under one point of a 25 % criterion, and moving the point means a new waiting rule against slot 2's fan, a change
   to the entry that only `uavsim` can prove safe. It goes to B04 as a reported item (F14), after the work that moves more
   score.
6. **"75 and 100 unchanged" holds for every profile except `endurance_drop`** (record accuracy). After a drop to 15 min
   the successor line at 100 is a split chain too (10 slots; the Result says so). The gate batch's `endurance_drop` at 75 and
   100 therefore differs from `w33_20261118/` (seed 1 at 75: 8 → 10 found, appearance → detection 240 → 582 s, 0 → 6
   command changes; `same_at_75_100.txt`). `w33_20261118/` predates F2 (`8d8df0a`), so the difference mixes F2 and F6.
   Not a defect: written down here.
7. **The analyser is slower on board.** `design` at `R_COMM` 50 takes 10.8 s on the Mac with a batch running (0.3 s at 100;
   8.9 s after a drop at 50). Every drone runs it at the start and on a live change. The change takes effect 360 s later
   (`policy.change_effect_s`), so there is room. It has not been timed on the simulator machine: B10 should log it. The
   test suite now takes 8.7–20 min against about 45 s (CLAUDE.md §5); B04 step 0 may move the random analyser cases under a
   marker that `verify_all` still runs.
8. **Two gaps for B04, measured here.** The GCS judges a drone lost 2–7 times in every undisturbed gate-batch run (B09
   saw 4 in `uavsim`). `emergency_response_s` is empty in every `combined` run at every range: the sweep does not turn
   toward an emergency (07 D121 (3), not built).

**Not verified:** anything in `uavsim` (B10 is the split chain's first flight there); the split chain under live `R_COMM`
or `R_SAFE` changes (none in the check set); the harness matrices of gate item 2 beyond the worker's files.

### Plan marks

W5.4 ☑ in 05 for the twin (the analyser's covered share, fleet and the reason for the split chain at 50 are in every run's
log and in the console's situation report). W3.3 stays ☑. W3.4, W5.1 and W5.2 stay as they are: their `uavsim` side is
B10's and B05's.

### Follow-ups

| # | What | Owner | Blocks |
|---|---|---|---|
| F9 | Seeds that vary the flight (loss time and victim, B03's take-off delay spread, response jitter) | B04 step 0 | B06's final batch |
| F10 | After a `T_MAX_BATTERY` drop: the given-up drones, `all_home` over every drone not lost to an injected failure | B04 step 4 | — |
| F12 | A lost drone cuts the chain outboard of it for 700–1300 s at 50; recovery by D121's measure in every table | B04 step 0 (measure), step 2 (design) | fault recovery 15 % |
| F13 | A failed drone's path through the search layer, in the twin and as B05's "switch off" | B04 step 2, with B05 | — |
| F14 | The waiting point at 50 out of radio range (B09 (d)) | B04, reported item | — |
| — | The split chain in `uavsim`; the on-board analyser's time there | B10 | the hand-in at 50 |
