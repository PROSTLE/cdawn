# B02 · Build the conveyor line on the calibrated twin

Status: **open, Part 2: fourth worker session next** (third review 2026-11-17; gate item 2 restated,
07 D88; repair to be redesigned, 07 D89) · written 2026-11-16 by the reviewer, cut down to the
current task on 2026-11-17 (07 D91) · plan steps **W3.3, W3.4, W5.1, W5.2 (twin side), W5.4** in
[05](../05_PLAN.md) · machine: **any** (nothing here needs the organisers' simulator) · decisions
it implements: 07 **D60–D63, D67–D70, D88, D89** · design: [00 §4](../00_STRATEGY.md).

Read first: `CLAUDE.md`, `docs/STATUS.md`, 00 §4 and §8, then this file. Nothing else is needed to
start. Use the project's virtualenv (the bare `python` command does not exist on the Mac).

**Files this brief owns** (brief B03 runs at the same time on the simulator machine and must not
edit these): everything under `cdawn/autonomy/`, `cdawn/twin/`, `cdawn/models/`, `cdawn/comms/`,
`cdawn/eval/`, the `policy`, `vehicle`, `sensors`, `health`, `apron` blocks of `scenarios/*.yaml`,
and `tests/` for those. **Do not edit** `cdawn/backends/uavsim/`, `tools/uavsim_*`, or the
`uavsim:` block of the scenario: those belong to B03.

---

## Where this stands (2026-11-17)

- **Part 1 (calibrating the twin) is closed** (07 D84). The twin now reads markers, responds and
  stops like the organisers' simulator; the one miss (a lone landing of 47.0 s against 55–65 s)
  is recorded and no landing time is taken from the twin.
- **Built for Part 2:** the geometry and sizing (`cdawn/autonomy/formation.py`, 25 property
  tests) and a first on-board slot protocol (`cdawn/autonomy/conveyor.py`, 07 D81: one shared
  event log, flown a flood interval late). **Nothing flies the conveyor yet.**
- **Why three sessions did not get further:** the gate of 07 D85 asked every drone to agree on
  the slot table at every tick. Each lost drone leaves its neighbours 1.6 × `R_COMM` apart, so
  the line is cut and the news cannot cross; no waiting time fixes that, and the harness measured
  slot numbers, not metres. That gate is retired. D81's event log is to be replaced (step 2).
- **Kill criterion: 2026-11-19** (below).
- Everything before today, word for word: [B02 history](B02_history_20261116_17.md).

## Next task, fourth session (worker)

One commit per step, each with its tests passing. Record as you go (CLAUDE.md §2.5).

1. **Positions and gate item 2 in the harness; no protocol change.** Give
   `tests/test_conveyor_protocol.py` positions in metres along the chain and the checks of gate
   item 2 (below). Run the committed protocol (D81) against it and put the scores in the Result.
   This is the baseline: nobody has yet measured how close two drones actually come.
2. **Clock slots, no repair** (`cdawn/autonomy/conveyor.py`): rule 1 of "The three rules". A
   fixed-size beacon: sysid, position, entry step, and whatever step 4 later needs; no event log.
   Two pad drones must never launch on the same step, also when they cannot hear each other or
   the GCS: say how. Gate item 2 passes in every case at all four loss rates.
3. **Fly it in the twin**, on clock slots:
   - the agent's conveyor branch: fly `formation.slot_state` for the slot the clock gives, the
     two-phase step, the exit, and the entry from the apron with the two property tests "What
     exists already" asks for;
   - GCS mode selection and launch grants; the `Beacon` fields; `relay.feasibility` from
     `formation.design`; the metrics `safety_interventions`, `all_home`, `emergency_response_s`
     and planned against unplanned steps;
   - `policy.mode: frontier` replays bit for bit against a run made before this brief;
   - then **two runs with logs at `R_COMM` 100, seed 1: profile `baseline` and profile `fail1`.**
     Report for each: connectivity, reports inside 10 s, appearance → detection, closest pair,
     longest sortie, safety interventions, every drone home, and for `fail1` the recovery time
     with no repair. These are the first numbers the kill criterion can be judged on.
4. **Repair, by ideation.** Do the `cdawn-ideate` pass yourself, in this session; this brief is
   the permission CLAUDE.md §8 asks for. Options go into 08 §7 as `I#`. Include at least:
   (i) no local repair, the hole rides out (the floor);
   (ii) the inboard neighbour enters the empty slot only after a silence long enough for the loss
   it measures on its other neighbour (state the probability of entering an occupied slot and
   keep it below a stated bound), together with a drone that cannot hear, or is not acknowledged,
   leaving its slot on a shorter timer, without a blind climb into return traffic;
   (iii) the GCS orders the repair when it can name the lost drone, and only drones it can reach
   act.
   Already rejected: waiting for news to flood (07 D87); "move only into space heard to be clear"
   (it never triggers: the next live drone beyond a gap is out of radio range).
   Build the chosen one in the harness to gate item 2, then in the agent; re-fly `fail1` and
   report recovery against the floor of step 3.
5. **One holder per confirm task** (07 D86): in the old planner two drones sent to the same
   confirm point close to 13.1 m again and again (`eval_results/b02_review2_20261116/breach_pairs.txt`).
   Give a confirm task one holder at a time, or have frontier searchers in the RGB world skip the
   confirm flight. Re-fly seeds 4 and 1 at `R_COMM` 100 and report the breaches left. Due before
   any batch with frontier searchers and before fallback (b) of the kill criterion.

Then write `## Result, fourth session` at the bottom of this file ("Report back") and stop for
review. The gate batch (item 4) starts after that review. If the session ends early, stop at the
end of a step and write the Result there.

**You decide alone** (log each choice as a `D#` in 07): every detail these steps leave open; any
fix for a failing case that keeps the three rules. Before building a fix, write two or three
options and why you chose one; prefer the simplest that cannot break separation. Up to four
attempts per step. After each attempt run the whole of gate item 2 and add a row to a score table
in the Result (cases passed at each loss rate), so the trend can be seen.

**You do not decide alone** (stop and report): changing or narrowing a gate; a fixed waiting time
for news to arrive; a shared log or membership list on which separation depends; any fix that
keeps drones apart only if a message arrives; a different design from the three rules.

**Stop when:** four attempts on one step have not passed; or two attempts in a row score the same
or worse than the one before; or you think a gate, a rule or this design is wrong. In the last
case say so with evidence: that is not weakening a gate (CLAUDE.md §8, 07 D90).

**When you stop:** commit protocol code only if it passes gate item 2. Otherwise keep the attempts
under `eval_results/`, commit no protocol code, and report the best score and what breaks it.

**Open, do not solve silently:** a live change of `R_COMM`, `R_SAFE` or `T_MAX_BATTERY` changes the
slot spacing, and two drones flying different spacings is the same agreement problem again.
Steps 1 to 3 run with fixed parameters. Propose how a change takes effect (for example at a stated
future step time) in step 4's ideation, or leave it for the Part 2 review; say which.

---

## The three rules (07 D88)

1. **Scheduled moves come from the clock.** A drone's slot is `1 + the number of step times since
   its own entry`. Normal rotation needs no message, so a lost message cannot upset it.
2. **A message may always make a drone hold or slow.** Hearing a drone closer than
   `R_SAFE + buffer` ahead on the chain is a reason to wait.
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

The design is in 00 §4. What follows is what the code must do. Steps 1 to 5 above say what to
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
- **A lost drone** leaves a hole. Until step 4 chooses a repair, nobody moves for it.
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
   reports inside 10 s ≥ 9 of 10, mean appearance → detection ≤ 80 s. In **every** run at every
   range: 0 collisions, 0 separation violations, 0 geofence exits, 0 flat batteries, 0 overtime
   sorties, every drone home at the end. `tools/sortie_duration.py` on the logs exits 0.
5. Recovery time after `fail1` and `fail3`: ≤ 15 s at `R_COMM` 100, ≤ 30 s at 50. These are targets:
   a miss is written down as a miss and is not part of the kill criterion. Estimate: 15 s at
   `R_COMM` 100 leaves no room for any wait (the 5 s timeout plus 80 m at `vehicle.v_max_mps`
   is already about 14 s).
6. `tools/compare_batches.py` against the Part 1 baseline, per range.

### Kill criterion (00 §4)

Three working days after Part 2 started: **2026-11-19**. If gate item 4 is not met at `R_COMM`
100, apply the fallbacks of 00 §4 in order and say so in the Result. If the gate is met at 100 but not at 50,
that is not a kill: report the covered share at 50 and go on.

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

Under `## Result, fourth session` at the bottom of this file, then set Status to **done, awaiting
review** (or **stopped**, with why):
1. Per part: what changed (files), the design chosen where the brief left a choice, commit hashes.
2. Per gate item: pass or fail with the evidence path.
3. The score table of gate item 2 (one row per attempt), the two flown runs of step 3, and, once
   there is a batch, the comparison against the Part 1 baseline per range: finds, appearance →
   detection, connectivity, reports inside 10 s, recovery, separation, longest sortie, safety
   interventions, fleet used.
4. What you could not verify, what surprised you, and anything outside the brief you noticed.

---

## History

Moved word for word to [B02_history_20261116_17.md](B02_history_20261116_17.md) on 2026-11-17
(07 D91). Where older documents cite a section of this brief, it is there:

| Section | What it holds |
|---|---|
| "Part 1", "Result", "Review" | calibrating the twin: decode curve, velocity response, the landing attempts; the half-second dead time found in review |
| "Result, second session", "Review, second session" | dead time adopted (07 D78–D80), calibration table, the baseline batch, the first slot protocol (07 D81); the confirm livelock (D86) and the every-tick finding (D85) |
| "Result, third session" | three protocol redesigns against D85, none passing (07 D87) |
| "Review, third session" | why D85 was the wrong gate; the re-runs (`eval_results/b02_review3_20261117/`); the text of 07 D88 and D89 as first written |
