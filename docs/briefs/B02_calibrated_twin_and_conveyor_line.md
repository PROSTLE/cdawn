# B02 · Calibrate the twin to the organisers' simulator, then build the conveyor line

Status: **open, Part 2: third review 2026-11-17** (gate item 2 replaced, 07 D88; repair to be redesigned, 07 D89; the next worker task is "Next task, fourth session" at the end of this file) · written 2026-11-16 by the reviewer (review [R01](R01_review_20261116.md)) ·
plan steps **W3.2b (new), W3.3, W3.4, W5.1, W5.2 (twin side), W5.4** in
[05](../05_PLAN.md) · machine: **any** (the development Mac; nothing here needs the organisers'
simulator) · decisions it implements: 07 **D58–D63, D67** · design: [00 §4](../00_STRATEGY.md).

Read first: `CLAUDE.md`, `docs/STATUS.md`, 00 §4 and §8, R01, then
`eval_results/uavsim_w21_20261116/README.md` and `eval_results/uavsim_w15_20261116/README.md`.
Use the project's virtualenv: `source .venv/bin/activate` (the bare `python` command does not
exist on this Mac).

**Files this brief owns** (brief B03 runs at the same time on the simulator machine and must not
edit these): everything under `cdawn/autonomy/`, `cdawn/twin/`, `cdawn/models/`, `cdawn/comms/`,
`cdawn/eval/`, the `policy`, `vehicle`, `sensors`, `health`, `apron` blocks of `scenarios/*.yaml`,
and `tests/` for those. **Do not edit** `cdawn/backends/uavsim/`, `tools/uavsim_*`, or the
`uavsim:` block of the scenario: those belong to B03.

---

## Why this comes first

Three measurements in the organisers' simulator showed the twin is kinder than the world we are
scored in: it reads markers up to 30 m (real frames: not above 20 m), it changes velocity in under
a second (ArduCopter: 2–3 s), and it lands in about 25 s (real: 55–114 s). Two hard constraints
that hold in the twin are broken there (separation 9.3 m; a sortie of 381–384 s on a 360 s limit).
Every later number depends on a twin that tells the truth, and the twin in Docker is one of the two
things we hand in (07 D64). So Part 1 makes the twin honest, and Part 2 builds the search mode on
it.

---

## Part 1 — W3.2b: calibrate the twin (07 D58). About one day

**1a. Decode curve.** `sensors.rgb.decode_calibration` in `scenarios/forest_1km.yaml` is the
organisers' still-camera table `[S15]`. For `uavsim_forest_500` replace it (in that file, as an
override) with our own measurement: for each height flown in
`eval_results/uavsim_w15_20261116/run{1,2,3}/decode_table.json` (and `frames.jsonl` if the table
does not have the counts), one row `[height_m, frames decoded, frames with the plate wholly in
view]`, **pooled over every marker, speed and offset at that height**. Pooling keeps the weak
marker (marker 0: 0.59–0.68 at 20 m) in the 20 m rate. Do not type the counts by hand: write
`tools/twin_calibration.py` that reads the evidence files and prints the YAML rows and a
comparison table, and paste its output. Keep `[S15]` in `forest_1km.yaml` (frozen world).
`DecodeModel.fit` is a monotone logistic in plate pixels and the data are not monotone at 30–35 m:
that is acceptable as long as the fitted per-frame probability is within the measured range at 15,
18 and 20 m and **not above the measured rate at 25 m and beyond**. If the logistic cannot do
that, cap it (a scenario value) rather than leave the twin optimistic. Cite 03 C12.

**1b. Velocity response.** `cdawn/twin/sim.py::_integrate` moves velocity toward the setpoint
with an acceleration limit only. Fit a response to the W1.2 flight
(`eval_results/uavsim_w12_20261116/link.jsonl`, per-tick commanded and measured velocity: 90 % of
a 5 m/s step after 2.25–3.0 s, 1 % overshoot): a first-order lag plus the acceleration limit is
enough. New scenario values under `vehicle` (for example `response_tau_s`), fitted by the tool of
1a, not typed. The value the **agents plan with** (`vehicle.a_max_mps2` in `horizon_speed`, the
safety layer's look-ahead, the lane-arrival tolerances) must describe the same vehicle: an agent
that believes it can stop faster than the twin lets it is the bug that produced 9.3 m.

**1c. Landing and hover.** In `uavsim` a lone landing took 57–61 s from the agent's LANDING state
to disarm (drone 0, both W2.1 runs), against 22–25 s in the twin. Two real effects are missing
from the twin: the vehicle wanders 1–2 m in a hover, so the agent's "descend only within 1 m of
the pad" rule stalls; and the hand-over at the bottom (centring 3.5–4.8 s, ArduCopter's own
landing 4.8–6.2 s from 1.5 m). Add both to the twin as scenario values fitted from
`eval_results/uavsim_w21_20261116/landing_times.json` and `run2/events.jsonl`. Target: a lone
lander in the twin, with today's agent, takes 55–65 s from LANDING to on-ground.

**1d. Calibration table and the new baseline.**
- `eval_results/w33cal_<yyyymmdd>/calibration.md`: one table, twin against `uavsim`, for decode
  rate by height, velocity step response, lone landing time, hover position error. This table
  goes into the report as our case that the twin "captures the required physics" `[S37]`.
- Batch on the calibrated twin with **today's** planner: 500 m world, seeds 1–5, profiles
  `baseline,fail1,fail3,ber_1e-4,combined`, `R_COMM` 50 and 100, into
  `eval_results/w33cal_<yyyymmdd>/`. Compare with `eval_results/w31_20261116`
  (`tools/compare_batches.py`, `tools/compare_metrics.py`).

**Gate, Part 1.**
1. New tests: twin decode probability per frame at 20 m inside the measured range and at 25 m not
   above the measured rate; a 0 → 5 m/s step reaches 90 % in 2.25–3.0 s; a lone landing takes
   55–65 s. `forest_1km` tests untouched and passing (its behaviour may change only through the
   vehicle response; if a 1 km test fails for that reason, give `forest_1km` the old response
   values rather than editing the test, and say so).
2. `python -m pytest -q` and `python tools/verify_all.py` pass.
3. The baseline batch exists. **Expected and acceptable:** more separation violations and
   overtime sorties than w31. That is the twin now agreeing with the organisers' simulator. Report
   the numbers as they are; do not tune the old planner to hide them.

---

## Part 2 — W3.3: the conveyor line (07 D60–D63). Three working days, then the kill criterion

The design is in 00 §4. Read it before this section. What follows is what the code must do.

### Required behaviour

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
- Link slots: evenly on the straight segment from the GCS mast to the first search slot, as many
  as the **longest** such segment over a sweep needs at spacing `d`; when the segment is shorter
  they close up evenly (never closer than `R_SAFE + buffer`; park the surplus at the GCS end).
- Output for slot number `i` at time `t`: position, velocity, and which layer. Also: the number of
  slots, the rotation period, the fleet needed (below).
- Everything is derived; nothing about 500 m, 24 pads, 20 m or 50 m is typed (04).

**Slots and steps (onboard, works with no GCS and with lost packets).**
- Each airborne chain drone holds a slot number (1 = nearest the GCS) and a step counter, and
  broadcasts both in its beacon.
- **Entry step:** a drone that takes off to join broadcasts a step; every chain drone adds one to
  its slot number and flies to the new slot. All move in the same direction at the same time.
- **Repair step:** when the drone in slot `g` has been silent for `health.heartbeat_timeout_s`,
  its neighbours flood "gap at `g`"; every drone with a slot number below `g` adds one. A spare
  takes off into slot 1.
- **Catch-up:** a drone that hears a neighbour with a higher step counter applies the steps it
  missed. Steps are idempotent by counter. Two drones must never hold the same slot: resolve a
  clash by sysid and log it.
- **Exit:** a drone whose slot number exceeds the number of slots leaves: over the last slot it
  climbs straight up to the return layer (first checking, by beacons, that no drone on the return
  layer is within `R_SAFE + buffer` horizontally), then flies home on the return layer at
  `vehicle.v_max_mps` (D67).
- **When to launch.** Normal rotation: one launch every rotation period
  `P = (T_MAX_BATTERY − take-off time − flight home from the last slot − apron.landing_budget_s −
  policy.landing_reserve_s) / number of slots`, on the GPS clock. Start of the mission: one launch
  per apron cycle until the chain is full. The GCS grants take-off when it is reachable (existing
  `Plan.takeoff_clear`); if no plan has arrived for `health.fallback_return_s`, pad drones apply
  the same clock rule themselves, lowest sysid first.
- A drone must be home within `T_MAX_BATTERY` whatever happens: the existing energy trigger stays
  as a backstop. A mid-chain drone that hits it leaves by the exit procedure from where it is, and
  the chain treats it as a gap.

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
- New scenario block `apron`: `landing_budget_s` (arrival over the own pad → on the ground) and
  `takeoff_cycle_s` (take-off command → clear of the apron). **Starting values:** measure both in
  the calibrated twin with this new procedure (a lone drone, 20 landings) and use the worst value
  plus 20 %; `takeoff_cycle_s` not below 25 (the W2.1 interval). The 55–114 s measured in `uavsim`
  belong to the old procedure (hold ring, crossing, neighbours pushing) and are not the budget for
  this one. B03 measures the new procedure in the organisers' simulator and its numbers
  **replace** the twin's (`docs/STATUS.md`, "Handoff notes"); if they are larger, re-run the gate.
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
   the reviewer as `tests/test_formation.py`, see "Head start": keep them passing and extend them
   for anything you add):
   neighbour distance ≤ `relay_spacing_fraction × R_COMM` and ≥ `R_SAFE + buffer` for every pair
   of slots at every time; every slot inside the geofence; the union of search footprints covers
   the forest width; a step keeps all of that true while drones are in motion; the rotation period
   never yields a planned sortie above `T_MAX_BATTERY`.
2. **Protocol tests:** a drone lost at each slot in turn, a drone lost during a step, two lost at
   once, 30 % of beacons dropped, no GCS for 300 s: afterwards slot numbers are unique and
   contiguous from 1, and no drone is outside its slot.
3. `python -m pytest -q` and `python tools/verify_all.py` pass; `policy.mode: frontier` replays
   bit for bit against a run made before this brief.
4. **The 00 §4 gate**, on the calibrated twin: seeds 1–10, profiles `baseline, fail1, fail3,
   ber_1e-4, combined, endurance_drop`, `R_COMM` 50, 75 and 100, fleet from the analyser, into
   `eval_results/w33_<yyyymmdd>/` with `--keep-logs`. At `R_COMM` 100: connectivity ≥ 90 %,
   reports inside 10 s ≥ 9 of 10, mean appearance → detection ≤ 80 s. In **every** run at every
   range: 0 collisions, 0 separation violations, 0 geofence exits, 0 flat batteries, 0 overtime
   sorties, every drone home at the end. `tools/sortie_duration.py` on the logs exits 0.
5. Recovery time after `fail1` and `fail3`: ≤ 15 s at `R_COMM` 100, ≤ 30 s at 50.
6. `tools/compare_batches.py` against the Part 1 baseline, per range.

### Kill criterion (00 §4)

Three working days after Part 2 starts. If gate item 4 is not met at `R_COMM` 100, apply the
fallbacks of 00 §4 in order and say so in the Result. If the gate is met at 100 but not at 50,
that is not a kill: report the covered share at 50 and go on.

---

## Rules for this brief

- Hard constraints are zero-tolerance (CLAUDE.md §3.6). A change that removes a separation
  violation by flying slower is fine; one that hides it (a looser metric, a shorter log) is not.
- Do not weaken a gate, a test or an audit. If a gate cannot be met, stop and write what you
  tried (CLAUDE.md §4).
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

## Head start left by the reviewer (2026-11-16; revised the same evening, 07 D68–D70)

`cdawn/autonomy/formation.py` (geometry, the step, sizing and the apron schedule as pure
functions), `tests/test_formation.py` (**gate item 1: 25 property tests, passing**),
`tools/conveyor_estimate.py` (prints what the analyser derives; `--needs`, `--landing`,
`--takeoff`, `--r-comm`, `--manifest`) and a provisional `apron` block in
`scenarios/forest_1km.yaml` are committed. **Nothing flown imports the module yet.** It was written
by the reviewing model, so the session that reviews this brief reviews the module and its tests
too. Read the module's docstring first: it is the contract.

**Where the module differs from "Required behaviour" above. The module is right; build on it.**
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
3. **The rotation period** is not the one-line formula above. `design` returns `period_s`,
   `landing_start_s` (how long after the step at which it left the line a drone starts its
   descent: it may hold over its own pad on the return layer), `sortie_s`, `apron_mode` and
   `fleet_needed` (07 D69). Take-offs end at step times. Fly exactly this schedule, or change the
   analyser and its tests in the same commit.
4. `covered_fraction` is the share of the width under the footprints, and `reason` says what
   stopped the line being wider: `apron`, `fleet` or `battery…`.

**What the module does not cover and you must build and test (gate item 2 and the batch).**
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
00 §4; estimates, not results):
- With the provisional 60 s landing and 25 s take-off the **apron limits the line at every range**:
  11 slots, 36 % / 65 % / 75 % of the width at `R_COMM` 50 / 75 / 100. The full width needs a
  landing of at most 49 s at 100, 41 s at 75, 9 s at 50 (take-off 25 s). With 35 + 20 s: full
  width at 75 and 100, 92 % at 50 with a fleet of 23.
- **Overlapping a take-off with a landing on far-apart pads does not help on the organisers'
  apron**: 8 of the 24 pads qualify, too few for a rotation, so `apron_mode` is always
  `sequential` there. The model is in and tested on a made-up split apron.
- So the 00 §4 gate at `R_COMM` 100 (connectivity ≥ 90 % over the **whole** forest) can only be
  met if the landing budget is 49 s or less. Use B03's measured values as soon as they are in
  `docs/STATUS.md`; until then run with the scenario's values and report the covered share.

## Report back

Under `## Result` at the bottom of this file, then set Status to **done, awaiting review** (or
**stopped**, with why):
1. Per part: what changed (files), the design chosen where the brief left a choice, commit hashes.
2. Per gate item: pass or fail with the evidence path.
3. The calibration table (Part 1) and the comparison against the Part 1 baseline (Part 2), per
   range: finds, appearance → detection, connectivity, reports inside 10 s, recovery, separation,
   longest sortie, safety interventions, fleet used.
4. What you could not verify, what surprised you, and anything outside the brief you noticed.

---

## Result

Worker session, 2026-11-17, on Windows 11 x86-64 (the development Mac was not used; `.venv` made
here with Python 3.13.5 from `requirements.txt`, plus `pymavlink` 2.4.50 and `opencv-contrib-python`
5.0.0, which `pytest` needs because it collects `tools/uavsim_marker_test.py`; neither is in
`requirements.txt`). Part 1 only, as asked; `formation.py` and `conveyor_estimate.py` untouched.
**Status: stopped at 1c.** Two different models of the missing landing time both miss the target, so
by the instruction for this session (and CLAUDE.md §8.3) I stopped there. 1d (calibration table,
baseline batch) is **not started**.

### 1. What changed, per step

| Step | Commit | Files | Design chosen where the brief left a choice |
|---|---|---|---|
| 1a decode curve | `e9e77b6` | `tools/twin_calibration.py` (new), `cdawn/models/detection.py`, `cdawn/twin/sensors.py`, `cdawn/autonomy/sensing.py`, both scenarios, `tests/test_twin_calibration.py` (new) | Cap = `sensors.rgb.decode_min_px` 24.7: no decode at or below the plate size at the lowest height ≥ 25 m where the fit exceeds the pooled rate (25 m), rounded up. **Also** the twin now sizes the plate by height above it, not slant range, in the scored world (`sensors.rgb.plate_px_from: height`); the 1 km world keeps slant range (07 D73) |
| 1b velocity response | `85f2649` | `cdawn/twin/sim.py`, `cdawn/autonomy/safety.py`, `agent.py`, `gcs.py`, `scenarios/forest_1km.yaml` (vehicle block, both worlds), tool, tests | First-order lag on horizontal velocity only (vertical was not measured); `a_max_mps2` 1.88 is both the twin's limit and what the agents plan with; `safety.stopping_distance` is the model's exact stop and feeds `horizon_speed` and the geofence look-ahead (07 D74). `SafetyConfig.from_scenario` added |
| 1c landing and hover | the commit that adds this Result (attempts only) | `cdawn/twin/sim.py` (hand-off and wander mechanics, **off**: no scenario sets `vehicle.landing` or `vehicle.hover_wander`), tool (`--landing-attempts`), `eval_results/w33cal_20261117/` | none adopted |

### 2. Gate items

| Gate item | Result | Evidence |
|---|---|---|
| 1. Twin decode at 20 m inside the measured range, at 25 m not above | **pass**: 0.813 at 20 m (measured rows 0.588–0.992); 0 at 25, 30, 35 m (pooled 0.086, 0, 0.049) | `tests/test_twin_calibration.py`, `python tools/twin_calibration.py` |
| 1. 0 → 5 m/s step reaches 90 % in 2.25–3.0 s | **pass**: 2.80 s on the twin's own integrator | same |
| 1. A lone landing takes 55–65 s | **fail**, twice (§4) | `eval_results/w33cal_20261117/landing_attempts.json` |
| 1. `forest_1km` tests untouched and passing | **pass**: no test edited; every 1 km test passes with the new vehicle response (no fallback values needed) | `pytest -q`: 126 passed |
| 2. `pytest -q` and `tools/verify_all.py` | **pass** at every commit (123, 126, 126 tests; audits, ledger, drift) | 06 §D rows of 2026-11-17 |
| 3. Baseline batch `eval_results/w33cal_<date>/` | **not run** (1d not started) | none |

### 3. Calibration so far (twin against `uavsim`; the full table is 1d)

| Quantity | `uavsim` (measured) | Twin before | Twin now |
|---|---|---|---|
| Decode per frame, 15 / 18 / 20 m | pooled 0.930 / 0.921 / 0.832 | 0.967 / 0.967 / 0.967 | 0.938 / 0.921 / 0.813 |
| Decode per frame, 25 / 30 / 35 m | pooled 0.086 / 0 / 0.049 | 0.967 / 0.967 / 0.400 | 0 / 0 / 0 |
| Decode 28 m off-centre at 20 m | 0.93 (marker 1, W1.5 run 2) | about 0 (slant range) | the same as at the centre |
| 0 → 5 m/s, time to 90 % | 2.25–3.0 s | under 1 s | 2.80 s |
| Cruise cap at `R_COMM` 50, `R_SAFE` 20 (`horizon_speed`) | n/a | 9.49 m/s | 7.35 m/s |
| Lone landing, LANDING → on the ground | 57.2, 60.7 s | 22–25 s | 26.6 s (lag only); **32.4 s** with the measured hand-off |

### 4. Step 1c: what I tried

The real lone lander (drone 0, both W2.1 runs) crosses 65 m to its pad in about 17 s, then spends
33.0–33.8 s descending 8.0–8.4 m over it: mean 1.55–1.60 m from the pad, only 24–31 % of the 1 Hz
samples inside the agent's 1 m descent radius. Then centring takes 3.5–4.8 s and ArduCopter's LAND
4.8–6.2 s. The twin after 1b crosses in the same 17 s but descends in about 6 s, with 86 % of
samples within 1 m. Fitted and kept as scenario-ready values: `vehicle.landing` = hand-off 1.5 m,
capture 3.0 m (mirrored from the `uavsim:` block), centring 4.2 s and LAND 5.65 s (run 2 medians).
With only that: **32.4 s** on every seed.

1. **Random hover wander** (an Ornstein–Uhlenbeck velocity disturbance, `vehicle.hover_wander`),
   grid-fitted on 6 seeds to the mean distance, the share within 1 m and the stall time. Best
   (σ 1.5 m/s, τ 8 s): mean 1.81 m, 29 % within 1 m, but a stall of 23.3 s against 33.4 s, and lone
   landings of **36.4–71.2 s** (mean 55.0), where the two real ones were 57.2 and 60.7 s. A random
   wander large enough to stall the descent also scatters the landing time; it does not reproduce a
   steady 60 s.
2. **The agent as flown, on the calibrated airframe.** The real trace oscillates 0.1 ↔ 2.5 m with a
   period of 3–4 s, which looked like the planning mismatch 1b fixed (the W2.1 agent planned with
   3.0 m/s² on an airframe that gives 1.88 with a lag). The tool rebuilds the W2.1 run 2 scenario
   from git, matched by its provenance hash (commit `3eceaf9`), and flies that agent configuration
   on the calibrated airframe with no wander: one small overshoot, then a clean descent, **33.4 s**
   on every seed. The mismatch alone does not make the limit cycle.

### 5. What I would try next (not done; for the reviewer)

- **Latency in the `uavsim` loop.** W1.2 was flown by a one-drone tool sending a setpoint every
  0.1 s, and the fit there found almost no dead time (0.2 s at best). W2.1 ran four agents, the GCS
  and the radio model at a real-time factor of 0.33–0.62. A command or pose delay of the order of a
  second would turn the agent's `sqrt(2 a d)` approach into a 3–4 s, 2 m limit cycle like the one
  measured. The runner's own log (`events.jsonl`: setpoint and pose stamps) should show whether the
  delay is there; a dead time in the twin would then be a fitted scenario value. Check that first.
- If the latency is not there: accept 32 s plus a stated, unexplained residual in the calibration
  table, rather than a wander that fits the mean and not the time.
- Either way, Part 2 replaces this landing procedure (07 D62) and `apron.landing_budget_s` comes
  from B03's measurement of the new one. So 1c matters most for the 1d baseline and for the report's
  claim that the twin captures the landing.

### 6. Not verified, surprises, outside the brief

- Nothing here was run in the organisers' simulator; everything comes from the logged evidence.
- **Surprise: the twin sized plates by slant range**, so it read almost nothing in the outer part
  of the footprint; the planner already used height. Fixed for the scored world (07 D73).
- **Outside the brief, for B03:** `cdawn/backends/uavsim/runner.py` builds `SafetyConfig`
  positionally, so in `uavsim` the geofence look-ahead still ignores the lag (its agents, built from
  the scenario, do not). One line: `SafetyConfig.from_scenario(sc)`.
- `test_limit_below_time_flown_is_flagged_and_drone_returns_at_once` now has little margin: with
  the first, looser stopping bound a drone landed 125.8 s after the drop against the test's 120 s;
  with the exact one it passes. Expect it to fail if the twin gets slower again (for example when a
  1c landing model is adopted).
- `requirements.txt` lacks the `uavsim`-only packages that `pytest -q` needs on a clean machine
  (`tools/uavsim_marker_test.py` is collected as a test module).

---

## Review

Reviewing session, 2026-11-16 evening, development Mac (macOS arm64, `.venv`), on `main` after
pulling the worker's seven commits and replaying the local B03 commit on top. The worker dated its
records 2026-11-17; its commits are from 2026-11-16 19:01–19:34 IST. The evidence folder keeps its
name (`eval_results/w33cal_20261117/`). The commit hashes in Result §1 are from before the worker's
rebase: on `main` they are `e5d4f59` (1a), `ef4efcc` (1b) and `0f7cbcf` (1c).

**Verdict: 1a accepted. 1b accepted with one follow-up that is also the answer to 1c. 1c: stopping
was right; the next attempt is specified below. The brief stays open; plan step W3.2b stays ◐.**
Part 2 has not been started and should not wait for the rest of Part 1 beyond the one fix below.

### What was re-run

| Check | Result |
|---|---|
| `python tools/verify_all.py` on the pulled tree, with the B03 session's uncommitted files present | **PASS**: 156 tests, hardcode and fair-play audits, ledger citations, upstream drift |
| 1a rows recomputed from the raw `frames.jsonl` of W1.5 runs 1–3 (5 419 frames), not from the tables the tool reads | identical to the scenario: 902/970, 523/568, 1272/1528, 101/1174, 0/687, 24/492 |
| 1a off-centre claim, W1.5 run 2 at 20 m | confirmed: 0.985 at 21 m and 0.932 at 28 m off-centre (0.980 at the centre) |
| `python tools/twin_calibration.py` | prints the scenario's values (cap 24.7 px, τ 0.826 s, 1.881 m/s²) |
| 1b stopping distance and `horizon_speed` algebra | correct for the model as written (7.35 m/s at `R_COMM` 50, `R_SAFE` 20) |
| 1b fit, repeated on the log as one record with a dead time | **differs from the Result**, below |

### Finding 1 (1b and 1c): the airframe has a dead time of about half a second, and the twin has none

`eval_results/b02_review_20261116/`.

- In every leg of W1.2 the measured velocity starts to follow a new command 0.5–0.75 s late (the
  log's tick is 0.25 s): a slow-down commanded at 8.50 s shows at 9.25 s, and so on for all four
  legs. The adopted model starts moving at once.
- Fitted as one continuous record, a dead time of 0.50 s with a short lag and 2.09 m/s² has a sum
  of squares of 19.7; the best fit with no dead time has 37.5; the adopted values have 47.8.
  07 D74 says a dead time "fitted no better (64–72 against 68)". That comparison is not in the tool
  or on disk, and it holds only when each leg is fitted on its own, because a leg's first ticks
  still answer the previous leg's command (same parameters leg by leg: 67–76).
- **This is the missing landing time.** The W2.1 trace of the lone lander is a steady oscillation
  of about ±2.3 m with a period of about 5 s (`uavsim_w21_20261116/run2/events.jsonl`), not a random
  wander: the brief's own description ("wanders 1–2 m in a hover") was wrong, and the worker's
  suspicion in Result §5 was right. With the setpoints reaching the twin's integrator 0.6 s late
  (patched from outside, nothing else changed), the W2.1 agent configuration lands in **56.0 s** on
  every seed (measured 57.2 and 60.7 s); today's agent takes 41.6 s. It is steep: 0.4 s gives
  38.0 s and 0.8 s gives 78.6 s.
- **It also matters for separation.** The agents plan a stop of 15.0 m from 7.35 m/s; with the
  0.50 s fit it is about 16.6 m (estimate from the fit, not a flight), so two drones meeting
  head-on at the horizon speed at `R_COMM` 50 would stop about 17 m apart, inside `R_SAFE`. The twin
  cannot show this because it shares the agents' optimistic model: the same kind of fault 1b was
  written to remove.

**Next attempt at 1b/1c (worker, about half a day; 07 D78):**
1. `tools/twin_calibration.py`: fit the W1.2 log as one record with a third value,
   `vehicle.response_delay_s`; keep the leg-by-leg numbers only for the 90 % statistic.
2. Twin: hold each setpoint for that long before `_integrate` uses it (interpolate between ticks
   or state the rounding). Agents: `stopping_distance` adds `v × delay`; `horizon_speed` and the
   geofence look-ahead follow. Extend the three 1b tests; they must still pass.
3. Enable the measured hand-off (`vehicle.landing`) in `uavsim_forest_500`; **delete**
   `vehicle.hover_wander` and `_wander` (tried, not adopted, and CLAUDE.md §3.1 allows no twin work
   beyond the calibration).
4. **The 1c gate is amended:** the *W2.1 agent configuration* (the tool's `twin_lone_landing_as_flown`)
   lands in 55–65 s on the calibrated twin. Today's agent is reported as it comes out, not held to
   55–65 s: 1b made it brake more gently, and the 57–61 s were flown by the old one.
5. One attempt. If it misses, write the residual into the calibration table and go on to 1d and
   Part 2; do not try a third model.

### Other findings

| # | Finding | Owner |
|---|---|---|
| 2 | `scenarios/forest_1km.yaml` still has `apron.landing_budget_s` 60 and `takeoff_cycle_s` 25. B03 measured 45 and 19 (`eval_results/uavsim_apron_20261116/`). With them the analyser gives the full width at `R_COMM` 75 and 100 (fleets 19 and 18) and 75.5 % at 50 (`python tools/conveyor_estimate.py --fleet 24 --needs --landing 45 --takeoff 19`; estimate) | B02, first step of Part 2 |
| 3 | `cdawn/backends/uavsim/runner.py:244` builds `SafetyConfig` by position, so in the organisers' simulator the geofence look-ahead ignores the lag (and will ignore the dead time). Confirmed; the worker's one-line fix is right: `SafetyConfig.from_scenario(sc)` | B03 |
| 4 | The vertical acceleration limit is `2 × a_max`, so it fell from 6.0 to 3.76 m/s² with 1b and nothing measured it. State it in the 1d calibration table as not calibrated | B02 1d |
| 5 | The decode cap makes the twin read nothing at 25 m and above, where the real camera read 8.6 % and 4.9 %. Conservative and inside the gate; say so in the 1d table | B02 1d |
| 6 | Two sessions used D73 and D74 on the same evening. The published pair (B02) stays; the B03 commit's two rows are now **D76 and D77** (07, `docs/10`, `eval_results/uavsim_apron_20261116/README.md`). The B03 session's uncommitted files cite a D75 of its own, left alone | done in the pull |
| 7 | `plate_px_from: height` and `SafetyConfig.from_scenario` go beyond the brief's letter; both are justified by evidence and tested. Accepted | — |

### Not reviewed

- **The conveyor head start** (`cdawn/autonomy/formation.py`, `tests/test_formation.py`,
  `tools/conveyor_estimate.py`). Its 25 tests pass and the estimate was re-run with B03's apron
  values; the module itself was not read line by line. That review is still owed and belongs with
  the review of Part 2, when something flies it.
- Nothing here ran in the organisers' simulator. The dead time and the 56.0 s are twin-side checks
  of a mechanism (CLAUDE.md §3.1): the landing budget that counts is B03's.

---

## Result, second session

Worker session, 2026-11-16 from 20:15 IST (the real date; the first session's "2026-11-17" was also
2026-11-16), Windows 11 x86-64, `.venv` (Python 3.13). Continued from the Review: steps A–C as the
user's hand-off asked, then the start of Part 2. **Status: stopped: out of session during Part 2.**
The on-board slot protocol is built and tested; nothing flies the conveyor yet. Part 2 started on
2026-11-16, so its kill criterion falls on 2026-11-19.

### 1. What changed, per step

| Step | Commit | Files | Design chosen where the brief left a choice |
|---|---|---|---|
| A. Dead time (Review items 1–5, 07 D78) | `e71494e` | `tools/twin_calibration.py`, `cdawn/twin/sim.py`, `cdawn/autonomy/safety.py`, `agent.py`, `gcs.py`, `energy.py`, both scenarios, `tests/test_twin_calibration.py`, `eval_results/w33cal_20261116/` | The one-record fit gives **0.55 s dead time, τ 0.065 s, 2.25 m/s²** (resolved to 0.01 s); the leg-by-leg fit is kept only for the 90 % statistic. Twin: each tick spends a fraction f on the setpoint k + 1 ticks old and 1 − f on the one k ticks old, mixing the two **updates**. Mixing the targets was tried first: the acceleration limit undid it and rounded 0.55 s down to 0.4 s, so the twin stopped 0.5 m short of the planned stop from 2 m/s. The dead time applies to all three axes. `stopping_distance` adds `v × delay`; `horizon_speed` = `stop_speed(D/2)`. **Beyond the letter of the brief, needed to keep the suite passing without weakening a test:** D79 (the agents approach a point at `stop_speed`, not `sqrt(2ad)`: with the dead time the old approach limit-cycled over the pad and ran two drones flat in `test_sortie_cap.py`) and D80 (every landing budget adds the hand-off `vehicle.landing`, and the twin hands off only an agent in LANDING: keyed on `sp.landing`, which is also set in TAKEOFF, it put every drone back on its pad 5 s after take-off). `vehicle.hover_wander` and `_wander` deleted; `--landing-attempts` replaced by `--landing` |
| B. Apron values | `1ff73b7` | `scenarios/forest_1km.yaml`, 00 §4, STATUS | 45 s and 19 s (B03). B03's measurement replaces the brief's 25 s floor on the take-off cycle, as the brief's apron paragraph allows |
| C. 1d | `06a684b` | `tools/twin_calibration.py` (hover sampling for the W2.1 agent), `eval_results/w33cal_20261116/` | — |
| D. Part 2, slot protocol (07 D81) | `80124f2` | `cdawn/autonomy/conveyor.py` (new), `tests/test_conveyor_protocol.py` (new) | One event log per drone (ENTRY, LEAVE, REFUTE, RESIZE); slots come from replaying it, and merging two logs is a union. Every drone **flies the chain as it stood `flood_s` ago**: steps start together once the news has flooded, and a live drone falsely declared lost refutes it before anyone moves. The tests use `flood_s` = `apron.takeoff_cycle_s` |

### 2. Gate items

| Gate item | Result | Evidence |
|---|---|---|
| 1b: 0 → 5 m/s reaches 90 % in 2.25–3.0 s | **pass**: 2.60 s (tool); the twin's own integrator is inside the window, and nothing moves inside the dead time | `tests/test_twin_calibration.py` |
| 1b: agents stop where the twin stops; head-on at the cruise cap keeps `R_SAFE` | **pass** (twin-side only; separation is proven only in `uavsim`) | same |
| 1b: scenario values are the tool's fit | **pass** (new test) | same; `eval_results/w33cal_20261116/calibration_fit.json` |
| 1c amended: the W2.1 agent lands in 55–65 s on the calibrated twin | **fail: 47.0 s** on seeds 1–6 (measured 57.2, 60.7 s), 10–14 s short. Not tuned (one attempt) | `eval_results/w33cal_20261116/landing_check.json` and README there |
| 1c: today's agent, reported | 31.6 s (31.6–32.2 s at every dead time from 0 to 0.8 s) | same |
| `forest_1km` tests untouched and passing | **pass** on the new airframe values; no fallback values needed | `pytest -q` |
| 1d: calibration table | **written** | `eval_results/w33cal_20261116/calibration.md` |
| 1d: baseline batch on the calibrated twin, compared with w31 | **done** | `runs.jsonl`, `summary.md`, `compare_w31_metrics.md` in the same folder |
| Part 2 item 1 (`formation.py` property tests) | **pass**: 25 tests, untouched | `tests/test_formation.py` |
| Part 2 item 2 (protocol) | **pass at protocol level**: a loss at every slot (16 cases), a loss during a step, two at once, 30 % of beacons lost (5 seeds in the suite; 20 of 20 outside it), 300 s with no GCS (10 of 10 seeds outside the suite). **Flight not tested**: "no drone outside its slot" is checked against the slot each drone flies, not against positions | `tests/test_conveyor_protocol.py` |
| Part 2 items 3–6 | **not started** | — |
| `pytest -q`, `verify_all.py` | **pass** at every commit: 156, 156, 186, 186 tests | 06 §D rows of 2026-11-16 |

### 3. Calibration table (summary; the full table is `eval_results/w33cal_20261116/calibration.md`)

| Quantity | `uavsim` | Twin before B02 | Twin now |
|---|---|---|---|
| Decode per frame, 15 / 18 / 20 m | 0.930 / 0.921 / 0.832 (pooled) | 0.967 each | 0.938 / 0.921 / 0.813 |
| Decode per frame, 25 / 30 / 35 m | 0.086 / 0 / 0.049 | 0.967 / 0.967 / 0.400 | **0 / 0 / 0** (capped; conservative, Review finding 5) |
| Command dead time | the response starts 0.5–0.75 s late in every leg | 0 | 0.55 s (flat fit from 0.50 to 0.60 s) |
| 0 → 5 m/s, time to 90 % | 2.25–3.0 s | under 1 s | 2.60 s |
| Vertical acceleration limit | **not measured** | 6.0 m/s² | 4.5 m/s² (2 × a_max; **not calibrated**, Review finding 4) |
| Lone landing, W2.1 agent | 57.2, 60.7 s | 22–25 s | **47.0 s** |
| Hover over the pad, W2.1 agent: mean / rms / within 1 m | 1.55–1.60 m / 1.77–1.80 m / 24–31 % | — | 1.50 m / 1.66 m / 24 % |
| … the stall before the hand-off | 33.0–33.8 s | — | **20.0 s** (the residual) |
| Cruise cap at `R_COMM` 50, `R_SAFE` 20 | — | 9.49 m/s | 7.07 m/s |

### 4. The 1d baseline against w31 (per range, all five profiles pooled, 25 runs each)

| `R_COMM` | Batch | Worst pair | Separation violations (runs with any) | Collisions / flat / fence / overtime | Longest sortie | Finds, baseline profile | Connectivity, baseline profile |
|---|---|---|---|---|---|---|---|
| 100 | w31 | 13.71 m | 1 (1) | 0 / 0 / 0 / 0 | 1155.0 s | 10.0 ± 0.0 | 44.7 ± 5.2 % |
| 100 | **w33cal** | **4.71 m** | **575 (21)** | 0 / 0 / 0 / 0 | 1147.2 s | 9.0 ± 1.2 | 43.4 ± 9.7 % |
| 50 | w31 | 15.86 m | 5 (5) | 0 / 0 / 0 / 0 | 1131.8 s | 10.0 ± 0.0 | 20.8 ± 5.9 % |
| 50 | **w33cal** | **10.86 m** | **38 (13)** | 0 / 0 / 0 / 0 | 1108.8 s | 9.8 ± 0.4 | 17.2 ± 3.9 % |

As the brief expected, the old planner breaks `R_SAFE` on an honest twin. It is worst at `R_COMM`
100, where the cruise cap is `v_max` and avoidance acts 0.55 s late. Per-profile numbers:
`compare_w31_metrics.md`.

### 5. Not verified, surprises, outside the brief

- **Nothing here ran in the organisers' simulator.** D79 (the approach) and D80 (the hand-off
  budget) change how today's agent lands and budgets, in shared code, and need a `uavsim` flight
  before they are trusted (CLAUDE.md §3.1). In `uavsim` the agents now read `vehicle.response_delay_s`
  and `vehicle.landing` from the scenario. The runner still builds `SafetyConfig` positionally (Review
  finding 3, owned by B03), so its geofence look-ahead has neither the lag nor the dead time.
- **The 1c residual is in the stall, not in the shape of the hover.** The W2.1 agent's oscillation
  over the pad now has the measured size, but it reaches the 1 m radius sooner (after 20 s against
  33 s). The landing time is steep in the dead time (0.70 s would give 55.0 s), so a few tenths of a
  second of extra loop latency in the four-drone W2.1 run (real-time factor 0.33–0.62) would explain
  it. Not checked; the runner's setpoint and pose stamps in `events.jsonl` would show it.
- **Separation in the baseline is worse at `R_COMM` 100 than at 50**, the reverse of what the
  cruise cap alone suggests: at 100 the cap is `v_max`, 10 m/s.
- `tools/compare_batches.py --by-world` prints an empty table for w31 against w33cal (not
  investigated); `tools/compare_metrics.py` crashes on Windows unless `PYTHONIOENCODING=utf-8`.
- The protocol's beacons carry the whole event log (about 40 events in a 40-minute mission). Its
  size against `comms.packet_bytes.telemetry` is not checked (B04's radio model).
- **What is left of Part 2**, in the order I would take it:
  1. the agent's conveyor branch: fly `slot_state` for the slot the book gives, the two-phase step,
     exit, and entry from the apron with the property test the head start asks for;
  2. GCS mode selection and launch grants;
  3. `Beacon` slot and log fields;
  4. `relay.feasibility` from `formation.design`;
  5. the metrics `safety_interventions`, `all_home`, `emergency_response_s`, and planned against
     unplanned steps;
  6. the replay-hash check that `policy.mode: frontier` is unchanged;
  7. then the gate batch (seeds 1–10, six profiles, `R_COMM` 50, 75 and 100).

## Review, second session

Reviewer session, 2026-11-16 21:50–23:00 IST, development Mac (macOS arm64, `.venv`), on the five
commits `e71494e` … `1fdb6b2`. Evidence: `eval_results/b02_review2_20261116/`.

**Verdict: accepted with follow-ups. Part 1 (W3.2b) is closed; the brief stays open for Part 2.**

- **1b: accepted.** The dead time is in the twin and in the agents' stop, cruise cap and approach.
- **1c: missed, closed** (07 D84). 47.0 s against 55–65 s, reproduced here. No third attempt: D78
  allowed one, the W2.1 agent is no longer flown, and no landing time is taken from the twin (D72).
- **1d: accepted.** The table recomputes from `runs.jsonl`. Its explanation of the breaches is
  corrected in finding 1.
- **D79 and D80: accepted** as twin results. Not flown in the organisers' simulator.
- **D81 (slot protocol): accepted as a start; gate item 2 is not passed yet** (finding 2).
- `tests/test_sortie_cap.py` has no diff: the worker's statement that no test was weakened holds.

### What was re-run

| Check | Result |
|---|---|
| `python tools/verify_all.py` | pass: 187 tests (186 on the worker's machine + one of B03's), audits, ledger, upstream |
| 1d table from `eval_results/w33cal_20261116/runs.jsonl` | identical: worst pair 4.71 m and 10.86 m; breaches 575 in 21 runs and 38 in 13 runs; no other hard-constraint event. (The spread of finds at `R_COMM` 100 is 1.1 as a population figure, 1.2 as the worker's sample figure) |
| `python tools/twin_calibration.py --landing` | identical: W2.1 agent 47.0 s on six seeds, today's agent 31.6 s, the same seven sensitivity rows |
| The fit | `test_dead_time_is_the_one_record_fit` re-fits W1.2 here and the scenario values equal it |
| One run of the 1d batch re-flown with logs (seed 4, baseline, `R_COMM` 100) | identical to its `runs.jsonl` row (97 breaches, 10.27 m); see finding 1 |
| The approach with a dead time the agents do not know (`approach_margin.py`) | finding 3 |
| The slot protocol checked at every tick (`protocol_every_tick.py`) | finding 2 |

### Finding 1: most of the baseline's breaches are one livelock, and it is not the one `uavsim` showed

The Result puts the 575 breaches at `R_COMM` 100 down to avoidance acting 0.55 s late. In the
re-flown run **all 97 breaches are pairs of drones in CONFIRM on the same task**
(`breach_pairs.txt`): five drones were sent to `confirm:C15_329` over 1 500 s, two at a time flew at
it from opposite sides, came within 13.1 m, backed off to 43 m and came again every 10.4 s. One
drone spent 804 s in that state and another 611 s.

- Seeds 4 and 1 hold 547 of the 575 breaches. I checked the mechanism in one run of seed 4 only.
- The other 28 breaches are spread over the remaining runs, and 21 of 25 runs have at least one,
  so late avoidance is real too. The pairwise avoidance (`SafetyLayer._conflict`, `_avoid`) was not
  changed: it still predicts as if a command acted at once. Only the cruise cap and the geofence
  look-ahead know the dead time.
- The commit message says the planner breaks `R_SAFE` "as the organisers' simulator did". The
  breach there (9.3 m, W2.1) was a head-on crossing during two layer changes. This one is two
  drones given one point to fly to. Do not cite the baseline as a reproduction of W2.1.

The conveyor has no confirm flight, so it is not affected. **Frontier searchers are**: they are
planned for the uncovered width at `R_COMM` 50 (00 §8 row 15) and they are fallback (b) of the kill
criterion. Follow-up 2 below.

### Finding 2: with lost beacons two drones fly the same slot for seconds at a time

The suite checks the chain half a period after a step. Checked at every tick instead (same harness,
one drone killed at the middle slot, 20 seeds per loss rate):

| Beacons lost | End-of-run check | Runs with two drones flying one slot | Seconds per run | Longest stretch |
|---|---|---|---|---|
| 0 % (3 cases) | pass | 0 | 0 | 0 |
| 30 % (the gate's level) | pass, 20 of 20 | **20 of 20** | 2–11 | **5 s** |
| 50 % (beyond the gate) | **fails in 6 of 20** | 14 of the 14 that pass | 26–65 | 9 s |

- At 30 % it happens at the far end (slots 9–16). Likely cause, not isolated: news travels one slot
  per beacon, so 16 slots at 1 Hz with 30 % lost take about 23 s on average, and `flood_s` is 19 s
  (it is `apron.takeoff_cycle_s`, a value that happens to be near, not one derived from the chain).
  A drone that has heard moves into the slot of one that has not.
- It matters because the analyser's closest pair during a step is 26.8 m at `R_COMM` 50 against
  `R_SAFE` 20 (`conveyor_estimate_45_19.txt`), and that figure assumes every drone steps together.
  One second of a drone stepping alone at the 7.07 m/s cruise cap uses the whole margin.
- The harness already counts these (`Harness.clashes`, 6–26 per run at 30 %) and never asserts it.
- `SlotBook._replay` lines 180–181 cannot run (the loop above leaves no more than `n` entries).

### Finding 3: the new approach (D79) tolerates about twice the dead time it plans with

`stop_speed` is the exact inverse of `stopping_distance` in both branches (checked by hand at the
boundary `d = a τ (τ + delay)`). Near the target it is a proportional approach with gain
`1 / (τ + delay)`, so it depends on the dead time being right. Agents planning with 0.55 s, the
twin's airframe given more (`approach_margin.txt`, lone landing, today's agent):

| Airframe dead time (s) | 0.55 | 0.70 | 0.80 | 0.90 | 1.00 | 1.20 | 1.50 |
|---|---|---|---|---|---|---|---|
| Landing (s) | 31.6 | 32.8 | 32.4 | 33.6 | 35.8 | 40.6 | **never (600 s limit)** |

The worker suspects a few tenths of a second of extra latency in the four-drone W2.1 run. That is
inside the margin. Nobody has measured the dead time with 16–23 drones at a real-time factor of
0.3–0.45. Follow-up 4.

### Other findings

| # | Finding | Goes to |
|---|---|---|
| 4 | `cdawn/backends/uavsim/runner.py:244` still builds `SafetyConfig` by position (first Review, finding 3). It now leaves out two fields: in the organisers' simulator the geofence look-ahead has neither the lag nor the 0.55 s dead time, about 4 m short at 7 m/s (estimate) | B03, before its next flight of our agents |
| 5 | `tools/compare_batches.py` is not broken: it takes `name=path` arguments, and CLAUDE.md §5 showed bare paths. **Fixed by the reviewer** (CLAUDE.md §5). The committed `compare_w31.md` is an empty table; the real one is `eval_results/b02_review2_20261116/compare_w31_by_world.md` | done |
| 6 | `tools/twin_calibration.py --landing` returns before `--json` is written, so one call cannot do both | B02 worker, when next in the file; not urgent |
| 7 | D80 adds the hand-off (9.85 s) to the agents' landing reserve, landing slot and loss deadline. B03's 45 s apron budget already runs to disarm, so the conveyor's period must not add the hand-off a second time | B02 Part 2 worker, when the agent's conveyor branch is written |
| 8 | The 1d batch's provenance reads `1ff73b7-dirty`. The only uncommitted change at the time was `tools/twin_calibration.py` (commit `06a684b`), so the flown code is `1ff73b7`. My re-flight at the committed code gives the same row | none |
| 9 | Carried from the first Review: the vertical acceleration limit is not calibrated; the decode cap reads 0 at 25 m and above | recorded in `calibration.md` |

### Follow-ups

| # | What | Who | When |
|---|---|---|---|
| 1 | **Gate item 2 gains an assertion at every tick (07 D85):** at 30 % beacon loss no two drones fly the same slot at any tick, and `Harness.clashes` is asserted zero. How is the worker's choice. Two candidates: derive `flood_s` from the number of slots, the beacon interval and the loss rate (about 33 s for 16 slots at 30 %, estimate, which lengthens every repair); or a drone moves outward only once its outer neighbour's beacon shows it has the event | B02 Part 2 worker | **before** the agent's conveyor branch |
| 2 | **A confirm task has one holder at a time (07 D86)**, or frontier searchers in the RGB world skip the confirm flight as the conveyor does. Re-fly seed 4 and seed 1 at `R_COMM` 100 afterwards and report the breaches left | B02 Part 2 worker | before any batch with frontier searchers, and before fallback (b) is applied |
| 3 | If the gate batch's zero-breach item fails with the structure alone: give the pairwise avoidance the dead time (predict from where the drone will be when the command acts) | B02 Part 2 worker | only if needed |
| 4 | Measure the command dead time under load from the scale-test logs (command to first response, per fleet size). Above 1.0 s at the fleet we will fly, `vehicle.response_delay_s` must rise | B03 | with step 1's table |
| 5 | Finding 4 (`SafetyConfig.from_scenario(sc)` in the runner) | B03 | before its next flight of our agents |
| 6 | D79 and D80 fly in the organisers' simulator at the first flight of our agents after this commit; report the landing times against B03's 34.25–37.0 s | B03 or B05, whichever flies first | — |

### Not reviewed

- `cdawn/autonomy/formation.py` (the head start, 719 lines) has still not been read line by line.
  Its 25 property tests pass and the analyser's output matches the Result. The Part 2 review owes it.
- Nothing ran in the organisers' simulator.
- The worker's explanation of the 1c residual (extra loop latency in W2.1) was not checked.
- Finding 1's mechanism was checked in one run of the fifty.

---

## Result, third session

Worker session, 2026-11-16 from 22:39 IST, Windows 11 x86-64, `.venv`, on `main` at `49e2077`
("docs: review B02's second session"). Asked for: follow-up 1 (07 D85), follow-up 2 (07 D86), then
the rest of Part 2 to the gate batch. **Status: stopped at follow-up 1.** Three designs failed the
every-tick gate in different ways; CLAUDE.md §4 asks for an ideation pass before a fourth. No
project code changed. The kill criterion still falls on 2026-11-19.

### 1. What changed

| Step | Commit | Files |
|---|---|---|
| Follow-up 1 attempts, as evidence | this Result's commit | `eval_results/b02_worker3_20261116/` (three attempts and a README), 06 §D, 07 D87, STATUS |
| Follow-up 2 (D86), the remaining Part 2 list | — | not started |

`cdawn/autonomy/conveyor.py` and `tests/test_conveyor_protocol.py` are as in `80124f2`. Nothing
here meets the gate, and the gate is a hard constraint (`R_SAFE`), so nothing was committed in a
weakened form.

### 2. Gate items

| Gate item | Result | Evidence |
|---|---|---|
| Follow-up 1: at 30 % loss no two drones in one slot at any tick, `Harness.clashes` zero | **fail** with all three designs. Best: derived `flood_s` (48 s), **29 of 30 cases** | `eval_results/b02_worker3_20261116/README.md` |
| The committed suite (D81; checked half a period after a step) | still passes | `pytest -q` |
| Follow-up 2, Part 2 items 3–6 | not started | — |

### 3. The three designs

| Design | Result | What breaks it |
|---|---|---|
| Caterpillar on the chain coordinate: keep `R_SAFE + buffer` from the drone ahead, radio range to the member behind, distances along `formation.slot_point` | Fill and rotation right with no loss; losses at slots 1, 7, 8 fail | Losing the gate drone partitions the line (the slot-2 drone is 73.5 m from the mast). Two logs that disagree about membership put a pair at 22.42 m. A discrete hand-over (move in when the holder says it left) deadlocks at the apron: the drone waiting there cannot hear the gate drone once it is at slot 2 |
| D81 with `flood_s` derived from the chain: the time news crosses `n_slots + 2` hops at a 30 % design loss, except with probability 1e-6 (48 s at 30 %, 18 s at 0 %, 76 s at 50 %) | 29 of 30 | One 30 % seed: a lost drone's radio gap (its neighbours are two hops apart until the inner side shifts) stops the next ENTRY crossing, so the two sides apply it at different times |
| The same, with events made during a gap delayed until it has closed | 24 of 30 | The rule assumes both sides of a gap know the same LEAVEs; with two adjacent losses each side knows only its own |

### 4. For the reviewer

- The useful result is the derived `flood_s`. It removes the far-end clashes the review found, and
  the one remaining failure has a single, identified cause: the gap a lost drone leaves.
- The design I would try next: on a LEAVE, the two drones either side of the gap close it at once,
  toward each other within radio range, instead of waiting `flood_s` for the step. Steps stay on
  the clock and nothing else changes. That fixes the one failure of the derived-`flood_s` design.
  Two adjacent losses are still open. This should go through `cdawn-ideate` first, as CLAUDE.md §4
  asks; I did not run that pass.
- A derived `flood_s` of 48 s lengthens every repair. Gate item 5 (recovery ≤ 15 s at `R_COMM` 100,
  ≤ 30 s at 50) may then be out of reach for a design that waits on the clock. The gap-closing move
  above would help there too (estimate).
- Since Part 2 cannot fly before follow-up 1 holds (D85: "before the agent's conveyor branch"), the
  kill criterion of 2026-11-19 is now close. Fallbacks of 00 §4 apply if item 4 is not met at
  `R_COMM` 100 by then.

---

## Review, third session

Reviewer session, 2026-11-17, development Mac (macOS arm64, `.venv`), on `c864b92`. Evidence:
`eval_results/b02_review3_20261117/`.

**Verdict: stopping was right, and the worker's numbers are real. The gate it was chasing (07 D85)
was the wrong gate and is replaced (07 D88). The repair rule of this brief and of 00 §4 is
withdrawn for redesign (07 D89). Part 2 goes on with "Next task, fourth session" below.**

### What was re-run

| Check | Result |
|---|---|
| Attempt 2b, reproduced as the worker's README says | **6 failed, 24 passed**: the count and the six cases the worker reported |
| The second review's every-tick count on the committed protocol | identical, line for line |
| `tests/test_conveyor_protocol.py`, `tests/test_formation.py` as committed | 55 passed |
| Attempts 1 and 2a | not re-run (no harness kept for 1; the saved files are 2b). Unverified |

### Finding 1: D85 asked every drone to agree, and here that cannot be guaranteed

- **Every loss cuts the line in two.** Slots are 0.8 × `R_COMM` apart, so the two neighbours of a
  lost drone are 1.6 × `R_COMM` apart (80 m at `R_COMM` 50; the analyser's longest hop is 40.0 m).
  News cannot cross until the gap closes, and in D81 the gap closes only when the news has
  crossed. The worker's 2a and 2b failures are both this.
- **30 % is not a bound.** The evaluators' bit-error slider runs from 0 to 1 `[S25]`. By the
  repository's own formula (03 S44) a 64-byte beacon is lost 5 % of the time at 1e-4, 40 % at 1e-3
  and 99 % at 1e-2. A design that keeps drones apart only if news arrives within some time fails
  somewhere on that slider, whatever the time.
- **It contradicts gate item 5.** The wait that passed 29 of 30 cases is 48 s; item 5 asks for
  recovery within 15 s and 30 s.
- **The harness has no positions.** A drone's "position" there is its slot number. Three sessions
  worked on a stand-in for separation; `R_SAFE` is a distance.
- D85 was added by the second review and was never shown to be achievable. The worker could not
  question it: this brief and CLAUDE.md said only "do not weaken a gate". Both now say what to do
  when a gate looks wrong (CLAUDE.md §8, 07 D90).
- The D81 beacon carries the whole event log. With about 40 events on board a beacon grows from 64
  bytes to roughly 600 (estimate, 14 bytes an event), which turns 5 % loss at 1e-4 into about 39 %.

### Finding 2: "repair at once on silence" is unsafe as written, whatever the protocol

No attempt so far has dealt with this. A neighbour that hears nothing cannot tell a drone that is
**gone** from one that is **flying with its radio off or jammed** (the control panel has a
radio-off switch and interference zones; "communication outages" are a stated disturbance
`[S58]`). The second kind still holds its slot. So does a live drone whose beacons were simply
lost: with independent losses a live neighbour is silent for a whole 5 s timeout with probability
0.24 % at 30 % loss, 7.8 % at 60 % and 33 % at 80 % (arithmetic). "Every drone inboard of the gap
moves one slot outward" then flies a drone into an occupied slot. This needs a design, not a
patch: step 4 below.

### What replaces it

**Three rules for anything on the conveyor (07 D88).**
1. **Scheduled moves come from the clock.** A drone's slot is `1 + the number of step times since
   its own entry`. Normal rotation needs no message, so it cannot be upset by a lost one.
2. **A message may always make a drone hold or slow.** Hearing a drone closer than
   `R_SAFE + buffer` ahead on the chain is a reason to wait.
3. **A message, or a silence, may make a drone move off its schedule only if the move is safe when
   the message is wrong or the silent drone is still there.** Agreement on slot numbers is needed
   only in the end, never at every instant.

With these and no repair at all, a hole left by a lost drone rides outward one slot per step and
leaves at the far end; the line outboard of it is cut off until then (up to 16 × 66 s, about
17 min, at `R_COMM` 50: estimate). That is safe at every loss rate and poor for recovery. It is
the floor a repair design has to beat.

**Gate item 2 is now (replaces the text under "Gate, Part 2" item 2 and 07 D85):**
- The protocol harness carries **positions in metres** along the chain (`formation.slot_point`;
  height as well for a drone that is leaving).
- **At every tick the closest pair of flying drones is at least `R_SAFE + policy.separation_buffer_m`
  apart.** Cases: filling the chain, three rotations, a drone lost at each slot, one lost during a
  step, two lost at once (adjacent, and apart), **one drone flying with its radio off**, 300 s
  with no GCS. Each at beacon loss **0 %, 30 %, 60 % and 100 %**, at least five seeds per lossy
  case.
- After the chain has settled, at 0 % and 30 %: no slot holds two drones.
- Whether and how fast a hole is refilled is **reported** per case and loss rate, not asserted
  here. Gate item 5 keeps its targets; a miss is written down as a miss (it is not part of the
  kill criterion, which is item 4). Estimate: 15 s at `R_COMM` 100 leaves no room for any wait,
  since the 5 s timeout plus 80 m at `vehicle.v_max_mps` is already about 14 s.

The "Slots and steps" bullets "Repair step" and "Catch-up", and the sentence "Two drones must
never hold the same slot: resolve a clash by sysid", are superseded by the three rules above.

## Next task, fourth session (worker)

One commit per step, each with its tests passing. Record as you go (CLAUDE.md §2.5).

1. **Positions and the new gate in the harness; no protocol change.** Run the committed protocol
   (D81) against the new gate item 2 and put the scores in the Result. This is the baseline.
2. **Clock slots, no repair** (`cdawn/autonomy/conveyor.py`): rule 1 above. A fixed-size beacon:
   sysid, position, entry step, and whatever step 4 later needs; no event log. Two pad drones must
   never launch on the same step, also when they cannot hear each other or the GCS: say how.
   Gate item 2 passes in every case at all four loss rates.
3. **Fly it in the twin** (items 1 to 6 of "Result, second session" §5, on clock slots): the
   agent's conveyor branch, the two-phase step, exit, entry from the apron with the two property
   tests the head start asks for, launch grants, the metrics, and `policy.mode: frontier` replaying
   bit for bit. Then two runs with logs at `R_COMM` 100, seed 1: profile `baseline` and profile
   `fail1`. Report for each: connectivity, reports inside 10 s, appearance → detection, closest
   pair, longest sortie, safety interventions, every drone home, and for `fail1` the recovery time
   with no repair. These are the first numbers the kill criterion can be judged on.
4. **Repair, by ideation.** Do the `cdawn-ideate` pass yourself, in this session; this brief is the
   permission CLAUDE.md §4 asks for. Options go into 08 §7 as `I#`. Include at least: (i) no local
   repair, the hole rides out (the floor); (ii) the inboard neighbour enters only after a silence
   long enough for the loss it measures on its other neighbour (state the probability of entering
   an occupied slot and keep it below a stated bound), together with a drone that cannot hear or is
   not acknowledged leaving its slot on a shorter timer, without a blind climb into return traffic;
   (iii) the GCS orders the repair when it can name the lost drone, and only drones it can reach
   act. Already rejected: waiting for news to flood (07 D87); "move only into space heard to be
   clear" (it never triggers: the next live drone beyond a gap is out of range). Build the chosen
   one in the harness to gate item 2, then in the agent; re-fly `fail1` and report recovery
   against the floor of step 3.
5. **One holder per confirm task** (07 D86): before any batch with frontier searchers. Unchanged.

Then write "Result, fourth session" and stop for review. The gate batch (item 4) starts after that
review. If the session ends early, stop at the end of a step and write the Result there.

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
case say so with evidence: that is not weakening a gate, it is what this review should have been
told two sessions earlier.

**When you stop:** commit protocol code only if it passes gate item 2. Otherwise keep the attempts
under `eval_results/`, commit no protocol code, and report the best score and what breaks it.

**Open, do not solve silently:** a live change of `R_COMM`, `R_SAFE` or `T_MAX_BATTERY` changes the
slot spacing, and two drones flying different spacings is the same agreement problem again.
Steps 1 to 3 run with fixed parameters. Propose how a change takes effect (for example at a stated
future step time) in step 4's ideation, or leave it for the Part 2 review; say which.
