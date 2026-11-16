# B02 · Calibrate the twin to the organisers' simulator, then build the conveyor line

Status: **open** · written 2026-11-16 by the reviewer (review [R01](R01_review_20261116.md)) ·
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

1. **Unit tests on `formation.py`** (property style, many random times and parameters):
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

## Head start left by the reviewer (2026-11-16, unfinished: check it before relying on it)

`cdawn/autonomy/formation.py` (geometry and sizing as pure functions), `tools/conveyor_estimate.py`
(prints what it derives) and a provisional `apron` block in `scenarios/forest_1km.yaml` are
committed. **Nothing imports the module yet and it has no tests.** It differs from the text above
in two ways, both deliberate: slot 1 is a fixed **gate relay** one hop from the GCS and clear of
every pad (a relay any closer is inside `R_SAFE + buffer` of a drone taking off), and the rest of
the link chain is a **folding arm** with a constant hop length and one elbow, because the distance
from the gate to the line changes by a factor of about 2.4 over a sweep and evenly spaced relays
would come closer than `R_SAFE + buffer`. `design` checks every pair of slots over a whole sweep.

Known defects and first findings (run `python tools/conveyor_estimate.py --fleet 24`):
1. **At `R_COMM` 100 it reports "the arm cannot fold short enough".** With an odd number of arm
   hops the elbow splits the arm unevenly and the shortest reach is one hop, longer than the
   closest approach. Fix: when the arm cannot fold, add one hop (one more relay, shorter hops) or
   choose the elbow so the shortest reach is below the closest approach; re-check pairs.
2. **The apron, not the fleet, limits the line with the provisional values** (60 s landing, 25 s
   take-off): 12 slots at most, so 44 % of the width at `R_COMM` 50 and 75 % at 75. With 35 s and
   20 s the full width is held at `R_COMM` 50 with 19 slots and a fleet of 23, and at 75 with 15
   slots and 19. So the landing time measured in B03 step 2 decides whether the full line exists:
   **a landing of about 35 s or a take-off overlapping a landing on far-apart pads is required**,
   and the analyser does not yet model that overlap.
3. At `T_MAX_BATTERY` 15 min the apron limit leaves 8 slots: the same lever.
4. A full line needs 13 search slots at `R_COMM` 50 and 10 at 75–100 here, one more than
   `tools/sweep_line_estimate.py`, because this applies `policy.lane_overlap`.
5. Not done: property tests (gate item 1), the emergency offset beyond the `offset_m` hook, use of
   the real manifest's pad positions in the tool (it builds the twin's).

## Report back

Under `## Result` at the bottom of this file, then set Status to **done, awaiting review** (or
**stopped**, with why):
1. Per part: what changed (files), the design chosen where the brief left a choice, commit hashes.
2. Per gate item: pass or fail with the evidence path.
3. The calibration table (Part 1) and the comparison against the Part 1 baseline (Part 2), per
   range: finds, appearance → detection, connectivity, reports inside 10 s, recovery, separation,
   longest sortie, safety interventions, fleet used.
4. What you could not verify, what surprised you, and anything outside the brief you noticed.
