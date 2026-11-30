# Stage 2 Final Technical Report: draft v1 (2026-12-01)

> **How to use this draft.** Text for every section of the organisers' template
> (`../organiser_docs/stage2_report_template.docx`), in the template's order and headings. Pour it into the template,
> insert the figures from `docs/report/figures/` (made by `docs/report/make_assets.py`), export a PDF.
> - **`[TO FILL: …]`** = data still pending (`uavsim` flights q3f, b100, q3e; re-flown twin plots; video; team
>   details; hand-in commit). Search for `TO FILL` before sending.
> - Every number names its simulator: **`uavsim`** = the organisers' Gazebo Harmonic + ArduPilot SITL stack;
>   **twin** = our own simulator, the same autonomy code with kinematic drones (CLAUDE.md §3 rule 1). Every number has
>   a path under `eval_results/`. Delete this box and the evidence paths in grey before export, or move the paths to
>   Appendix A.
> - World: the organisers' **1 km × 1 km forest at R_COMM 100 m** (their reply of 30 Nov, 03 S73). R_COMM 50 and other
>   settings appear only as robustness evidence.

---

## Cover

| | |
|---|---|
| Team Name | Hackatoons (project C-DAWN) |
| Team ID / Registration No. | [TO FILL: as issued on techfest.org] |
| Institution / Organization | [TO FILL] |
| Team Leader | [TO FILL: name · email · phone] |
| Members (up to 5) | [TO FILL] |
| Submission Date | [TO FILL: 02 December 2026] |
| Track | GC-1 · UAV-X: Resilient BVLOS Swarm Challenge |

---

## 1. Abstract / Executive Summary

We present C-DAWN, a swarm autonomy stack for the UAV-X mission that flies unchanged in the organisers' Gazebo +
ArduPilot simulator (`uavsim`) and in our own seeded twin. Its core is a **pivot relay line**: a straight chain of
drones anchored at the GCS that sweeps across the forest like a radar beam. Every drone in it is both a camera and a
relay, every slot's position is a pure function of GPS time, and battery rotation is a **conveyor**: a fresh drone
joins at the GCS end, every drone slides one slot outward, and the oldest leaves from the tip. Spare drones run an
**outer search** of the area the line does not reach, and an **emergency dispatch** sends one to a newly marked
region when it beats the line there.

On the organisers' 1 km forest at R_COMM 100 m, in 160 twin flights on the hand-in flying code (seeds 1–10, eight
disturbance profiles), the swarm **found all 10 sites in every flight (completion 100 %)**, under one, two or three
simultaneous drone failures, a 90 s GCS radio outage, bit errors, a new emergency region, and all of these combined.
Detection reports reached the GCS with a **packet delivery ratio of 98.7 %** (median report latency 218 ms per packet);
the swarm held a route to the GCS for **75.5 %** of airborne time (72.0 % under combined disturbance). Every injected
drone loss in the combined scenario was healed (**20 of 20**, mean **382 s** until every line slot was held again).
**0 collisions, 0 separation violations, 0 geofence exits, 0 flat batteries and 0 sorties over T_MAX in all 160
flights**, closest pair 20.74 m against R_SAFE 20 m. In `uavsim`, [TO FILL: b100 result: sites, inside 10 s, closest
pair, fence] on the hand-in commit, and [TO FILL: q3f/q3e result under all four disturbances]. What is new: a relay
geometry whose separation is structural rather than reactive, a clock-driven rotation that needs no message to keep
its shape, and a planner that states plainly when a setting cannot be covered instead of failing silently.

[Word count check: 150–250 words. Currently about 240.]

---

## 2. Introduction & Changes Since Stage 1

### 2.1 Mission recap

A ground control station (GCS) stands west of a 1000 m × 1000 m forest with 24 launch pads. Ten marker-plate sites
(two each of survivor, wreckage, tent, supply crate, signal fire) appear at random places and times; 1–3 exist at the
start and the last appears at 30 min. Each Iris quadcopter carries one RGB gimbal camera, has a 20-minute battery
(T_MAX_BATTERY), must keep 20 m from every other drone (R_SAFE) and can talk only to radios within R_COMM (≤ 100 m).
Every detection must reach the GCS, with its image, within 10 s. The far corner of the forest is over 1.1 km from the
GCS, so reports must hop beyond visual line of sight through other drones. Evaluators switch drones off, cut the GCS
radio, add bit errors and packet loss, mark new emergency regions, and change R_COMM, R_SAFE and T_MAX during the run.

### 2.2 Summary of changes from Stage 1

Our Stage 1 proposal was evaluated on our own simulator and a different scenario (mountain valleys, a 4.2 km corridor,
5–6 drones, a 12–15 minute clock). Its numbers (completion 97.3 %, packet delivery 96.7 %, connectivity 95.3 %,
recovery 6.7 s) are **not comparable** with Stage 2 and are not repeated as results here.

| # | Change | Why |
|---|---|---|
| 1 | **Searchers and relays merged into one sweeping line** (each drone is camera and relay), replacing separate search sectors with a relay spine | With a 50–100 m radio range, separate searchers flew out of range: route to the GCS 14–42 % of airborne time and almost no report inside 10 s (twin; Figure 12) |
| 2 | **Pivot geometry on 1 km** (the line rotates about the GCS) replacing a north–south translating line | On 1 km a translating line's arm folds up to 10× and covers only 27–28 % of the area; the pivot covers about 50 % (R_COMM 50) to 69 % (R_COMM 100) with the 24 pads |
| 3 | **Clock-slot schedule and conveyor rotation** replacing per-drone hot-swaps | The apron lands one drone at a time; independent hot-swaps overran the battery. A clock schedule meets T_MAX by construction and keeps working through a GCS outage |
| 4 | **Structural separation** (two altitude layers, one-way return layer, apron sequencing), with the reactive safety layer kept underneath | In `uavsim` an early reactive design let two drones pass at 9.3 m during layer changes: ArduCopter needs 2–3 s to respond, a 50 m radio gives 2.5 s of warning |
| 5 | **Outer search, late sweep and emergency dispatch** for spare drones | The line cannot reach the whole 1 km forest; spares fly full-battery lanes beyond it and report on return |
| 6 | **Thermal/LiDAR, terrain relief and learned relay placement dropped** | The organisers' drone is RGB-only and the forest is flat; the radio rule is a distance threshold, so there is no terrain shadow to plan around |
| 7 | **Bridge to the standard autopilot simulator delivered** (promised in Stage 1) | Our agents, GCS and radio model fly the organisers' ArduPilot SITL fleet over MAVLink and ROS 2 and write their standardised mission log |

Kept from Stage 1: the truth boundary with an automatic audit, failure detection from silence, make-before-break
hand-over, a comparison against our earlier design on the same seeds, and an honest "what did not work" (§11.2).

---

## 3. Final System & Software Architecture

### 3.1 System architecture

**[Insert Figure 1: `figures/fig1_system_architecture.png`]**
*Figure 1. Final system architecture. Changed from Stage 1: one line of dual-role drones instead of searchers plus a
relay spine; the GCS designs a clock schedule instead of issuing per-drone tasks; the `uavsim` backend replaces our
own physics as the primary path.*

- **Inputs.** The organisers' manifest (pads, GCS pose, camera topic, MAVLink ports), their `params.yaml`
  (R_COMM, R_SAFE, T_MAX_BATTERY, changeable live) and our scenario file. No world value is typed in code; a test
  fails the build if one is (no-hardcode audit).
- **GCS.** Designs the line from those inputs, checks it (separation at rest and during every step, hop lengths,
  pad clearances, geofence, battery), plans the outer search and emergency dispatch, monitors health, re-plans on
  live parameter changes and writes the organisers' mission log.
- **Communication layer.** Every packet between drones and the GCS passes through our radio model (§5.1); this is our
  own rule, so that the communication results measure the radio and nothing else.
- **UAV agents.** One per drone, identical code: follows its clock slot, decodes ArUco plates in its own camera
  frames, sends report-then-image, filters every setpoint through the safety layer, lands on its own pad or a planned
  open-ground spot, never RTL.
- **Truth boundary.** The autonomy sees only its own camera, its own telemetry, the radio and the manifest. Nothing in
  `cdawn/autonomy`, `cdawn/comms` or `cdawn/backends` may import the twin or read ground truth; a test checks it.

### 3.2 Software architecture

**[Insert Figure 2: `figures/fig2_software_modules.png`]**
*Figure 2. Module decomposition and data flow.*

- **Language and middleware.** Python. Inside the organisers' container (Python 3.10, ROS 2 Humble) we use their
  shipped numpy, OpenCV, pymavlink and rclpy, plus one extra package (scipy) installed beside them. The twin, console
  and batch tools run on Python 3.13 (FastAPI, uvicorn, websockets, numpy, scipy, PyYAML; Three.js 0.170 in the
  browser).
- **Interfaces.** `backends/uavsim/link.py`: one MAVLink link per drone (GUIDED, arm, take-off, velocity and position
  setpoints, gimbal, land; RTL refused in code). `camera.py`: frames from the manifest's ROS 2 topic with capture time.
  `detect.py`: OpenCV ArUco decode and nadir ground position. `runner.py`: the fleet loop, which steps the same
  `gcs.py` and `agent.py` the twin uses. `inject.py`: the evaluators' disturbances at set mission times.
- **Evaluation.** `eval/metrics.py` computes every §10 metric from our own event log only; `eval/mission_log.py`
  writes the organisers' JSON Lines log (`mission`, `report`, `comms`, `command`) with the image each report was
  decoded in.
- **Tests.** [TO FILL: test count on the hand-in commit; 783 passed, 3 skipped, 1 xfailed on `5696954`, the emergency
  dispatch branch] including the fair-play and no-hardcode audits.

### 3.3 Coordination scheme

**Hybrid: centrally designed, decentrally flown.** The GCS designs the line, the rotation roster and the outer-search
pieces, and checks them before any take-off. In flight each drone computes its own position from GPS time and its
roster entry alone, so the formation needs no message to hold. The GCS is needed only to change the plan (a lost
drone's turn, a live parameter, an emergency region). Stage 2 results support the choice:

- **GCS outage.** With the GCS radio silent for 90 s the line flew on unchanged and the GCS planned again 0.3 ± 0.1 s
  after its radio returned; sites found unchanged, reports inside 10 s −0.3 of 10 (twin, R_COMM 100, 10 seeds). In
  `uavsim` (Q1) the GCS resumed 90.2 s after the outage began with 0 false loss alarms.
- **Decisions that need the whole picture stay central**: which drone takes a lost drone's slot, whether a setting can
  be covered at all, and which spare can reach an emergency region before the line.

---

## 4. Swarm Autonomy & Mission Planning

Results for this section: §10, Figures 3, 7, 8.

### 4.1 Task allocation & coverage

**[Insert Figure 3: `figures/fig3_pivot_line_schematic.png`]**

- **Pivot relay line.** Slot 1 is a fixed gate relay near the mast, clear of every pad. The remaining slots lie on a
  straight ray that turns about a pivot point near the GCS between ±θ_max. Where the tip would leave the forest the
  whole ray shortens proportionally, so every slot keeps the same fraction of its distance and no pair can close. Slot
  spacing is 0.80–0.95 × R_COMM (the widest that passes the checks), so neighbours are always in radio range. Camera
  footprints at the 20 m search height overlap along the ray.
- **Sizing by the analyser**, from the live parameters and the manifest (`cdawn/autonomy/formation.py`, `pivot.py`).
  On the 1 km forest with 24 pads: at R_COMM 100, 11 slots, fleet 14 on the line, about 69 % of the area under the
  cameras per sweep; at R_COMM 50, 14 slots, fleet 18, about 50 % (analyser output for the `uavsim` flights; `uavsim`
  schedule checks agree). The rest of the fleet is spare.
- **Outer search.** Spare drones fly full-battery lanes over the area the line never passes, at the search height,
  on routes checked against the line's schedule for separation, battery, landing spot and geofence, and report when
  back in range of the line or GCS. After the last site can appear, a late sweep covers what is left.
- **Key parameters** (scenario file, never typed in code): search height 20 m (the height at which ArUco plates decode
  reliably in `uavsim` frames: 86–99 % per frame at 20 m for 4 of 5 markers, near zero above 25 m), search speed, relay spacing fractions,
  apron landing budget 45 s and take-off 19 s (measured in `uavsim`).

### 4.2 Dynamic re-tasking & priority handling

- **New emergency region.** On the operator's mark the GCS (a) raises the belief at the region, (b) turns the line
  toward it if every airborne drone can follow the turn safely, and (c) since code `35b0e74`, **dispatches one spare**
  on a lane over the region if its footprint gets there at least 1 s before the line's. Line drones are never taken.
  Twin, region (300, 300) marked at 900 s, 10 seeds: first covered **546 s → 198 s** after the mark at R_COMM 100 and
  **1829 s → 562 s** at R_COMM 50, with sites and reports inside 10 s equal or better in every cell, 0 hard-constraint
  events in 40 flights (`eval_results/emergency_dispatch_20261201/`). In `uavsim` (Q1, R_COMM 50, before the dispatch)
  the line's turn went out 13.1 s after the mark. [TO FILL: q3e, the dispatch in `uavsim`.]
- **Lost drone's work.** Its later launch turns are handed to a spare at once (hand-over), or flown as a pause step if
  no spare can fly them; a spare can fly into the hole in place (fast refill) rather than waiting for it to ride out.
- **Live parameter changes.** A new R_COMM, R_SAFE or T_MAX re-runs the same design function: a looser setting keeps
  the line, a T_MAX drop unwinds it and builds a shorter-period successor line, a setting with no safe line is refused
  with a stated reason. `uavsim` Q2: T_MAX 20 → 10 min at 300 s, successor line at 832.5 s (twin 837.0 s), longest
  sortie 561.8 s of the new 600 s, closest pair 25.00 m.

### 4.3 Endurance & recharge management

- **Rotation period** = (T_MAX − take-off − flight home − landing budget − reserve) ÷ number of slots, never shorter
  than one landing plus one take-off. The tip drone, always the one that has flown longest, climbs to the return
  layer and flies home first; then every other drone slides outward and a fresh one enters slot 1. The battery limit is
  met **by schedule**; an energy trigger remains as a backstop.
- **Battery model.** Rotary-wing power against speed (Zeng, Xu & Zhang [1]), scaled to the Iris and normalised so that
  hover endurance equals T_MAX; floored at hover, so no sortie can outlast T_MAX.
- **Landing.** Each drone lands on its own pad, or on a planned open-ground spot two separations from any other, inside
  the organisers' geofence. RTL is never used.
- **Result.** Longest sortie in 160 twin flights 1174.8 s of 1200 s; 0 flat batteries. `uavsim`: longest sortie
  1161.4–1161.6 s of 1200 in flights A, B2, M1 and Q1. [TO FILL: b100 longest sortie.]

---

## 5. Resilient BVLOS Communication

Results: §10 (communication rows), §7 (bit errors, packet loss, outage), Figures 5, 6, 9.

### 5.1 Communication model

- **Link existence:** a link exists only if the two radios are within R_COMM (from `params.yaml`, capped at the
  organisers' ceiling); the forest is flat, so no terrain blocks it.
- **Link quality:** log-distance path loss gives SNR, SNR gives a link bit-error rate (BPSK/AWGN); the evaluators'
  BER slider adds on top: BER = 1 − (1 − BER_link)(1 − BER_slider); packet error rate for an L-byte packet
  PER = 1 − (1 − BER)^(8L) (standard uncoded relation, an assumption). Packet loss (`loss`) drops a fraction of
  transmission attempts on every link on top.
- **Traffic:** telemetry beacons, plans, coverage, detection reports (small) and images (large).
- **Timestamps:** every packet carries simulation time, so detection-to-GCS latency is measured, not estimated.

### 5.2 Multi-hop relay & routing

- **Topology:** the line is a chain from the mast outward; neighbours sit 0.80–0.95 × R_COMM apart, so the chain is
  connected by construction while every slot is held. Outer-search drones join it when in range.
- **Routing:** shortest path by expected transmission count (ETX = 1/PDR [2]), link-layer retries (ARQ), and
  **store-and-forward** queues with deadline tracking [3]: a frame lost to bit errors is delayed, not lost.
- **Report first, image after:** the small report goes out at once; the image follows. A report counts as delivered
  only when its image has reached the GCS (acknowledged on the image), and is re-sent until then.
- **Measured (twin, 1 km, R_COMM 100, 10 seeds):** report PDR 98.7 % undisturbed and under combined disturbance;
  all-packet PDR 98.3 % / 96.8 %; report packet latency median 218 ms per packet, telemetry 2.3 ms; median
  detection-to-GCS time 2.0 s (it includes waiting for a route); 7.4 of 10 reports with image inside 10 s.
  `uavsim` B2 (R_COMM 100, 1 km): 9 of 9 reported sites inside 10 s, route to the GCS 80.6 % of airborne time.
  [TO FILL: b100 — sites inside 10 s, telemetry delivery ratio.]

### 5.3 Connectivity-aware planning

Communication shapes every motion decision:
- The line's spacing is chosen from R_COMM, so every search slot is also a relay hop.
- Outer-search lanes are planned with their report point: a drone that finds a site flies back into range to deliver.
- A loss in the chain is bridged: a spare is ordered into the gap (11 s after the loss on average at R_COMM 100, twin).
- When R_COMM is too short for any safe line, the planner flies the line of the nearest range whose hop still closes,
  or refuses the start with a stated reason (§7.3, §11.2).

---

## 6. Autonomous Relay & Role Management

- **Two roles, one drone.** Every line drone is a relay; every line drone beyond the gate also searches. The gate and
  stem slots are relay-only; spares are outer searchers or bridges. Roles change by position in the line, not by
  message: the conveyor moves every drone one slot outward each step, so relay duty rotates with the battery.
- **Assignment** is the roster: the GCS computes from the manifest which drone flies which launch turn; a drone that
  knows its turn number knows its slot at every moment.
- **Reassignment when a drone leaves:** planned departures (the tip going home) are the rotation itself and break
  nothing. Unplanned departures (switch-off, failure): (1) the lost drone's turn is handed to a spare at once;
  (2) a spare flies into the hole (bridge, or fast refill into the slot in place); (3) if no spare can fly, the turn
  becomes a pause step so the line holds one slot nearer the mast rather than leaving a gap at the GCS end.
- **Where decisions are made:** the GCS decides reassignments (it alone knows the spares and the schedule); each drone
  executes its own slot and safety filter.
- **Measured (twin, 1 km, R_COMM 100, 10 seeds):** 32 relay reallocations per flight, all planned rotation steps,
  undisturbed; 2 unplanned per flight under combined disturbance. Under three simultaneous failures (`fail3`, 30
  losses) every loss was healed: mean recovery 309 ± 363 s; route to the GCS 71.2 % against 75.5 %. Bridges were
  ordered 10.9 ± 0.7 s after a loss. `uavsim` 0c (R_COMM 50): a search drone switched off at 900 s from our console;
  its turn handed to `gimbal_18` at once, recovery 591.8 s (twin on the same layout 591.9 s), all hard-constraint
  checks passed.

---

## 7. Response to Injected Disturbances

**Table 7.1** (1 km, R_COMM 100. Twin: 10 seeds each, code `91f002d`, `eval_results/final_91f_20261130/table_s7.md`;
packet loss on `81beeb5`, `eval_results/final_extra_20261130/table_packet_loss.md`. `uavsim` column: [TO FILL: q3f /
q3e].)

| Disturbance | Detection | Response / reconfiguration | Recovery time | Mission impact (twin, vs baseline on the same seeds) | `uavsim` |
|---|---|---|---|---|---|
| UAV failure (1, 2 or 3 drones switched off at once, 450–1050 s) | The GCS issues the panel's switch-off and knows at once; a drone silent on the radio is judged lost by its chain neighbours (see 7.1) | Turn handed to a spare; bridge ordered 10.9–11.1 s after the loss; pause step if no spare | 191 ± 450 s (1 loss), 300 ± 531 s (2), 309 ± 363 s (3); every loss healed | Sites +0; reports inside 10 s −0.2 / −0.4 / −0.7 of 10; route to the GCS −1.8 / −3.8 / −4.3 points | 0c: switch-off at 900 s, recovery 591.8 s, all checks pass (R_COMM 50). [TO FILL: q3f two switch-offs at R_COMM 100] |
| Communication outage (GCS radio silent 90 s) | Missing plan and beacon traffic; silence during an outage does not count toward loss | Drones fly the clock schedule unchanged; GCS re-plans on return | GCS plans again 0.3 ± 0.1 s after its radio returns | Sites +0; inside 10 s −0.3; route −2.7 points | Q1 (R_COMM 50): GCS resumed at 90.2 s, 0 false alarms, all checks pass. [TO FILL: q3f] |
| Packet loss (20 % of transmission attempts on every link from 300 s) / bit errors (BER 1e-4 from 300 s) | Link quality estimated from measured frame success | ETX routing avoids weak links; ARQ + store-and-forward carry reports | No outage to recover: delay only (median detection-to-GCS +0.3 s with bit errors, +0.8 s with 20 % loss) | Sites +0; inside 10 s +0.0 (bit errors) / −0.1 (loss); report PDR unchanged | Q1: BER 1e-3 900–1100 s, all checks pass. [TO FILL: q3f 20 % loss 1050–1200 s] |
| New emergency task (region marked at 900 s) | Operator's mark on the panel | Belief raised; line turns if safe; a spare dispatched if it beats the line (`35b0e74`) | First covered 546 s after the mark without dispatch, **198 s with dispatch** | Sites +0; inside 10 s 0 to +0.2 | Q1: line turned 13.1 s after the mark. [TO FILL: q3e region coverage time] |
| All combined (bit errors, relay lost, emergency, searcher lost) | as above | as above | 382 ± 260 s, 20 of 20 losses healed; region covered 141 s after its mark | Sites +0; inside 10 s −0.5; route −3.5 points | [TO FILL: q3f / q3e] |

### 7.1 Detection & diagnosis

- **Drone loss.** In flight a drone is judged lost from silence by its chain neighbours, only when a route to it should
  exist (so a drone simply out of range is not a false alarm). In the evaluators' switch-off the GCS issues the command
  itself and knows at once; stopping a SITL in `uavsim` freezes the whole lockstep world, so a radio-silent drone is
  the realistic test there. `uavsim` Q1 and Q2 on 1 km: 0 false loss alarms.
- **GCS outage.** Silence while the GCS itself is down is not counted against drones (fixed after a twin finding:
  pad drones were judged lost during an outage; 0 false alarms after the fix, confirmed in `uavsim` Q1).
- **Link degradation** is measured from frame success on each link; routing and image pacing follow it.
- **Battery fault** detector (windowed CUSUM of drain against the model) is kept as a backstop.

### 7.2 Reconfiguration & recovery

- **Healing order:** hand the lost drone's turns to a spare → bridge or refill the hole → pause step if neither is
  possible. Drones outboard of a hole keep flying; only the hole's slot is re-filled.
- **Worst case (twin, measured):** at R_COMM 50, three simultaneous losses left the line one slot short until its end
  in 6 of 30 losses; at R_COMM 100 none. Sites found never fell in any disturbed flight (10 of 10 in all 160).
- **A disturbance never breaks a hard constraint:** 0 events in every disturbed twin flight; every `uavsim`
  disturbance flight passed its separation, sortie, fence-margin and landing checks (Q1, Q2, Q5, 0c).
  [TO FILL: q3f under the organisers' geofence.]

### 7.3 Robustness analysis

**[Insert Figure 4: `figures/fig4_robustness_failures.png`]**
*Figure 4. Sites found, reports inside 10 s and route to the GCS against 0, 1, 2 and 3 simultaneous drone failures
(twin, 1 km, 10 seeds per point, code `91f002d`). Sites found stay at 10 at every level, so those lines overlap.*

**[Insert Figure 5: `figures/fig5_robustness_comms_severity.png`]** [TO FILL: replace with the re-flown version at
R_COMM 100 on the hand-in code when it lands; current figure is R_COMM 50 on `81beeb5`.]
*Figure 5. Degradation against bit-error rate on every link for the whole flight (twin, 1 km, R_COMM 50, 5 seeds).*

- **Drone failures (R_COMM 100):** reports inside 10 s 7.4 → 7.2 → 7.0 → 6.7 of 10 for 0 → 3 failures; route to the GCS
  75.5 → 71.2 %; sites 10 of 10 throughout. At R_COMM 50: 5.6 → 4.4 and 82.9 → 76.1 %.
- **Communication severity (R_COMM 50, `81beeb5`):** BER 1e-3 costs nothing; at BER 1e-2 every site is still found
  but no image arrives inside 10 s (images are large); at BER 1e-1 from take-off no telemetry gets through and the
  swarm does not launch (0 sites, 0 hard-constraint events): the safe outcome. A mid-flight jump to BER 1e-1 at
  1200 s is in Appendix A ([TO FILL: berjump table from the re-fly]).
- **Evaluator settings** (§9.2, T3): every flown setting kept 0 hard-constraint events; weak settings are listed in
  §11.2.

---

## 8. Safety & Collision Avoidance

**[Insert Figure: `figures/fig_safety_separation.png`]**
*Closest pair of airborne drones per flight: 160 twin flights on the hand-in code (bars) and every 1 km `uavsim`
flight (diamonds).*

- **Structural separation.** Two layers: the search layer (20 m) and a return layer R_SAFE + buffer above it.
  Outbound drones never use the return layer; everything on it flies toward the apron in trail. A drone changes layer
  only over the last slot and over its own pad. On the apron, one vertical movement at a time among pads closer than
  R_SAFE + buffer. The line's slots are checked for separation at rest and during every step before take-off.
- **Reactive layer underneath:** closest-point-of-approach prediction for every airborne pair with a protection radius
  ≥ R_SAFE and a deterministic vertical split; every setpoint passes through it (enforced by a test).
- **Geofence:** the organisers' shape (forest + corridor + GCS apron, their e-mail of 30 Nov): every planned point and
  straight leg is checked 2 m inside it, and the safety layer keeps each drone's stopping point 1 m inside.
  **0 drones outside the fence, every pose, in 160 twin flights** (`final_91f_20261130/table_fence.md`).
  `uavsim` flights before this fix (code up to `81beeb5`, incl. Q7) left the clarified fence beside the apron (up to
  24 m, open-ground spots planned against our earlier box fence); [TO FILL: q3f / b100 fence check on the fixed code].
- **No UAV without charge:** sorties are capped by schedule below T_MAX; 0 flat batteries in all 160 twin flights;
  every `uavsim` flight's longest sortie under T_MAX.
- **Collision count:** **0** in all 160 twin flights and every `uavsim` flight. Minimum separation: twin 20.74 m
  (R_SAFE 20); `uavsim` 23.14–25.00 m in 9 flights at R_SAFE 20.
- **One `uavsim` failure, reported in full: Q4 (R_SAFE 15, R_COMM 100, code `1547526`) gave 12.79 m < 15 m** at
  3150 s: after the line ended, two returning drones met at the apron entry on the return layer. Cause traced and fixed
  (07 D262: the end rule's waits now keep returners apart); the fix gives 0 hard-constraint events in 8 twin settings
  flown to 3500 s, including R_SAFE 15 (16.69 m). The `uavsim` re-fly did not fit before the deadline, so R_SAFE 15 on
  the hand-in code is twin-proven only.

---

## 9. Experimental Setup & Benchmark Scenarios

### 9.1 Simulation framework & configuration

| | `uavsim` (organisers', primary) | twin (ours, statistics) |
|---|---|---|
| Stack | Gazebo Harmonic + ArduPilot SITL (ArduCopter) + ROS 2 Humble, the organisers' Docker image of 24 Nov 2026 | `cdawn/twin`: same `gcs.py`, `agent.py`, radio model; kinematic drones with acceleration and turn-rate limits |
| World | `uavsim_forest_1000` (1000 m × 1000 m, GCS at x = −615 m, 24 pads) | the same manifest geometry |
| Hardware | university x86-64 workstation with NVIDIA GPU, Docker only; real-time factor about 0.075–0.1 at 24 drones | MacBook (arm64), 4 parallel workers |
| Fleet | 24 Iris with RGB gimbal | 24 |
| Parameters | the organisers' `test/params.yaml` (R_COMM 100, R_SAFE 20, T_MAX 20 min); others as listed | as listed |
| Repetitions | one flight per scenario (each takes 10–11 h wall time), layout seed 1734979148 | seeds 1–10 per cell (take-off delays, loss times and the lost drone varied) |
| Duration | until every drone is down (`--duration 4200`) | 3500 s (the line's end runs to about 3450 s) |
| Logs | the organisers' pose archive (unmodified) + our mission log in their format + our events | records per flight, metrics from our event log |

What carries over from the twin: swarm logic, roles, the clock schedule, the radio model, reporting and failure
handling (same code). What only `uavsim` proves: how closely ArduCopter follows the schedule, separation, take-off,
landing and flight times. So every safety claim is backed by `uavsim` flights and every statistical claim by twin
seeds.

### 9.2 Scenarios evaluated

**Twin scenarios** (`scenarios/eval_profiles.yaml`; 1 km, fleet 24, R_COMM 100 and 50, seeds 1–10):

| ID | Description | #PoIs | #UAVs | Disturbances |
|---|---|---|---|---|
| baseline | undisturbed | 10 | 24 | none |
| fail1 / fail2 / fail3 | drone failures | 10 | 24 | 1 / 2 / 3 random airborne drones switched off at once, 450–1050 s |
| gcs_outage | comms outage | 10 | 24 | GCS radio silent 90 s, starting 450–1050 s |
| ber_1e-4 | bit errors | 10 | 24 | BER 1e-4 on every link from 300 s |
| loss_20 | packet loss | 10 | 24 | 20 % of transmission attempts lost on every link from 300 s |
| emergency | new task | 10 (+ region) | 24 | emergency region at (300, 300) at 900 s |
| combined | all | 10 (+ region) | 24 | BER 1e-5 at 400 s, relay lost 450–900 s, emergency at 900 s, searcher lost 1050–1200 s |
| bercurve | severity | 10 | 24 | BER 1e-3 / 1e-2 / 1e-1 on every link from 0 s (R_COMM 50, seeds 1–5) |
| T3 | evaluator settings | 10 | 24 | R_COMM 40, 75; R_SAFE 15, 25; T_MAX 8, 10 (seeds 1–3) [TO FILL: re-fly on hand-in code] |

**`uavsim` flights on the 1 km forest** (one each, layout seed 1734979148, fleet 24):

| ID | Code | R_COMM | Disturbance | Sites | Inside 10 s | Closest pair (m) | Verdict |
|---|---|---|---|---|---|---|---|
| A | `5439ba7` | 50 | none | 8 | 6 | 24.94 | pass |
| B2 | `518649d` | 100 | none | 9 | 9 | 23.14 | pass |
| 0c | `c120f9e` | 50 | switch-off at 900 s | 7 | 5 | 24.95 | pass (recovery 591.8 s) |
| Q0 | `352382e` | 40 | none (infeasible range) | 0 | — | no take-off | clean refusal |
| Q2 | `352382e` | 50 | T_MAX 20 → 10 min at 300 s | 4 | 0 | 25.00 | pass (longest sortie 561.8 s of 600) |
| Q1 | `d7b3d0d` | 50 | outage 600–690 s, BER 1e-3 900–1100 s, region at 1300 s | 6 | 5 | 24.92 | pass |
| M1 | `477d5e4` | 50 | none | 10 | 6 | 24.94 | pass |
| Q4 | `1547526` | 100 | R_SAFE 15 | 10 | — | **12.79** | **fail** (fixed, 07 D262) |
| Q5 | `1547526` | 50 | T_MAX 10 → 20 min live | — | — | 24.21 | pass |
| Q3 | `81beeb5` | 100 | (injections refused: undisturbed) | 9 | — | 24.99 | pass; left the clarified fence |
| Q7 | `81beeb5` | 50 | none | 10 | — | 24.9 | pass; left the clarified fence |
| q3f | `91f002d` | 100 | outage 600–690, switch-offs 900 and 1500 s, 20 % loss 1050–1200 s, region (−300, −300) at 1300 s | [TO FILL] | [TO FILL] | [TO FILL] | [TO FILL] |
| **b100** | **`35b0e74`** | **100** | **none: the hand-in log** | [TO FILL] | [TO FILL] | [TO FILL] | [TO FILL] |
| q3e | `35b0e74` | 100 | as q3f, with the emergency dispatch | [TO FILL] | [TO FILL] | [TO FILL] | [TO FILL] |

Evidence: `eval_results/uavsim_b14_20261124/`, `uavsim_panel_1km_20261126/`, `uavsim_q_1km_20261127/`,
`uavsim_q4_20261129/`, `docs/FLIGHTS_PENDING.md`. [TO FILL: inside-10 s for Q3, Q4, Q5, Q7 from their events, or leave —.]

---

## 10. Results & Evaluation

**Table 10.1. Official metrics, 1 km, R_COMM 100 (headline).** Twin: mean ± std over 10 seeds on the hand-in flying
code (`91f002d`; with no emergency mark `35b0e74` makes identical decisions, 24 of 24 flights). Baseline = undisturbed;
under disturbance = `combined`. `uavsim`: one flight each. Made by `docs/report/make_assets.py`
(`docs/report/tables/table10_template_rows.md`).

| Category | Performance metric | Baseline (twin) | Under disturbance (twin) | Baseline (`uavsim` b100) | Under disturbance (`uavsim` q3f/q3e) |
|---|---|---|---|---|---|
| Mission | Completion rate (%) | 100 ± 0 | 100 ± 0 | [TO FILL] | [TO FILL] |
| Mission | Completion time: mean site appearance → detection (s) | 380 ± 83 | 385 ± 85 | [TO FILL] | [TO FILL] |
| Mission | Reports with image at the GCS inside 10 s (of 10) | 7.4 ± 1.3 | 6.9 ± 1.3 | [TO FILL] | [TO FILL] |
| Mission | Priority-weighted mission score (our metric) | 0.480 ± 0.096 | 0.395 ± 0.082 * | [TO FILL] | [TO FILL] |
| Communication | Packet delivery ratio, detection reports (%) | 98.7 ± 2.3 | 98.7 ± 2.4 | [TO FILL] | [TO FILL] |
| Communication | Packet delivery ratio, all packets (%) | 98.3 ± 0.0 | 96.8 ± 0.7 | [TO FILL] | [TO FILL] |
| Communication | Latency, report packets, median (ms) | 218 ± 3 | 218 ± 4 | [TO FILL] | [TO FILL] |
| Communication | Connectivity availability: airborne time with a route to the GCS (%) | 75.5 ± 0.0 | 72.0 ± 2.0 | [TO FILL] | [TO FILL] |
| Communication | Communication downtime, summed over drones (drone-s) | 11 747 ± 4 | 13 153 ± 946 | [TO FILL] | [TO FILL] |
| Autonomy | Relay reallocations (count) | 32 (all planned) | 32 (2 unplanned) | [TO FILL] | [TO FILL] |
| Autonomy | Recovery time: loss → every line slot held again (s) | — | 382 ± 260 (n 20) | — | [TO FILL] |
| Autonomy | Network reconfiguration efficiency: losses healed before the line ends | — | 1.00 (20 of 20) | — | [TO FILL] |
| Robustness | Performance after 3 simultaneous failures: sites / reports inside 10 s (% of baseline) | 100 % / 100 % | 100 % / 92 % (`fail3`) | — | — |
| Safety | Collision count | 0 | 0 | [TO FILL] | [TO FILL] |
| Safety | Min. inter-UAV separation (m), R_SAFE 20 | 22.26 | 22.17 | [TO FILL] | [TO FILL] |
| Safety | Separation violations / geofence exits / flat batteries / sorties over T_MAX | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | [TO FILL] | [TO FILL] |

\* The twin's `combined` profile places a plateless survivor at the emergency mark that an RGB-only drone can never
report; our priority score still counts it, so this cell understates the swarm. The organisers gave no formula for the
priority score; ours is in `cdawn/eval/metrics.py`. "Completion time" is our reading (the mission itself runs to the
fixed 30-minute appearance window plus the line's unwinding).

**Hard constraints confirmed:** in all 160 twin flights on the hand-in flying code (8 profiles × 2 ranges × 10 seeds)
no UAV ran out of charge (longest sortie 1174.8 s of 1200) and no UAV left the organisers' geofence (every pose
judged). [TO FILL: the same two statements for b100 and q3f in `uavsim`.]

**Per-profile breakdown** (all 8 profiles, both ranges): Appendix A, `eval_results/final_91f_20261130/table_s10.md`.
R_COMM 50 (robustness): completion 100 % in every profile; reports inside 10 s 5.6 undisturbed, 4.4 combined; route
to the GCS 82.9 %; 0 hard-constraint events; closest pair 20.74 m.

**Plots.**
- **[Insert Figure 6: `figures/fig6_connectivity_fail3.png`]** connectivity over time with three failures.
- **[Insert Figure 7: `figures/fig7_trajectories_combined.png`]** trajectories, combined disturbance.
- **[Insert Figure 8: `figures/fig8_sites_over_time_combined.png`]** sites present and reported over time.
- **[Insert Figure 9: `figures/fig9_connectivity_combined.png`]** connectivity over time, combined disturbance.
- [TO FILL: Figures 6–9 are twin R_COMM 50 on `81beeb5` (before the geofence fix). Replace with the re-flown R_COMM 100
  versions on the hand-in code when they land.]
- **[Insert Figure 10: `figures/fig10_uavsim_tracks_rcomm100.png`]** tracks of `uavsim` flight B2 (R_COMM 100, 1 km).
  [TO FILL: replace with b100's `tracks.png`.]
- **[Insert Figure 11: `figures/fig_uavsim_camera_frames.png`]** frames our drones decoded in `uavsim` (M1) and sent
  with their reports.

---

## 11. Discussion

### 11.1 Strengths

- **Completion is robust:** 10 of 10 sites in every one of 160 twin flights, whatever the disturbance; disturbances
  cost report timeliness and connectivity, never sites.
- **Separation is designed in, not chased:** the structural layers and the checked schedule kept every twin flight and
  every `uavsim` flight at R_SAFE 20 above 20.7 m; our earlier reactive design broke separation in 19 of 20 twin flights
  (Figure 12).
- **The schedule survives losing the GCS:** drones need no message to hold the line, so a 90 s outage costs almost
  nothing.
- **Same code, two simulators, matching behaviour:** where the same layout flew in both, `uavsim` and the twin agree
  closely (0c recovery 591.8 vs 591.9 s; Q2 successor line 832.5 vs 837.0 s; flight A sites 8 vs 8).
- **Honest planning:** a setting the fleet cannot cover is flown at the nearest feasible line or refused with a reason
  (R_COMM 40 with R_SAFE 35: refused at t = 0, no take-off, every drone on its pad).

### 11.2 Limitations & failure cases

- **Q4 in `uavsim`: 12.79 m at R_SAFE 15** (§8). Fixed in code (07 D262) and in the twin; not re-flown in `uavsim`.
- **Reports inside 10 s are 7.4 of 10, not 10.** Sites found by outer-search drones beyond the line are reported when
  the drone returns into range, often well after 10 s. At R_COMM 50 it is 5.6 of 10.
- **Coverage per sweep is about 69 % (R_COMM 100) / 50 % (R_COMM 50)** of the area with 24 pads; the rest relies on
  the outer search.
- **Recovery takes minutes, not seconds** (191–382 s at R_COMM 100): a spare must take off, climb and fly to the hole
  under the apron's one-at-a-time rule.
- **Report PDR at R_COMM 50 is 88 %** (twin): about one report packet in eight is never delivered, although every site
  is still reported; the mechanism is not traced.
- **Weak evaluator settings** (twin, `81beeb5`, seeds 1–3): T_MAX 8 min at R_COMM 50 finds 1.7 sites; R_SAFE 25 at
  R_COMM 50 finds 5.0 (10.0 at R_COMM 100); R_COMM 40 finds 3.7. All with 0 hard-constraint events.
  [TO FILL: re-flown T3 on the hand-in code.]
- **Strong bit errors:** at BER 1e-2 on every link no image reaches the GCS inside 10 s (sites still found); at
  BER 1e-1 from take-off the swarm does not launch.
- **`uavsim` flights before the geofence fix** (up to `81beeb5`) left the organisers' clarified fence beside the apron;
  the fix is twin-proven over 160 flights and [TO FILL: `uavsim`-proven by q3f/b100].
- **One `uavsim` flight per scenario:** each takes 10–11 h wall time, so spread comes from the twin.
- **Twin-only claims:** the R_SAFE 15 fix and the emergency dispatch [TO FILL: unless q3e confirms it].

---

## 12. Innovation & Technical Merit

**[Insert Figure 12: `figures/fig_innovation_vs_frontier.png`]**
*Figure 12. Our pivot line against our earlier frontier design (separate searchers plus a relay spine), same seeds and
harness (twin, 1 km, fleet 24, seeds 1–5; conveyor on `81beeb5`). The earlier design found 7.2–8.4 sites, delivered
0.0–0.4 reports inside 10 s, held a route to the GCS 14–42 % of airborne time and broke separation 20–27 times per 5
flights (closest 2.38 m). The line found 10 of 10, 4.0–6.8 inside 10 s, 72–78 % connectivity, 0 violations.*

1. **Pivot relay line with dual-role drones.** Every drone searches and relays; the line's geometry (a ray that
   shortens proportionally at the forest edge) keeps every pairwise distance by construction. Relay chains for UAV
   networks are standard [4, 5]; making the chain itself the coverage sweep and rotating it about the GCS is ours.
2. **Clock-slot conveyor rotation.** Battery rotation as one synchronous outward step on GPS time: no handshake, no
   crossing paths, and the battery limit met by schedule.
3. **Structural deconfliction for real autopilots.** Separation from layers and one-way flows, checked before take-off,
   because a 50–100 m radio gives too little warning for reactive avoidance with ArduCopter's response time.
4. **Emergency dispatch by arrival time:** a spare is sent only when its footprint reaches the region before the line's.
5. **Feasibility analyser:** says, with numbers, what the fleet can hold at the given R_COMM, R_SAFE and T_MAX, and
   refuses or degrades openly rather than failing silently.
6. **One code base, two simulators, with a truth-boundary audit**, and the organisers' mission log written natively.

Builds on: rotary-wing energy model [1], ETX routing [2], delay-tolerant store-and-forward [3], UAV relay networks
[4, 5, 6], ArUco markers [7], ArduPilot [8], Gazebo [9], ROS 2 [10].

---

## 13. Reproducibility

### 13.1 Final source code

- Repository: [TO FILL: link or archive name], tag [TO FILL: hand-in tag], commit **[TO FILL: `35b0e74` if q3e
  passes, else `91f002d`]** (decided on 2 Dec after q3e). The results in §10 come from flying code `91f002d`; `35b0e74`
  adds only the emergency dispatch and with no emergency mark makes the same decisions (24 of 24 twin flights identical).
- Structure: `cdawn/` (code, Figure 2), `scenarios/` (world and policy values), `scripts/` (one-command run scripts),
  `tools/` (judges and checks), `tests/` (unit tests + fair-play and no-hardcode audits), `eval_results/` (every
  record behind every number), `docs/` (design, decisions, this report).
- Dependencies: `requirements.txt` (twin, console), `requirements-uavsim.txt` (scipy, installed beside the organisers'
  packages inside their container), `Dockerfile` (twin and console image).
- Licence: [TO FILL]

### 13.2 Simulation logs

- **Hand-in log:** `uavsim` flight b100 (undisturbed, R_COMM 100, code `35b0e74`): the organisers' archive
  [TO FILL: `hackatoons_<UTC>.tar.gz`, SHA-256], unmodified, and beside it `…_mission_log/` (`mission.jsonl` in the
  organisers' JSON Lines schema, `images/`, `README.md`), checked with `tools/mission_log_check.py`.
- **Supporting logs:** q3f [TO FILL: archive, SHA-256], q3e [TO FILL], and the earlier 1 km flights in §9.2 (archive
  SHA-256s in their evidence folders).
- **Twin records:** one JSON per flight in `eval_results/final_91f_20261130/rec_1km/` (§10, §7, Figure 4),
  `eval_results/emergency_dispatch_20261201/` (§4.2), `eval_results/final_extra_20261130/` (packet loss, severity,
  plots), `eval_results/final_t3t5_20261130/` (T3, Figure 12).

| Result | Log / records |
|---|---|
| Table 10.1, twin columns; Figure 4; Table 7.1 twin cells | `eval_results/final_91f_20261130/` |
| Table 10.1, `uavsim` columns | [TO FILL: b100, q3f, q3e archives] |
| §4.2 emergency dispatch | `eval_results/emergency_dispatch_20261201/` |
| §8 Q4 | `eval_results/uavsim_q4_20261129/` |
| §9.2 `uavsim` table | folders listed under it |

### 13.3 Reproducibility instructions

1. **Environment.** The organisers' machine (Ubuntu 22.04 x86-64, Docker, NVIDIA GPU) with their `uavsim`
   repository and Docker image of 24 Nov 2026. Clone our repository beside it at the hand-in tag.
2. **Run in `uavsim` (one command, from the host):**
   ```bash
   scripts/run_uavsim.sh
   ```
   It creates their container headless if missing, copies our tree into their `test/`, installs our one extra
   package, runs `uavsim up`, our runner, `uavsim down` and our checks, and prints their archive and our mission log.
   Defaults: their `test/params.yaml`, fleet 24, `forest_rescue.yaml` headless, `--duration 4200`. Options and the
   control panel (`scripts/uavsim_console.sh`) are in `docs/RUN_IN_UAVSIM.md`. Expected: the archive, a
   `mission_log/` that passes `tools/mission_log_check.py`, and the check summary (closest pair, longest sortie,
   landings). [TO FILL: note whether this one command has been run end-to-end on the organisers' machine.]
3. **Regenerate every twin number** (any machine with Python 3.13; about 6–7 h with 4 workers, estimate):
   ```bash
   python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
   ```
   ```bash
   bash eval_results/final_91f_20261130/harness/run.sh 4
   ```
   ```bash
   python3 eval_results/final_91f_20261130/summarise.py
   ```
   ```bash
   python3 docs/report/make_assets.py
   ```
   Expected: `table_s10.md`, `table_s7.md`, `table_fence.md`, `robustness.png` and this report's tables and figures,
   identical to the committed ones (a seed repeats exactly: 2 of 2 flights re-flown on the same tree gave identical
   records; 23 of 23 in the earlier batch).
4. **Tests and audits:** `python -m pytest -q`.
5. **Twin image (fallback):** `docker build -t cdawn .` then `scripts/run.sh console | tests | batch`. Digest:
   [TO FILL].

### 13.4 Demonstration video

[TO FILL: video link] — one line: the swarm forms its line in the organisers' 1 km world, a drone is switched off and
the line heals, an emergency region is marked and covered. Shot list: `docs/DEMO_VIDEO.md`.

---

## 14. Conclusion & Path to the Grand Finale

On the organisers' 1 km forest the pivot relay line found every site in every twin flight under every disturbance,
delivered 98.7 % of detection reports, healed every injected loss at R_COMM 100, and kept every hard constraint in 160
twin flights; in `uavsim` it flew [TO FILL: b100 / q3f summary]. The same code, with no branch on map size or
fleet, also flies the 500 m forest the organisers used before, and adapts its line to R_COMM, R_SAFE and T_MAX, which
is what an unseen finale scenario will test.

For the finale:
1. Re-fly the R_SAFE 15 fix (07 D262) and the emergency dispatch in `uavsim`.
2. More reports inside 10 s from beyond the line: deliver by hop-back or a short-lived relay rather than waiting for
   return.
3. Faster recovery: pre-position a spare near the gate so a bridge starts from the air.
4. Trace the 88 % report PDR at R_COMM 50.
5. Hardware path: the agents already speak MAVLink to ArduPilot and read a ROS 2 camera topic; the next step is a
   small Iris-class fleet with real radios, where the radio model's assumptions are measured rather than set.

---

## 15. References

[1] Y. Zeng, J. Xu and R. Zhang, "Energy minimization for wireless communication with rotary-wing UAV," *IEEE Trans.
Wireless Commun.*, vol. 18, no. 4, pp. 2329–2345, 2019.
[2] D. S. J. De Couto, D. Aguayo, J. Bicket and R. Morris, "A high-throughput path metric for multi-hop wireless
routing," in *Proc. ACM MobiCom*, 2003.
[3] K. Fall, "A delay-tolerant network architecture for challenged internets," in *Proc. ACM SIGCOMM*, 2003.
[4] Y. Zeng, R. Zhang and T. J. Lim, "Wireless communications with unmanned aerial vehicles: opportunities and
challenges," *IEEE Commun. Mag.*, vol. 54, no. 5, pp. 36–42, 2016.
[5] L. Gupta, R. Jain and G. Vaszkun, "Survey of important issues in UAV communication networks," *IEEE Commun.
Surveys Tuts.*, vol. 18, no. 2, pp. 1123–1152, 2016.
[6] İ. Bekmezci, O. K. Sahingoz and Ş. Temel, "Flying ad-hoc networks (FANETs): a survey," *Ad Hoc Networks*, vol. 11,
no. 3, pp. 1254–1270, 2013.
[7] S. Garrido-Jurado, R. Muñoz-Salinas, F. J. Madrid-Cuevas and M. J. Marín-Jiménez, "Automatic generation and
detection of highly reliable fiducial markers under occlusion," *Pattern Recognition*, vol. 47, no. 6,
pp. 2280–2292, 2014.
[8] ArduPilot Development Team, *ArduPilot / ArduCopter SITL*, ardupilot.org.
[9] N. Koenig and A. Howard, "Design and use paradigms for Gazebo, an open-source multi-robot simulator," in *Proc.
IEEE/RSJ IROS*, 2004.
[10] S. Macenski, T. Foote, B. Gerkey, C. Lalancette and W. Woodall, "Robot Operating System 2: design, architecture,
and uses in the wild," *Science Robotics*, vol. 7, no. 66, 2022.
[11] PUSHPAK Grand Challenge 2026 organisers, `uavsim` simulator and documentation (incl. `docs/LOGGING.md`), 2026.
[12] Team Hackatoons, Stage 1 proposal, PUSHPAK GC-1, 2026.
[TO FILL: check each reference's details before submission.]

---

## 16. Team & Contributions

| Member | Primary contribution |
|---|---|
| [TO FILL] | [e.g. autonomy and planning: line design, rotation, outer search] |
| [TO FILL] | [e.g. integration with `uavsim`: MAVLink, camera, runner, flights] |
| [TO FILL] | [e.g. communication model and fault recovery] |
| [TO FILL] | [e.g. evaluation, console and control panel] |
| [TO FILL] | [e.g. report and video] |

(The outer-search work merged on 28 Nov came from Harshit Aryan's branch; [TO FILL: confirm names and roles].)

---

## Stage 2 Submission Checklist

| | Deliverable | Notes |
|---|---|---|
| ☐ | Final source code | [TO FILL: tag / commit] |
| ☐ | Technical report (this document) | PDF |
| ☐ | Simulation logs | b100 archive + mission log; q3f, q3e |
| ☐ | Reproducibility instructions | §13.3, `docs/RUN_IN_UAVSIM.md` |
| ☐ | Demonstration video | [TO FILL: link] |

---

## Appendix A — Additional Results & Logs

- A.1 Full twin §10 table, all 8 profiles × R_COMM 50 / 100: `eval_results/final_91f_20261130/table_s10.md`.
- A.2 Full twin §7 table: `eval_results/final_91f_20261130/table_s7.md`.
- A.3 Geofence per flight: `eval_results/final_91f_20261130/table_fence.md`.
- A.4 Emergency dispatch before/after: `eval_results/emergency_dispatch_20261201/README.md`.
- A.5 Packet loss, severity, mid-flight BER jump: `eval_results/final_extra_20261130/` [TO FILL: re-flown versions].
- A.6 Evaluator settings sweep T3: `eval_results/final_t3t5_20261130/table_t3.md` [TO FILL: re-flown version].
- A.7 Our line against our earlier frontier design: `eval_results/final_t3t5_20261130/table_t5.md`.
- A.8 `uavsim` flight evidence: folders in §9.2.
