# 01 · The solution — what we are building

Status: **v2 · 2026-11-15** (plan v1 2026-11-08, amended as built) · Owner: Team Hackatoons · Facts cited
as `[S#]` refer to [03_SOURCE_OF_TRUTH.md](03_SOURCE_OF_TRUTH.md).

**How to read this file.** §1–§6b describe the design and are **built** in the twin unless marked
otherwise. §8 is the module map as it exists in the repository. §9 lists what is **planned** and
not built, with its package in [05](05_PLAN.md). §10 is history (there is no §7). The strategy that orders the work is
[00](00_STRATEGY.md). Since 2026-11-15 the organisers' 500 m world is the primary target and the
1 km world, hill terrain and thermal/LiDAR sensing are frozen (00 §6): where this file describes
them, it describes what exists, not where effort goes.

---

## 1. The problem in one paragraph

A ground control station (GCS) sits west of a forest. Ten sites (two each of survivor, wreckage,
tent, supply crate, signal fire) are hidden in it. Only 1–3 exist at t = 0; the rest appear at
random times, and the last always appears at exactly 30 min of sim time `[S12]`. Drones have a
**20-minute** endurance `[S20]`, a **comms range of at most 100 m** (the evaluators' parameter file
currently says 50 m and they will change it) `[S21][S22]`, a recommended 10 m/s top speed `[S23]`, and
must keep **20 m separation** `[S22]`. Every detection must reach the GCS, with its image, **within
10 s** `[S24]`. The evaluators will switch drones off, push the bit-error rate anywhere from 0 to 1,
and change parameters during the run `[S25][S26]`. Score = how many sites are found, how fast after
they appear, how reliably they are reported, and how resiliently the swarm behaves `[S27][S30]`.

## 2. The five facts that drive the design

| # | Fact | Consequence |
|---|---|---|
| D1 | The mission (≥ 30 min) outlasts the battery (20 min) `[S12][S20]` | No single sortie can see the last site. **Battery rotation with hot-swap** is mandatory, not optional. |
| D2 | Comms range ≤ 100 m (50 m in the parameter file) while the far forest corner is ~600 m (500 m world) or ~1.2 km (1 km world) from the GCS `[S3][S21][S22]` | Pure store-and-forward cannot meet the 10 s rule. A **relay backbone** is required, and the fleet cannot cover everything at once. |
| D3 | Sites keep appearing until 30 min, uniformly at random over the area `[S12][S14]` | "Searched and empty" decays over time. The belief map needs a **birth term**, and the search never really ends. |
| D4 | Pointing error dominates geolocation error (teammate manual §1 fact 4) and sites under canopy are invisible to RGB `[S16][S40]` | Use multi-sensor, occlusion-aware detection: RGB/ArUco in the open, thermal and LiDAR for under-canopy cues. |
| D5 | Evaluators run *our* Docker on *their* machine with *their* parameters `[S26][S31]` | Nothing environment-specific may be a literal. Everything comes from the manifest, `params.yaml` or our scenario file ([04](04_NO_HARDCODE_CONTRACT.md)). |

## 3. Two worlds, one autonomy stack

The organisers' scored world is **500 m × 500 m** with flat ground and two tree species
`[S1][S2][S29]`; it is the primary target. The team also built a **1 km × 1 km** forest with varied
tree heights and terrain relief (frozen, 00 §6). One autonomy stack is meant to run against two
backends. **Only the left one exists today**; the right one is specified in
[10](10_UAVSIM_BACKEND.md):

```
                    ┌───────────────────────── cdawn.autonomy ─────────────────────────┐
 manifest.json ───▶ │ config ─▶ belief map ─▶ tasking market ─▶ relay spine ─▶ safety  │ ─▶ setpoints
 params.yaml   ───▶ │   ▲            ▲              ▲                ▲            veto  │
 scenario.yaml ───▶ │ sensors fuse ──┘   energy & rotation ──┘   comms router ──┘       │
                    └───────────────▲───────────────────────────────────▲───────────────┘
                                    │ observations only (never truth)    │ commands
            ┌───────────────────────┴───────────┐          ┌────────────┴──────────────────┐
            │  TwinBackend  (this repo)          │    or    │  UavsimBackend (Linux/Docker)  │
            │  1 km or 500 m procedural forest   │          │  MAVLink + ROS 2 camera,       │
            │  physics-based sensor, comms and   │          │  organisers' Gazebo world      │
            │  energy models, fault injection    │          │  (wired in Phase 6)            │
            └────────────────────────────────────┘          └────────────────────────────────┘
```

- **Scenario presets** (`scenarios/*.yaml`): `forest_1km` (default, the user's request) and
  `uavsim_forest_500` (mirrors the organisers' world fact by fact from `[S1]–[S16]`).
- **The fair-play boundary is structural.** Only `cdawn/twin/` holds ground truth. The autonomy
  package receives the observation types of `cdawn/autonomy/observations.py` and returns
  `SafeSetpoint`s; the loop that connects them is `cdawn/twin/sim.py::Simulation.step` (there is no
  separate `Backend` class yet; 10 §3 describes the seam). A test fails the build if
  `cdawn/autonomy` imports anything from `cdawn/twin` `[S17]`.

## 4. The models we compose (our own model, built from published parts)

Each model has a stated origin. "Ours" means the composition or the rule is our design.

### M1 · Procedural forest twin (`cdawn/twin/world.py`)
- **Terrain:** fractal (fBm) relief with an optional ridged component (`world.terrain.ridge_weight`)
  that gives ridgelines and valley floors. Every value comes from the scenario: `forest_1km` is hill
  country (80 m peak to trough, mean slope ≈ 15 %, 07 D20); `uavsim_forest_500` has 0 m, matching the
  flat ground in `[S1]`. The GCS apron is flattened to pad level.
- **Trees:** species mix from the scenario. Heights are drawn from a **per-species Weibull**
  distribution, the standard stand-structure model `[S41]`. Crown radius and crown depth follow
  allometry from height. Clearings come from a low-frequency noise mask. Result: no two canopies at
  equal height, emergent tall trees, open glades.
- **Sites:** 10 sites, 5 types × 2, marker id `i` → type `types[i % 5]` `[S14]`. Minimum 15 m
  separation, 5 m edge margin `[S14]`. Appearance: 1–3 at t = 0, the rest uniform in the window, and
  the last at the window end `[S12]`. The window comes from the scenario (default mirrors `[S12]`).
  `under_canopy_fraction` is set per scenario: **0 for the uavsim preset** (plates never under canopy
  `[S13]`) and >0 for `forest_1km`, so through-canopy sensing is actually exercised.

### M2 · Occlusion-aware sensor models (`cdawn/twin/sensors.py`, `cdawn/autonomy/sensing.py`)
Every look from drone **d** at ground point **g** is ray-traced through the crowns it crosses.
Transmittance follows Beer–Lambert, `τ = exp(−G·Ω·u·ℓ)`: G is the leaf projection (0.5 spherical),
Ω the clumping index, u the leaf area density and ℓ the chord length through each crown `[S40]`.
- **RGB / ArUco:** decode probability is a function of pixels per marker cell. It is calibrated
  against the organisers' measured altitude table `[S15]`, multiplied by τ, and degraded by ground
  speed (motion blur).
- **Thermal (survivors, signal fire):** a single-frame detection needs τ above a threshold.
  **Multi-view integration (airborne optical sectioning, AOS)** accumulates looks from different
  angles. Integrated visibility rises with views because occluders decorrelate across viewpoints
  while the target does not `[S42][S43]`. This is the honest answer to "see through the forest": not
  X-ray vision, but statistically integrating through the gaps, as the JKU field work did
  (38/42 people found) `[S42]`.
- **LiDAR:** (a) builds the **canopy height model (CHM)** the drone uses to pick a safe altitude.
  The drone never reads tree positions `[S17]`; it measures them. (b) Detects structural anomalies
  (wreckage, tent, crate) under canopy, with ground-return density scaled by gap fraction. Ground
  returns are related to gap fraction but not equal to it `[S40]`, and LiDAR has limited object-level
  penetration `[S43]`. So LiDAR **raises a candidate** and never confirms an identity by itself.
- **Confirmation rule (ours):** an identity (marker id) is confirmed only by RGB decode. Thermal and
  LiDAR candidates become *confirm jobs*: the drone descends through a LiDAR-verified gap column,
  or the site is reported as "type-only, unconfirmed id", marked honestly.
- **Which sensors exist (built 2026-11-16, W3.1, 07 D51):** the scenario's `fleet.sensors` goes into
  the manifest; the twin observes and the autonomy plans with only those. The 500 m world carries the
  RGB camera alone `[S8][S56]`, so there the thermal and LiDAR paths above are off and canopy heights
  come from the scenario prior `[S16]`.

### M3 · Time-aware belief map with a birth term (`cdawn/autonomy/maps.py`) — ours
State per cell: `p_present` (an unfound site is there now) and the global count of sites not yet
spawned, `n_future(t)`. Negative update: `p ← p·(1 − P_det(sensor, τ, altitude, speed))`, using the
**sensor-specific, occlusion-aware** likelihood from M2, not a constant. Birth update: each tick,
mass `n_future · h(t)·dt` is added uniformly over the area, where `h` is the appearance hazard
implied by the *published* timing rule `[S12]` (a public rule, not ground truth). The map therefore
"refills" searched ground at exactly the rate sites can appear. **Revisit value emerges from the
maths** instead of from a hand-tuned timer.

### M4 · Deadline-tethered market tasking (`cdawn/autonomy/market.py`) — ours
Each planning cycle every drone bids on tasks (sweep a region, confirm a candidate, relay a slot,
return):

`bid = E[new detections] / (time + λ·energy)`, gated by **affordability** (can it still get home?)
and by the **reachability tether** below. Clearing uses the Hungarian method for small fleets, with
a hysteresis margin against thrashing.

**The reachability tether (novel constraint):** a searcher may work up to
`R_COMM + v_max·(T_report − t_confirm − t_margin)` beyond the connected component, not merely within
`R_COMM`. Inside that band, a detection can still reach the GCS within 10 s by flying back into range.
This roughly halves the relays needed compared with "always connected", and it follows directly
from `[S24]`. Every constant in it comes from configuration.

### M5 · Comms model and router (`cdawn/comms/`)
- **Link existence:** `d ≤ R_COMM` (read from `params.yaml`, clamped to the organisers' ceiling
  `[S21][S22]`), with an air-to-air line of sight that terrain does not block.
- **Link quality:** log-distance path loss gives SNR, and SNR gives `BER_link` (BPSK/AWGN). The total
  is `BER = 1 − (1 − BER_link)(1 − BER_slider)` and the packet error rate is
  `PER = 1 − (1 − BER)^(8·L)` for an L-byte packet (standard uncoded relation; marked as an
  assumption in `[S44]`).
- **Routing:** shortest path by expected transmission count (ETX = 1/PDR), up to *k* link-layer
  retries, and **store-and-forward** queues with deadline tracking. GPS-synchronised timestamps make
  detection-to-GCS latency measurable `[S28]`.
- **Disturbances:** BER slider, per-link cut, radio-off per drone, GCS outage, RF interference zone.
  All are applied live from the control panel `[S25][S26]`.

### M6 · Elastic relay spine and role manager (`cdawn/autonomy/relay.py`) — ours
Relay slots come from an approximate Steiner tree connecting the GCS to the **anchors** of the
active work regions (MST, with each edge subdivided at `R_COMM·margin`). Drones are assigned to
slots by min-cost matching. The spine **grows and shrinks** as the frontier moves. Relays hover
above the canopy in a dedicated altitude band. **Hot-swap:** a replacement is launched so that it
arrives before the incumbent's energy trigger fires, so a slot never goes dark through planned
rotation. When the fleet cannot connect a region, the feasibility analyser **flags it** rather than
pretending, as the FAQ explicitly permits `[S32]`.

### M7 · Energy and rotation (`cdawn/autonomy/energy.py`)
Power versus speed uses the rotary-wing model of Zeng, Xu & Zhang (2019), eq. 64–66 `[S45]`: blade
profile, induced and parasite terms. It is scaled to the Iris (mass from `[S18]`) and **normalised so
that hover endurance equals `T_MAX_BATTERY`** `[S20][S22]`. The organisers fix endurance, so the model
only distributes that budget across flight regimes. The return trigger is
`E_remaining ≤ E_to_own_pad·k_safety + E_land`. Its target is the drone's own pad and **never RTL**
`[S6]`. `k_safety` can go down to the organisers' "no reserve required" `[S20]`, and it is
configurable and logged. If `T_MAX_BATTERY` changes mid-run (Q8), every plan re-solves `[S20]`.
**Built 2026-11-16 (W3.2, 07 D50):** the budgeted power `RotorPowerModel.power()` is floored at
hover, so the battery is a flight-time budget and no sortie outlasts `T_MAX_BATTERY`; a live drop
keeps the time already flown. The twin's judge log records each sortie and any `sortie_overtime`.

### M8 · Safety layer (`cdawn/autonomy/safety.py`)
Closest-point-of-approach prediction for every airborne pair, with a protection radius ≥ `R_SAFE`
from `params.yaml` `[S22]`. Deterministic vertical split (lower id goes lower). Altitude bands sit
above the **measured** CHM plus clearance. While the CHM is unknown, the drone uses a conservative
ceiling from the scenario's canopy prior. A geofence covers the area plus the apron corridor. Take-off
and landing are staggered. **Every setpoint passes through `SafetyLayer.filter`**, enforced by a
test.

### M9 · Fault detection and recovery (in `cdawn/autonomy/gcs.py` and `agent.py`; there is no `health.py`)
Heartbeat silence measured in **sim time**. Link-outage detection from routing (no path for longer
than X). A battery-fault detector compares actual drain with the model residual (CUSUM). Each
recovery action is logged with its detection time and recovery time, which feeds template §7 `[S30]`.

### M10 · Policy tuning, the honest meaning of "train the drones" (`cdawn/eval/tune.py`)
There is no real flight data to train a perception network on, and inventing it would break our
rule. What we *do* train: a parameter vector θ (altitude bands, tether margin, hysteresis, bid
weights, revisit weight, relay margin). It is optimised by the **cross-entropy method** over many
seeded twin layouts, with the template's priority-weighted score as the objective, and validated
on held-out seeds. The output `models/policy_theta.json` carries its seeds, its score distribution
and the code version. Detection models are *calibrated* to published numbers (`[S15][S42]`), not
trained.

### M11 · Operator console (Three.js, `web/`)
Modelled on the Stage 1 console (the user's screenshots), and cleaner:
- **3D scene** (`web/scene/`): the terrain mesh comes from the twin's height raster, with a ground
  texture derived from that raster (elevation, slope) and from the tree list (crown cover), contour
  lines at an interval chosen from the relief, a sun with a shadow map, and a sky. Every tree in the
  twin's list is drawn at its own position, height, crown radius and crown depth (the drawn crown
  envelope equals the simulated one; lobes and colour jitter are appearance only). Quadcopters carry
  role colours, a ground-track ring and a flight trail; comm links are coloured by PDR and end at
  the GCS mast, which stands at the manifest GCS pose and is as tall as the configured antenna.
  The belief map tints terrain and trees in the shader: blue where sensing has ruled site mass out
  (relative to what a never-searched cell holds now), red where it is raised. Sites are revealed
  only when detected (a "judge view" toggle shows truth, clearly labelled as such).
- **Nothing about the world is typed in `web/`.** Slider bounds, button magnitudes (wind gust,
  battery-fault factor), the report deadline, fleet limit and antenna height arrive in the server's
  `init` message from the scenario's `console:` and other blocks ([04](04_NO_HARDCODE_CONTRACT.md)).
- **Operator control:** select / + emergency / + interference / + UAV; fail any UAV; radio out;
  GCS outage; a BER slider 0–1 `[S25]`; an R_COMM slider (capped); an endurance change; battery fault;
  wind. Every action is timestamped into the log.
- **Panels:** swarm list (role, hops to GCS, altitude above ground, battery, task); communication &
  roles (relays flying/needed, PDR, latency p50/p95, connectivity, downtime, relay reallocations,
  recovery time, data waiting in store-and-forward); mission (found/total, time since appearance,
  priority score); mission log; situation report; KPI strip; camera modes (auto, chase, overhead,
  orbit).
- **Situation report:** a deterministic template by default. An optional LLM adapter (MetaMuse key,
  later, behind a config flag, off by default) may rephrase it but never invent numbers. Every
  number comes from the logged state.

### M12 · Evaluation harness (`cdawn/eval/`)
Batch runs over K seeds × disturbance scenarios. Paired comparison (same seeds), with mean ± std and
a paired test. Every template §10 metric is computed from our JSONL log only. Logs are keyed by code
version and scenario hash.

### M13 · Conveyor line on clock slots (`cdawn/autonomy/formation.py`, `conveyor.py`; 00 §4, 07 D92–D97)
**Built (twin), awaiting review.** `formation.py` says where every slot is at time t, where the entrant
waits (`entry_point`) and how long each part of a step takes (`step_timing`). `conveyor.py` says where
one drone must be at time t from the GPS clock and its own entry step alone (`Schedule.where`): no
message moves it. Launch turns come from a roster built from the manifest (step j belongs to one
drone), so no two drones launch on one step without anyone hearing anything. Selected by
`policy.mode: conveyor`; `frontier` stays the default and replays bit for bit. Checked by a protocol
harness in metres (`cdawn/eval/conveyor_harness.py`, `tools/conveyor_gate.py`) at 0–100 % beacon loss.
A take-off that runs late (the autopilot hands over after the planned `arm_to_air_s`, or its launch was held) flies the rest of its take-off on its own timeline (`Schedule.where_late`), and a pad drone holds its launch while a late take-off is near its pad (`Agent._conv_apron_held`; 07 D127). Built, twin.
**Planned, not built:** repair of a lost drone (08 I18, 07 D97), GCS launch grants, the analyser in
`relay.feasibility`, the end-of-mission unwinding, a faster fill (08 I19).

## 5. What is new, compared with a standard entry

1. **Deadline-tethered tasking:** the 10 s reporting rule is turned into a motion constraint, so
   fewer relays are needed than with an always-connected design.
2. **A birth-term belief map:** principled revisits for targets that appear over time.
3. **Occlusion-aware multi-sensor likelihoods:** Beer–Lambert ray tracing through a varied-height
   canopy, with AOS-style thermal integration and LiDAR structural cues, feeding one belief.
4. **An elastic relay spine with hot-swap rotation:** connectivity survives the planned 20-min
   battery cycle, not only unplanned failures.
5. **A feasibility analyser:** says, with numbers, when R_COMM × fleet × endurance cannot cover the
   area, which the organisers explicitly reward over silent failure `[S32]`.

## 6. Honest limits (also go into the report's Known Limitations)

- In the organisers' Gazebo/ArduPilot stack, one drone has flown with our MAVLink link, camera
  feed and ArUco decoder: it searched, found three markers and located them to 0.06–0.07 m, and
  landed on its own pad (2026-11-16, `eval_results/uavsim_w12_20261116/`, `uavsim_w14_20261116/`).
  Our agents, GCS and radio model have flown 4 drones there through `runner.py` (W2.1,
  `eval_results/uavsim_w21_20261116/`), and that run broke two hard constraints the twin did not
  show: separation 9.3 m and one sortie over `T_MAX_BATTERY`. `inject.py` is not written (05 W2).
- The energy model lets a cruising drone stay airborne past `T_MAX_BATTERY` (03 C10); fixed by the
  sortie cap (05 W3.2).
- In the 500 m preset the twin's drones still carry thermal and LiDAR, which the organisers' drone
  does not (05 W3.1).
- Sensor models are *calibrated* to published figures, not validated in the field by us.
- The twin's flight dynamics are kinematic with acceleration and turn-rate limits, not ArduCopter.
  Only the uavsim run proves real flight behaviour.
- ~~The organisers' standard log format has not been received~~ It was published as `uavsim/docs/LOGGING.md` `[S33][S71]`; every `uavsim` run writes it (`cdawn/eval/mission_log.py`, 07 D241; built 2026-11-24, not yet flown in `uavsim`).
  Our logs sit behind a swappable serialiser.

## 6b. As-built amendments (details and evidence in 07 §3, D9–D19)

- **Two search modes, chosen per sector by value per drone** (D16): *tethered* (inside the deadline
  reach of the relay spine; full credit) or *untethered* (store-and-forward; drone flies back into
  range to deliver; earns `scoring.late_credit`). At R_COMM 50 m with 8 drones the analyser marks
  whole-area tethered search infeasible, so the swarm runs a frontier + data-mule mix; at 100 m the
  spine engages.
- **Apron as a single-access resource** (D9, D13): GCS mutex, decentralised fallback by beacon state,
  holding semicircles facing away from the area on the lowest layer, departures on an outbound layer.
- **Health** (D11, D12): "lost" only when a route should exist; windowed battery CUSUM.
- **Energy** (D15): return energy along the real path home plus the GCS-broadcast apron queue wait;
  emergency landing when waiting is no longer affordable.
- **Deconfliction** (D10, D14): parked drones are not traffic; the drone below yields downward.
- **Apron airspace** (D21, D22): drones hold `policy.hold_agl_m` above the apron ground, level with
  the GCS antenna, so the inner hold ring is inside `R_COMM` of the mast; the forest canopy prior
  applies only inside the search area (`forest.canopy_prior_outside_m` covers the apron and corridor).
- **Delivery is acknowledged** (D27): a detection report is re-sent until a GCS plan lists the site; a
  drone with an unacknowledged report and no route flies to its own delivery slot on the forest side
  of the apron, in radio range of the mast and clear of the hold slots and landing paths.
- **Confirm descents and honest coverage** (D28–D30): a slow vehicle may descend into a measured glade
  to decode a plate; each sensor thins the belief only under its own footprint; lanes follow the
  sensors that actually cue sites; the confirm clock starts on arrival.
- **Return energy on hills** (D23): the ground at the hold point defaults to the pad elevation, and
  the climb the terrain-following transit needs is added from the measured map.

## 8. Module map (as built, 2026-11-15)

```
cdawn/
  config/      loader (extends, strict keys), params.yaml + LiveParams, manifest parser, geometry
  twin/        world (terrain, forest, canopy optics, sites), sensors, sim (truth physics and the
               reference loop), recorder, roles
  models/      energy (rotor power, battery), detection (decode fit, thermal AOS SNR)
  comms/       link (SNR, BER, PER), network (ETX routing, ARQ, store-and-forward)
  autonomy/    observations, maps (canopy, belief with births), sensing, market, relay, energy,
               safety, agent (per-drone FSM), gcs (planner, health, apron), tasks
  eval/        metrics (log-only), batch, tune (CEM)
  server/      app (FastAPI + WebSocket), sitrep
scenarios/     forest_1km.yaml, uavsim_forest_500.yaml, params.yaml, eval_profiles.yaml
web/           index.html, style.css, app.js, scene/ (core, terrain, forest, aircraft, director),
               vendor/three (0.170.0, MIT)
tests/         82 tests incl. hardcode and fair-play audits
tools/         check_upstream, verify_all, verify_missions, compare_batches, diagnose_finds,
               sortie_duration, conveyor_estimate (sweep_line_estimate runs it)
```

`cdawn/backends/uavsim/link.py` (2026-11-16, W1.2): one MAVLink link per drone from the manifest;
ENU telemetry stamped with simulation time; GUIDED, arm, take-off, velocity and position setpoints,
gimbal, land; RTL refused (07 D54). Runs inside the organisers' container (Python 3.10).
`camera.py` and `detect.py` (W1.3, W1.4, 07 D55): frames from the manifest camera topic with
capture time and drop counts; ArUco decode and nadir ground position. Tools: `uavsim_one_drone`,
`uavsim_pad_check`, `uavsim_ekf_vs_truth`, `uavsim_marker_test`, `uavsim_marker_error`.

Not present: `models/policy_theta.json` (the tuner was never run to completion). The test count
above is from 2026-11-15; `python -m pytest -q` gives the current one.

## 9. Planned, not built

| Change | Why | Package |
|---|---|---|
| `uavsim` backend: runner and injection (link, camera and decoder are built, W1.2–W1.4) | the organisers' simulator is the scored path `[S49][S59]` | W1.5, W2 (spec: 10) |
| Docker image for the twin and console | the organisers run a Docker container `[S59]` | W3.0 |
| **Connected sweep line**: a planner mode in which every drone is sensor and relay, the fleet sweeps as one line, link relays join it to the GCS; replaces M4's sector market and M6's separate spine where the fleet affords it | 00 §4 | W3.3 |
| Report first, image after; packet size and redundancy from the measured link; packet-loss and link-cut inputs | 00 B3 | W4 |
| Emergency-region response time as a metric; end-of-mission recall | `[S58]` | W4.6 |
| Fixed-role baseline mode | evidence (00 B4) | W6.2 |
| Control-panel additions | `[S25][S57]` | W7 (spec: 11) |

## 10. What changed from the teammate's 18 Oct build manual (history)

| Manual says | Now | Why |
|---|---|---|
| §12: no radio model; adding one "would mean inventing data" | **A comms model is required** | Q13, Q23, Q25–33 `[S21][S24][S25]` |
| Sites appear within a 5- or 20-min window | 30 s–30 min, last at exactly 30 min | commit `a09359a`, 5 Nov `[S12]` |
| F1 learned prior is a "safe bet" | **Dropped** | The generator is area-uniform rejection sampling `[S14]`; a learned prior can only rediscover tree exclusion, and the tree list is off limits |
| Single sortie, return at the energy trigger | Rotation with hot-swap | D1 |
| Detection range is the only altitude constraint | The CHM-relative altitude band also matters | Varied canopy height (user request) |
| F8 needs the id → type mapping verified | **Verified in code**: `types[i % 5]` | `[S14]` |
| Literal ports avoided because the sample client is wrong | Still true: `test/test.py` uses 14550…, the manifest scheme is 14650+10i | `[S9][S19]` |
| Everything else (no-hardcode, RTL trap, measurement first, two-estimate geolocation, safety-layer veto) | **Kept** | Still correct |
