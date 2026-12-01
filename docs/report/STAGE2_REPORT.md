# Stage 2 Final Technical Report (source text)

> Source of the PDF. Build: `flight_metrics.py` → `make_assets.py` → `report_figures.py` → `fill_template.py` (all in
> `docs/report/`). `{{key}}` and `{{table:name}}` are filled from `docs/report/tables/`, so no `uavsim` number is typed
> here: `b.*` = the undisturbed hand-in flight, `d.*` = the disturbed flight, `f.*` = q3f, `e.*` = q3e. `[TO FILL: …]`
> needs a person. Lines starting with `>` are not printed.

---

## Cover

| | |
|---|---|
| Team Name | Hackatoons |
| Team ID / Registration No. | [TO FILL: as issued on techfest.org] |
| Institution / Organization | [TO FILL: institution] |
| Team Leader | [TO FILL: name · email · phone] |
| Members (up to 5) | [TO FILL: names] |
| Submission Date | 02 December 2026 |
| Track | GC-1 · UAV-X: Resilient BVLOS Swarm Challenge |

---

## 1. Abstract / Executive Summary

C-DAWN makes every drone a relay and a camera at once. A line of drones, anchored at the ground control station (GCS), turns about its base and sweeps the 1 km forest. Each drone computes its slot from GPS time. Battery rotation is a conveyor: a fresh drone enters at the GCS, every drone moves one slot outward, and the oldest flies home from the tip. Spare drones search beyond the line and replace lost ones.

**Organisers' simulator (`uavsim`).** Flight {{d.id}} (code `{{d.code}}`; versions in Table 13.1) took all four disturbance types in one mission: a 90 s GCS outage, the loss of a search drone and of the gate relay, 20 % packet loss and a new emergency region. It found {{d.sites}} of 10 sites and delivered {{d.in10}} images within 10 s, with {{d.rpdr}} % report delivery and {{d.conn}} % connectivity availability. Both losses healed, no drone left the geofence, and the closest pair was {{d.sep}} m against a 20 m limit. Undisturbed ({{b.id}}, `{{b.code}}`), {{b.in10}} of {{b.sites}} images arrived within 10 s.

**Twin, 160 flights, hand-in flight code.** All 10 sites were found in every flight, with no collision, separation breach, geofence exit or flat battery. Under combined disturbance at R_COMM 100 m: priority-weighted score 0.456 (0.481 undisturbed), report delivery 95.9 %, connectivity availability 71.7 %, and all 20 losses healed, in 504 s on average.

The novelty is a relay network whose coverage, separation and battery limits hold by construction. Disturbances cost report speed, not sites.

---

## 2. Introduction & Changes Since Stage 1

### 2.1 Mission recap

A GCS stands west of a 1000 m × 1000 m forest, beside 24 launch pads. Ten sites (two each of survivor, wreckage, tent, crate and signal fire), each marked by an ArUco plate, appear at random places over 30 minutes. Every Iris quadcopter carries one RGB camera and a 20-minute battery (T_MAX), must stay 20 m from every other drone (R_SAFE), and can talk only to radios within 100 m (R_COMM). Each find must reach the GCS, with its image, within 10 s. The far corner is 1.2 km from the GCS, so every report must hop through other drones. During the run the evaluators may switch drones off, silence the GCS, add bit errors or packet loss, mark emergency regions and change R_COMM, R_SAFE and T_MAX.

### 2.2 Summary of changes from Stage 1

Stage 1 was evaluated on our own simulator and a different problem (mountain valleys, a 4.2 km corridor, five to six drones). Its numbers are not comparable with Stage 2 and are not repeated.

| Change | Why |
|---|---|
| **Searchers and relays merged into one sweeping line** | With separate roles the searchers flew out of range: a route to the GCS for only 14–42 % of airborne time and almost no report within 10 s (Figure 16) |
| **Line pivots about the GCS** instead of translating north to south | A translating line must fold and unfold its connecting arm up to tenfold on 1 km, and covers 27–28 % of the area. The pivot covers 69 % |
| **Clock-slot conveyor** instead of per-drone battery swaps | The apron lands one drone at a time; independent swaps overran the battery. A clock schedule meets T_MAX by construction and needs no message to continue |
| **Separation by structure**, with reactive avoidance underneath | An early reactive design let two drones pass at 9.3 m in `uavsim`: ArduCopter needs 2–3 s to respond, and a 50 m radio gives 2.5 s of warning |
| **Outer search, bridges and emergency dispatch** for spare drones | The line alone does not reach the whole forest, and a lost relay must be replaced in the air |
| **Thermal, LiDAR and learned relay placement dropped** | The organisers' drone carries RGB only, and the radio rule on flat ground is a distance threshold, so there is no terrain shadow to learn |
| **Bridge to the standard autopilot simulator delivered** | Promised in Stage 1: the same agents now fly ArduPilot SITL over MAVLink and ROS 2 and write the organisers' log format |

---

## 3. Final System & Software Architecture

### 3.1 System architecture

- **Inputs.** The organisers' manifest (pads, GCS position, ports, camera topics) and `params.yaml`, re-read while flying. No world value is typed into the code; an automatic audit fails the build if one is.
- **GCS.** Designs the line for the current parameters, checks it before take-off, plans the outer search, monitors every drone, re-plans on events and writes the mission log.
- **Communication layer.** Every packet between drones and the GCS passes through our radio model (§5.1), so the communication results measure the radio and nothing else.
- **UAV agents.** Identical code on each drone: follow the clock slot, decode markers in the drone's own frames, send report then image, pass every setpoint through the safety filter.
- **Truth boundary.** The autonomy sees only its camera, its telemetry, the radio and the manifest. Importing the simulator's ground truth is blocked by a test.

**[Insert Figure 1: `figures/fig1_system_architecture.png`]**
*Figure 1. System architecture. Changed since Stage 1: one line of dual-role drones replaces searchers plus a relay spine; the GCS issues a clock schedule instead of per-drone tasks; `uavsim` replaces our own physics as the primary simulator.*

### 3.2 Software architecture

**[Insert Figure 2: `figures/fig2_software_modules.png`]**
*Figure 2. Modules and data flow. The upper four layers are the same code in both simulators; only the backend changes.*

- **Language and middleware.** Python 3.10 with ROS 2 Humble, pymavlink, OpenCV and NumPy inside the organisers' container, plus SciPy. The twin, console and batch tools use Python 3.13 (FastAPI, NumPy, SciPy; Three.js in the browser).
- **Interfaces.** One MAVLink link per drone in GUIDED mode (arm, take-off, setpoints, gimbal, land; RTL is refused in code). Camera frames come from the ROS 2 topic named in the manifest, stamped with capture time.
- **Evaluation.** One module computes every metric of §10 from logged events, for both simulators.
- **Tests.** 817 pass, 3 are skipped and 1 is an expected failure on the submitted commit, including the truth-boundary and no-hardcoding audits.
- **Operator console.** A web page that commands and shows either simulator (Figure 3).

**[Insert Figure 3: `figures/fig3_console_map.jpg`]**
*Figure 3. The operator console (code `9a820cc`), replaying `uavsim` flight q3f (code `91f002d`) from its log at T+26:28: the gate relay (UAV-9) is off and the line has no route to the GCS. (1) Switch off a drone, silence the GCS, add an emergency region. (2) Bit errors, packet loss and the live parameters. (3) Each disturbance, timed. (4) Drones, radio links and sites. (5) Live limit checks. (6) Every drone, with its own off switch. (7) Log, reports and the mission-log download. (8) Five of the six judged criteria; the tiles hold running values, and the final ones are in Table 10.1.*

### 3.3 Coordination scheme

**Hybrid: designed centrally, flown without messages.** The GCS designs the line, the rotation roster and the search lanes, and checks them before take-off. In flight each drone derives its position from GPS time and its roster entry alone. The GCS is needed only to change the plan. Stage 2 results support this choice:

- **The formation survives losing the GCS.** With its radio silent for 90 s the line flew on unchanged. The GCS planned again 0.3 ± 0.1 s after its radio returned (twin, 10 seeds). In `uavsim` {{d.id}} it resumed as the {{d.outage}} s outage ended, with no false loss alarm.
- **Decisions that need the whole picture stay central:** who takes a lost drone's turn, whether a setting can be flown at all, and which spare can reach an emergency region first.

---

## 4. Swarm Autonomy & Mission Planning

Results: Table 10.1, Figures 4 to 6, 12, 13 and 14.

### 4.1 Task allocation & coverage

**[Insert Figure 4: `figures/fig4_console_3d.jpg`]**
*Figure 4. The same replay in the console's 3D view 58 s later (T+27:26): the spare (UAV-20) has closed the gap and the whole line has a route to the GCS. Blue patches are the camera images on the ground. Two reports held during the break arrived late, so the last limit light is red.*

- **Pivot relay line** (Figures 4 and 5). Slot 1 is a fixed gate relay clear of the pads. The other slots lie on a ray that turns about the gate. Where the tip would leave the forest the whole ray shortens in proportion, so no pair of drones closes in. Slot spacing is 0.80–0.95 × R_COMM, chosen for the widest coverage that passes every check, so neighbours stay in radio range.
- **Sizing by analysis.** The designer computes slots, spacing, rotation period and fleet from the live parameters and the manifest. At R_COMM 100 m: 11 slots, 95 m apart, one step every 90.9 s, 14 drones in rotation, 69 % of the forest under the line's cameras. At R_COMM 50 m: 14 slots, 18 drones, 50 %.

**[Insert Figure 5: `figures/fig5_sweep.jpg`]**
*Figure 5. The line sweeping the forest and turning back: six frames, about two minutes apart, of `uavsim` flight b100 (code `35b0e74`) replayed in the console's cinema view. White: radio routes. Blue: camera images on the ground.*

**[Insert Figure 6: `figures/fig6_line_and_rotation.png`]**
*Figure 6. The relay line in `uavsim` flight {{b.id}}, from logged positions. (a) The drones on station at four moments; the dashed outline is the organisers' geofence. (b) Distance of every drone from the GCS. One line drone is highlighted over two sorties: it steps outward slot by slot, then flies home from the tip. Where the turning line meets the forest edge the whole line shortens together, which gives the repeated dips.*

- **Outer search.** The remaining drones fly full-battery lanes over the area the line never passes, on routes checked against the line for separation, battery, landing place and geofence. They report when back in range. A late wave repeats this after the last site can appear. In `uavsim` {{b.id}} the cameras had passed over {{b.cov15}} % of the forest after 15 minutes and {{b.cov}} % by the end (Figure 13).
- **Key parameters**, all in scenario files: search height 20 m (in `uavsim` frames, four of five tested markers decode in 86–99 % of frames at 20 m; decoding collapses by 25 m), separation buffer 5 m, landing budget 36.5 s and take-off cycle 19 s, both measured in `uavsim`.

### 4.2 Dynamic re-tasking & priority handling

- **New emergency region.** On the operator's mark the GCS raises the search belief there, turns the line early if every airborne drone can follow the turn safely, and looks for a spare whose checked route reaches the region before the line. In the twin (10 seeds each) a region marked at 900 s is first covered after **464 s** at R_COMM 50 m, against 1829 s before this dispatch was added. At R_COMM 100 m the line itself arrives first, after **546 s**, or **141 s** in the combined profile, where the region is nearer.
- **What `uavsim` shows.** In {{d.id}} (code `{{d.code}}`) the first drone came within 20 m of the region {{d.reg20}} s after the mark. In q3e, the same flight on code `35b0e74`, a dispatched spare did so after {{e.reg20}} s, against {{f.reg20}} s in q3f without dispatch. The hand-in code adds stricter geofence and climb-out checks; under them, in the twin, no spare beats the line to this region at R_COMM 100 m. Safety was kept and that speed-up given up (§11.2).
- **Priority.** Sites are weighted survivor 5, signal fire 4, wreckage 3, tent 2, crate 1 in the score. Coverage does not prefer a class, since a class is known only once the plate is decoded.
- **Live parameter changes.** A new R_COMM, R_SAFE or T_MAX re-runs the same designer. In `uavsim` Q2, T_MAX was cut from 20 to 10 minutes at 300 s: the line unwound, a shorter-period line took its place at 832.5 s, the longest sortie was 561.7 s against the new 600 s, and the closest pair 25.00 m.

### 4.3 Endurance & recharge management

- **Rotation by schedule.** The step period is the usable battery time (T_MAX less take-off, flight home, landing and reserve) divided by the number of slots, and never shorter than one landing plus one take-off. The tip drone, which has flown longest, climbs to the return layer and goes home; every other drone slides outward; a fresh one enters slot 1. An energy trigger remains as a backstop.
- **Battery model.** Rotary-wing power against speed [1], scaled to the Iris, normalised so that hover endurance equals T_MAX and floored at hover power, so no sortie can be planned longer than T_MAX.
- **Landing.** Each drone lands on its own pad or on a planned open-ground spot inside the geofence, two separations from any other. RTL is never used.
- **Result.** No flat battery. Longest sortie {{sortie}} s of 1200 s in 160 twin flights, {{b.sortie}} s in `uavsim` {{b.id}} and {{d.sortie}} s in {{d.id}}.

---

## 5. Resilient BVLOS Communication

Results: Table 10.1, Figures 7, 8, 9 and 10.

### 5.1 Communication model

- **Link.** A link exists only between radios within R_COMM (read live, capped at 100 m). Signal-to-noise ratio follows log-distance path loss with exponent 2.2, anchored at 10 dB at the edge of range; the bit-error rate is that of BPSK in white noise.
- **Errors.** The evaluators' bit-error rate adds independently: BER = 1 − (1 − BER_link)(1 − BER_slider). A packet of L bytes is lost with probability 1 − (1 − BER)^(8L). Their packet-loss setting drops that share of transmission attempts on top.
- **Capacity.** 2 Mbit/s per link, 2 ms processing per hop, up to four link-layer retries. Reports are 40 bytes, images 16 kB in 1 kB fragments. These values are assumptions, set in the scenario file.
- **Adaptation.** Each radio estimates its links' bit-error rate from its own acknowledged and failed attempts, then picks the fragment size and number of repeats for the delivery it needs.

### 5.2 Multi-hop relay & routing

- **Topology.** The line is a chain from the GCS outward, connected by construction while every slot is held. Outer-search drones join when in range.
- **Routing.** Shortest path by expected transmission count [2], hop-by-hop retries, and store-and-forward queues [3]: a report with no route waits on its drone instead of being lost.
- **Report first, image after.** A find counts as delivered only when its image is acknowledged, and is re-sent until then.
- **Measured (R_COMM 100 m).** Twin: report PDR 98.5 ± 2.4 %, 95.9 ± 3.6 % under combined disturbance. `uavsim`: {{b.rpdr}} % undisturbed ({{b.rpk}} packets), {{d.rpdr}} % in {{d.id}} ({{d.rpk}}). Median detection to image at the GCS: {{b.p50}} s and {{d.p50}} s.

### 5.3 Connectivity-aware planning

- The slot spacing is set by R_COMM, so every search slot is also a working relay hop.
- Every outer-search lane is planned with the point where the drone is back in range to deliver its finds.
- A hole in the chain is bridged by a spare, ordered 11 s after the loss in `uavsim` {{d.id}}.
- If no safe line exists at the given R_COMM, the designer flies the line of the nearest feasible range whose hops still close, or refuses to start and says why.

---

## 6. Autonomous Relay & Role Management

- **Roles follow position.** Every drone in the line relays, and every one beyond the gate also searches. The gate is relay only; spares are outer searchers or bridges. A drone's role changes with its slot at each conveyor step, with no negotiation.
- **Assignment is a roster.** The GCS computes which drone flies which launch turn. A drone that knows its turn knows its slot at every moment.
- **Planned departures break nothing.** The tip leaving for battery is the rotation itself, so the hand-over is made before the break.
- **Unplanned departures** are healed in this order: (1) the lost drone's later launch turns go to a spare at once; (2) a spare flies into the hole as a bridge, or takes the slot; (3) if no spare can, the turn becomes a pause, so the line keeps its GCS end intact and loses a slot at the far end instead.
- **Where decisions are made.** The GCS decides reassignments, since it alone knows the spares and the schedule. Each drone executes its slot and its own safety filter.
- **Measured.** 32 relay reallocations per flight at R_COMM 100 m, all planned when undisturbed, two unplanned under combined disturbance (twin). In `uavsim` {{d.id}} the lost search drone's next turn was handed over {{d.handover}} s after the loss and bridges were ordered {{d.bridge1}} s and {{d.bridge2}} s after the two losses. The number of drones with a route was back to 90 % of its earlier level after {{d.net1}} s and {{d.net2}} s (Figure 7).

---

## 7. Response to Injected Disturbances

**Table 7.1.** Response to each disturbance. Twin: R_COMM 100 m, 10 seeds per row, hand-in flight code; impact is the paired difference from the undisturbed flight on the same seed, mean with a bootstrap 95 % interval. Sites found did not change in any flight.

| Disturbance | Detection | Response / reconfiguration | Recovery time | Δ reports within 10 s (of 10) | Δ connectivity (points) |
|---|---|---|---|---|---|
| UAV failure: 1 drone switched off | Switch-off seen at once; silence judged by chain neighbours (§7.1) | Launch turn handed to a spare; bridge or slot refill; pause step if neither | 345 ± 451 s, 10 of 10 healed. `uavsim` {{d.id}}, two losses: {{d.rec}} s to the full line, {{d.net1}} and {{d.net2}} s to the route | {{fx.fail1.in10}} | {{fx.fail1.conn}} |
| 2 drones at once | As above | As above | 545 ± 517 s, 20 of 20 healed | {{fx.fail2.in10}} | {{fx.fail2.conn}} |
| 3 drones at once | As above | As above | 645 ± 461 s, 30 of 30 healed | {{fx.fail3.in10}} | {{fx.fail3.conn}} |
| Communication outage: GCS radio silent 90 s | Missing plan and beacon traffic | Line flies its schedule; reports queue on drones; GCS re-plans on return | 0.3 ± 0.1 s after the radio returns. `uavsim` {{d.id}}: at once | {{fx.gcs_outage.in10}} | {{fx.gcs_outage.conn}} |
| Packet loss: 20 % of attempts, every link | Each radio's own failed attempts | Routes avoid weak links; more retries; store-and-forward | No outage; median image delay +0.1 s | {{fx.loss_20.in10}} | {{fx.loss_20.conn}} |
| Bit errors: BER 1e-4, every link | As above | Smaller fragments, repeats | No outage; median image delay +0.3 s | {{fx.ber_1e-4.in10}} | {{fx.ber_1e-4.conn}} |
| New emergency task: region marked at 900 s | Operator's mark | Belief raised; line turns early if safe; spare sent if it beats the line | Region covered after 546 s. `uavsim` {{d.id}}: within 20 m after {{d.reg20}} s | {{fx.emergency.in10}} | {{fx.emergency.conn}} |
| All combined: bit errors, relay lost, region, searcher lost | As above | As above | 504 ± 266 s, 20 of 20 healed; region covered after 141 s | {{fx.combined.in10}} | {{fx.combined.conn}} |

### 7.1 Detection & diagnosis

- **Drone loss.** A drone is judged lost from silence by its chain neighbours, and only when a route to it should exist, so a searcher out of range raises no alarm. When the evaluators switch a drone off through the panel, the GCS issues that command itself and knows at once. In `uavsim`, Q1, Q2, q3f, b100 and q3e raised no false loss alarm.
- **GCS outage.** Silence while the GCS itself is down is not counted against the drones.
- **Link degradation** is measured per link from acknowledged and failed frames; routing, fragment size and image pacing follow it.
- **Battery fault.** A windowed CUSUM of measured drain against the model is a backstop.

### 7.2 Reconfiguration & recovery

- **Three clocks run after a loss.** The decision takes seconds (turn handed over, bridge ordered). The network heals in two to three minutes ({{d.net1}} s and {{d.net2}} s in {{d.id}}; Figure 8). The full line, with every slot held, takes longer, because it is restored in whole conveyor steps of 90.9 s.
- **Worst case.** At R_COMM 100 m every loss was healed, the slowest after 1454 s. At R_COMM 50 m, 4 of 20 losses in the two-loss profile and 6 of 30 in the three-loss profile left the line one slot short until its end. All sites were still found.
- **No disturbance broke a hard constraint** in any twin flight, nor in any disturbed `uavsim` flight except for the geofence exits before code `91f002d`, described in §8.

**[Insert Figure 7: `figures/fig7_disturbed_flight.png`]**
*Figure 7. `uavsim` flight {{d.id}}: four disturbance types in one mission. (a) Airborne drones and those with a route to the GCS. (b) Packets held in store-and-forward queues. (c) Closest airborne pair in each 15 s window, clipped at 80 m. Grey bands and dashed lines mark the injections.*

**[Insert Figure 8: `figures/fig8_relay_break.png`]**
*Figure 8. The gate relay is switched off at T+25:00 in `uavsim` flight q3f (code `91f002d`): logged positions and radio links. (b) The next drone in the rotation already holds the gate slot, but the line has moved out of its range. (d) The following drone and the spare have filled the two empty slots. The three drones still without a route are two outer searchers and one flying home.*

### 7.3 Robustness analysis

- **Degradation is gradual.** From 0 to 3 simultaneous losses, reports within 10 s fall from 7.2 to 6.1 of 10 and connectivity from 78.4 % to 71.4 %. Sites stay at 10 of 10 (Figures 9, 10).
- **20 % packet loss and BER 1e-4 cost** at most 0.3 s of median delay.

**[Insert Figure 9: `figures/fig9_paired_effects.png`]**
*Figure 9. Cost of each disturbance (twin, R_COMM 100 m): paired difference from the undisturbed flight on the same seed, mean and bootstrap 95 % interval, n = 10 per row. An interval reduced to its dot is narrower than the marker.*

**[Insert Figure 10: `figures/fig10_robustness.png`]**
*Figure 10. Performance against disturbance level (twin, 1 km, 24 drones). (a, b) Reports within 10 s and connectivity against simultaneous losses: dots are the 10 seeds, bars bootstrap 95 % intervals of the mean. All 10 sites were found in each of these 80 flights. (c) Empirical distribution of recovery time. (d) Bit errors from take-off, 5 seeds per point.*

- **Severe bit errors have a clear limit** (R_COMM 50 m). At BER 1e-2 every site is still found but no image arrives within 10 s. At 1e-1 from take-off no telemetry gets through and the swarm does not launch. A jump to 1e-1 at 1200 s leaves 4.8 ± 1.8 sites found at R_COMM 50 m and 5.2 ± 1.3 at 100 m; a 300 s pulse at R_COMM 50 m costs no site. None of these 40 flights had a hard-constraint event.

---

## 8. Safety & Collision Avoidance

- **Structural separation.** Search and outbound flight use the search layer (20 m); everything on the return layer, 25 m higher, flies toward the apron in trail. Outer-search drones cross above both. A drone changes layer only over the last slot and over its own pad. Among neighbouring pads one vertical movement happens at a time. Every slot pair is checked at rest and during every step before take-off.
- **Reactive layer underneath.** Closest-point-of-approach prediction for every airborne pair with a protection radius of at least R_SAFE and a deterministic vertical split. Every setpoint passes through it; a test enforces this.

**[Insert Figure 11: `figures/fig11_separation.png`]**
*Figure 11. Closest pair of airborne drones per flight, from every logged pose. (a) Twin, hand-in flight code: 160 flights, R_SAFE 20 m; the plan keeps 25 m. (b) Every completed or kept `uavsim` flight on the 1 km forest, oldest at the top, against the limit in force. The two breaches are explained below.*

- **Geofence.** Forest, corridor and GCS apron, as the organisers confirmed on 30 November. Planned points and legs stay 2 m inside; the safety layer keeps each drone's stopping point 1 m inside. **No drone left it at any pose in {{nfence}} twin flights, nor in `uavsim` q3f, b100 and q3e.** Earlier `uavsim` flights (code up to `81beeb5`) were planned against a box we had assumed before that message, and 8 to 16 drones crossed the confirmed outline beside the apron. Code `91f002d` fixed it.
- **No UAV without charge.** Sorties are capped by schedule below T_MAX. No drone exceeded the limit in any twin flight, nor in any `uavsim` flight but B.
- **Collision count: 0** in all 160 twin flights and all {{uav.n}} `uavsim` flights. Minimum separation: {{minsep}} m in the twin and {{uav.lo}}–{{uav.hi}} m in {{uav.ok}} `uavsim` flights at R_SAFE 20 m.

**Two early `uavsim` flights broke a limit. Both are reported in full.**

- **B (code `5439ba7`, 25 November): 1.04 m, no contact; longest sortie 3304 s.** A planner step stalled our runner for 32–48 s of wall time. After the stall it took its own delay for 11 dead autopilots and cut them off; seven hovered to the end of the run while the line flew past. The stall and the judgement were both fixed. The re-flight B2, with the same settings, kept 23.14 m with a longest sortie of 1161.4 s, and no later flight repeated the fault.
- **Q4 (code `1547526`, R_SAFE 15 m): 12.79 m.** After the line ended, two returning drones met at the apron entry. The end-of-mission waits now keep returning drones apart. On the hand-in flight code the twin holds 20.02 m at these settings (3 seeds, flown to the last landing). It has not been re-flown in `uavsim`, so R_SAFE 15 m on the submitted code is proven in the twin only.

---

## 9. Experimental Setup & Benchmark Scenarios

### 9.1 Simulation framework & configuration

**Table 9.1.** The two simulators. They run the same `gcs.py`, `agent.py`, planner and radio model.

| | `uavsim` (organisers', primary) | Twin (ours, for statistics) |
|---|---|---|
| Stack | Gazebo Harmonic, ArduPilot SITL, ROS 2 Humble; the organisers' Docker image of 24 Nov 2026 | Kinematic drones with measured acceleration, delay, take-off and landing times; 0.2 s step |
| World | `uavsim_forest_1000`: 1000 m × 1000 m, 1452 trees, GCS at x = −615 m, 24 pads | The same geometry |
| Fleet | 24 Iris with RGB gimbal camera | 24 |
| Parameters | `params.yaml`: R_COMM 100 m, R_SAFE 20 m, T_MAX 20 min, unless stated | The same |
| Repetitions | One flight per scenario, site layout seed 1734979148 | Seeds 1–10: take-off delays, site layout, time and victim of each loss |
| Duration | Until every drone is down (47 min simulated; 9 to 11 h of wall time) | 3500 s, past the last landing |
| Hardware | Workstation: 24 cores, 64 GB, RTX A4000; Docker only | Apple-silicon laptop, 4–6 parallel workers |
| Logs | Organisers' pose archive, unmodified; mission log in their JSON Lines format; our events | One record per flight; every pose judged against the geofence |

`uavsim` proves what depends on the aircraft: separation, flight times, landing and detection from rendered frames. The twin supplies repetitions. Table 9.3 shows how closely the two agree on the same site layout.

### 9.2 Scenarios evaluated

**Twin**, 1 km, 24 drones, seeds 1–10, at R_COMM 100 m and 50 m:

| ID | Description | #PoIs | #UAVs | Disturbances |
|---|---|---|---|---|
| baseline | undisturbed | 10 | 24 | none |
| fail1, fail2, fail3 | drone failures | 10 | 24 | 1, 2 or 3 random airborne drones switched off at once, at 450–1050 s |
| gcs_outage | comms outage | 10 | 24 | GCS radio silent for 90 s, from 450–1050 s |
| ber_1e-4 | bit errors | 10 | 24 | BER 1e-4 on every link from 300 s |
| loss_20 | packet loss | 10 | 24 | 20 % of transmission attempts lost on every link from 300 s |
| emergency | new task | 10 + region | 24 | region at (300, 300) marked at 900 s |
| combined | all at once | 10 + region | 24 | BER 1e-5 at 400 s, relay lost 450–900 s, region (200, −200) at 900 s, searcher lost 1050–1200 s |
| severity | bit-error curve | 10 | 24 | BER 1e-3, 1e-2, 1e-1 from 0 s, and 1e-1 from 1200 s (seeds 1–5) |
| settings | evaluator settings | 10 | 24 | R_COMM 40–100 m, R_SAFE 15–35 m, T_MAX 8–20 min (seeds 1–3; Appendix A.2) |

**Table 9.2. `uavsim`**, 1 km, 24 drones, one flight each, oldest first. Every value is recomputed from that flight's own pose archive and events. Outside fence: drones that left the outline confirmed on 30 November.

{{table:table_flights}}

P1 and P2 were commanded from our console; the other disturbances were injected from a file at fixed mission times. Q3 was planned with switch-offs, but its inject file named them wrongly and they were refused, so it counts as undisturbed. A start at R_COMM 40 m (Q0, code `352382e`) was refused before take-off. One further flight (q3r, code `81beeb5`) was stopped 1.5 h in to free the machine and is not used.

**Table 9.3.** Twin against `uavsim`, same site layout and settings, each pair on the same code unless stated.

| Quantity | Flight | Twin | `uavsim` |
|---|---|---|---|
| Sites found; within 10 s | A | 8; 6 | 8 (the same markers); 6 |
| Delivery time of the two late reports (s) | A | 195.4 and 594.8 | 194.8 and 594.8 |
| Sites found; within 10 s | B2 | 9; 9 | 9 (the same markers); 9 |
| Recovery time after a switch-off at 900 s (s) | P2 | 591.9 | 591.9 |
| Replacement line after the T_MAX cut, first step (s) | Q2 | 837.0 | 832.5 |
| Sites found; within 10 s | q3f | 9; 7 | 9; 7 |
| First drone within 20 m of the emergency region (mission s) | q3f | 1765 | 1765 |
| Recovery of the lost search slot (s) | q3f | 454.3 | 726.8 |
| Sites found; within 10 s | b100 (`35b0e74`) | 9; 7 | 9; 9 |

Two pairs disagree. The q3f search slot differs by three conveyor steps; the twin run of the same injections on the hand-in code gives 726.8 s. On b100 the twin delivered two images late that `uavsim` delivered within 10 s.

---

## 10. Results & Evaluation

**Table 10.1.** Official metrics, 1 km, 24 drones, R_COMM 100 m, R_SAFE 20 m, T_MAX 20 min. Twin: mean ± standard deviation over 10 seeds, hand-in flight code; baseline = `baseline`, under disturbance = `combined`. `uavsim`: one flight each, {{b.id}} on code `{{b.code}}` and {{d.id}} on `{{d.code}}`.

{{table:table10}}

**How to read it.** Completion time is our reading of the metric; a mission always lasts past the 30-minute appearance window. The organisers gave no formula for the priority score: ours weights each site by class, decays with time since it appeared (time constant 600 s) and credits a late report at 25 %. The emergency mark's plateless dummy survivor in the twin is excluded from both completion and score. Connectivity counts outer-search drones, which are out of range by design. Report latency is 0.2 s higher in the twin because it sends on a 0.2 s step. Recovery in `uavsim` lists both losses; 0 means the line was never short.

**Hard constraints.** In all {{n}} twin flights on the hand-in flight code (8 profiles, 2 ranges, 10 seeds) no drone ran out of charge (longest sortie {{sortie}} s of 1200 s) and none left the geofence. With no event in 160 flights, and treating flights as independent, the 95 % upper bound on the rate of any hard-constraint event is 1.9 % per flight. A further 93 flights (evaluator settings, packet loss, bit-error severity) also had none. The same holds for `uavsim` {{b.id}} and {{d.id}}: longest sorties {{b.sortie}} s and {{d.sortie}} s, {{b.fence}} and {{d.fence}} drones outside.

**[Insert Figure 12: `figures/fig12_trajectories.png`]**
*Figure 12. Trajectories of all 24 drones in two `uavsim` flights, from the organisers' pose log, with each site's outcome.*

**[Insert Figure 13: `figures/fig13_coverage.png`]**
*Figure 13. Coverage over time in `uavsim`. (a) Share of 10 m cells that have been inside a nadir camera image (62 m × 47 m at the 20 m search height). (b) When each cell was first seen. This is geometric coverage; a plate must also be visible and decoded.*

**[Insert Figure 14: `figures/fig14_sites.png`]**
*Figure 14. Every site in two `uavsim` flights: when it appeared, when it was detected, and the time from detection to its image at the GCS. Site 2 was missed in both (§11.2).*

**[Insert Figure 15: `figures/fig15_camera_frames.png`]**
*Figure 15. One decoded frame per site class from the b100 mission log (code `35b0e74`), cropped around the plate. The outline is the marker found in the drone's own image.*

Appendix A.1 has every profile. At R_COMM 50 m every flight found all sites; reports within 10 s: 5.6 ± 1.5 undisturbed, 4.7 ± 1.4 combined; connectivity 83.0 %, 76.1 %.

---

## 11. Discussion

### 11.1 Strengths

- **Completion is robust.** 10 of 10 sites in each of 160 twin flights, whatever the disturbance. The cost falls on report speed and connectivity.
- **Separation is designed in.** The checked schedule kept 22.3 m or more in all 160 twin flights at R_SAFE 20 m. Our earlier reactive design broke 20 m in 19 of 20 (Figure 16).
- **The network degrades and returns.** After each loss in {{d.id}} the route to the GCS came back within three minutes, and queued packets then drained (Figure 7).
- **Two simulators, close agreement.** In each of the four flights compared for it (Table 9.3) both simulators found the same number of sites, and several event times agree to the second; the table also lists where they differ.
- **Honest refusal.** A setting that cannot be flown safely is refused with its reason (R_COMM 40 m with R_SAFE 35 m), or flown as the nearest feasible line.

### 11.2 Limitations & failure cases

- **A site can appear just behind the line.** Site 2 appeared 12 s after a line drone had passed it at 37 m, at 29 minutes, in the south-west corner. No drone came within 45 m of it again, so it was missed in both b100 and q3f. The late search wave does not revisit cells the line has already swept.
- **Not every report arrives within 10 s.** 7.2 ± 0.8 of 10 in the twin at R_COMM 100 m, 5.6 ± 1.5 at 50 m. Outer-search drones find sites beyond radio range and deliver them when back in range.
- **The last safety fixes cost some speed.** The climb-out and bridge-leg checks in the hand-in code lowered reports within 10 s from 7.4 to 7.2 and slowed healing under combined disturbance from 382 s to 504 s at R_COMM 100 m, while raising connectivity from 75.5 % to 78.4 % and the closest pair from 22.26 m to 24.38 m (undisturbed values unless stated). Emergency dispatch no longer beats the line at R_COMM 100 m. We chose the margin.
- **Recovering the full line takes minutes.** A spare must take off, climb and reach the hole under the one-at-a-time apron rule.
- **Report delivery at R_COMM 50 m is 89 %.** About one report packet in nine is never delivered, though every site is still reported. The mechanism is not yet traced.
- **Weak settings.** T_MAX 8 minutes at R_COMM 50 m finds 1.7 sites, R_COMM 40 m finds 3.3, R_SAFE 25 m at R_COMM 50 m finds 5.0; all with no hard-constraint event (Appendix A.2).
- **One `uavsim` flight per scenario**, on one site layout: each takes 9 to 11 hours. Spread comes from the twin.
- **Code versions.** The disturbed flight q3f flew `91f002d`, {{b.id}} `{{b.code}}` and q3e `35b0e74`; each has the fence fix but not the later climb-out and bridge-leg fixes. §13.1 lists what differs.
- **Known breaches.** Flights B and Q4 (§8).

---

## 12. Innovation & Technical Merit

**[Insert Figure 16: `figures/fig16_design_comparison.png`]**
*Figure 16. The final design against our own earlier one (separate searchers and relays, reactive avoidance) on the same seeds 1–5 (twin, 1 km, 24 drones; line on the hand-in flight code, earlier design on `81beeb5`). Large markers are means, small dots single flights. Closest approach of the earlier design: 2.38 m.*

1. **A relay chain that is also the search pattern.** Relay chains for UAV networks are established [4–6]. Making the chain itself the coverage sweep, and turning it about the GCS on a ray that shortens in proportion at the boundary, gives search, multi-hop connectivity and separation from one geometry.
2. **Conveyor rotation on a shared clock.** Battery rotation is one synchronous outward step. No handshake, no crossing paths, and the endurance limit met by the schedule.
3. **Separation that does not depend on reaction time.** Layers and one-way flows, checked before take-off, because a 50–100 m radio gives too little warning for avoidance with real autopilot response.
4. **A designer that knows what it cannot do.** It states what the fleet can hold at the given R_COMM, R_SAFE and T_MAX, and degrades or refuses openly.
5. **Dispatch by arrival time.** A spare is sent to an emergency region only if its checked route gets there before the line.
6. **Evidence that can be audited.** One code base in two simulators, a tested truth boundary, and every data figure and the main results tables built from the records by script.

**What the evidence shows.** Against the earlier design at R_COMM 100 m, undisturbed: sites 7.2 → 10.0, reports within 10 s 0.2 → 7.4, connectivity 41.6 % → 78.4 %, separation breaches per flight 4.2 → 0 (seeds 1–5). The system builds on the rotary-wing energy model [1], ETX routing [2], delay-tolerant forwarding [3], ArUco markers [7], ArduPilot [8], Gazebo [9] and ROS 2 [10].

---

## 13. Reproducibility

### 13.1 Final source code

- **Repository:** [TO FILL: link or archive name], tag [TO FILL: tag], commit `9a820cc` or a later commit that changes only documents and evidence.
- **Structure:** `cdawn/` code, `scenarios/` world and policy values, `scripts/` run scripts, `tools/` checks, `tests/`, `web/` console, `eval_results/` the flight records, `docs/`.
- **Dependencies:** `requirements.txt` (twin, console), `requirements-uavsim.txt` (SciPy, inside the organisers' container), `Dockerfile`. **Licence:** [TO FILL: licence].

**Table 13.1.** Exact code behind each result.

| Commit | What it is | Results |
|---|---|---|
| `9a820cc` | Submitted. Differs from `28a8ae8` only in the console and replay tool | Test suite |
| `28a8ae8` | Hand-in flight code; its `cdawn/` and `scenarios/` are identical to `747332d` | [TO FILL: `uavsim` hand-in log, when it lands] |
| `747332d` | The same flight code, as flown in the twin | Table 7.1, Table 10.1 (twin), Figures 9, 10, 11a and 16, Appendix A |
| `35b0e74` | Before the climb-out and bridge-leg checks; has emergency dispatch | `uavsim` b100 of 30 Nov, q3e |
| `91f002d` | Geofence fix; before emergency dispatch | `uavsim` q3f |

### 13.2 Simulation logs

Each run has the organisers' archive, unmodified, and beside it `<archive>_mission_log/` with `mission.jsonl` (kinds `mission`, `report`, `comms`, `command`), the image behind each report and a README. `tools/mission_log_check.py` passes on b100 and q3f.

| Result | Log |
|---|---|
| Table 10.1 and figures, undisturbed flight {{b.id}} | `{{b.archive}}`, SHA-256 `{{b.sha}}…` |
| Table 10.1 and figures, disturbed flight {{d.id}} | `{{d.archive}}`, SHA-256 `{{d.sha}}…` |
| §4.2, q3e (stopped at 29 min) | `{{e.archive}}`, SHA-256 `{{e.sha}}…` |
| Other flights of Table 9.2 | archive names and sums in `eval_results/uavsim_*/` |
| Twin: Tables 7.1, 10.1, A.1; Figures 9–11 | `eval_results/climbout_fix_20261201/gate34_747332d/` |
| Twin: packet loss, severity, settings (A.2) | `eval_results/final_rerun_747332d_20261201/` |
| Earlier design (Figure 16) | `eval_results/final_t3t5_20261130/rec_t5/` |
| Emergency dispatch, R_COMM 50 m | `eval_results/climbout_fix_20261201/gate34_747332d/gate4_emergency_vs_91f002d.txt` |

### 13.3 Reproducibility instructions

1. **Environment.** Ubuntu x86-64 with Docker, the organisers' `meity_grand_challenge` repository and image (24 Nov 2026). Clone this repository at the tag.
2. **Fly in `uavsim`**, one command from the host:
   ```bash
   scripts/run_uavsim.sh --their-repo ~/meity_grand_challenge --detach
   ```
   It copies our tree into their `test/`, installs SciPy beside their packages, runs `uavsim up`, our runner, `uavsim down` and our checks. Expected: their archive, a mission log that passes `mission_log_check.py`, and a summary of closest pair, longest sortie and landings. A flight takes 9 to 11 h. Each step is one our flights ran; the single command has been tested only with a stand-in simulator. Options and the control panel: `docs/RUN_IN_UAVSIM.md`.
3. **Twin environment** (Python 3.13):
   ```bash
   python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
   ```
4. **Re-fly the twin batches.** The scripts in `eval_results/climbout_fix_20261201/harness/` (`run_gate3c.sh`, 160 flights) and `eval_results/final_rerun_747332d_20261201/harness/` (`run.sh`, 93 flights); their READMEs give the set-up. A seed repeats exactly: 13 of 13 flights re-flown with logging on matched every metric.
5. **Regenerate the data figures and main results tables** from the records (needs matplotlib, and the run archives for the first line):
   ```bash
   python3 docs/report/flight_metrics.py
   python3 docs/report/make_assets.py
   python3 docs/report/report_figures.py
   ```
6. **Tests and audits:** `python -m pytest -q`. **Docker fallback (twin and console):** `docker build -t cdawn .`, then `scripts/run.sh console`. Image digest: [TO FILL: digest].

### 13.4 Demonstration video

[TO FILL: video link]. The swarm forms its line in the organisers' 1 km world, loses a search drone and the gate relay, and recovers, recorded from `uavsim` flight q3f.

---

## 14. Conclusion & Path to the Grand Finale

A line of drones that searches and relays at once, rotated by a clock, found every site in 160 twin flights in eight profiles, seven of them disturbed, and kept every hard constraint. In the organisers' simulator it took an outage, two losses, packet loss and a new region in one flight, found {{d.sites}} of 10 sites and recovered from each. The designer reads its world from the manifest and its limits from `params.yaml`, so an unseen scenario changes its inputs, not its code.

For the finale, in order of value:

1. **Revisit swept cells in the late wave**, which closes the one way a site was missed in `uavsim`.
2. **More reports within 10 s:** a short relay hop for outer-search finds instead of waiting for the return.
3. **Faster recovery:** hold one spare airborne near the gate.
4. **Regain dispatch at R_COMM 100 m** under the stricter climb-out and geofence checks, and re-fly R_SAFE 15 m in `uavsim`.
5. **Trace the 89 % report delivery at R_COMM 50 m.**
6. **Hardware.** The agents already speak MAVLink to ArduPilot and read a ROS 2 camera topic. The next step is a small fleet with real radios, where the link model's assumptions are measured instead of set.

---

## 15. References

[1] Y. Zeng, J. Xu and R. Zhang, "Energy minimization for wireless communication with rotary-wing UAV," *IEEE Trans. Wireless Commun.*, vol. 18, no. 4, pp. 2329–2345, 2019.

[2] D. S. J. De Couto, D. Aguayo, J. Bicket and R. Morris, "A high-throughput path metric for multi-hop wireless routing," in *Proc. ACM MobiCom*, 2003, pp. 134–146.

[3] K. Fall, "A delay-tolerant network architecture for challenged internets," in *Proc. ACM SIGCOMM*, 2003, pp. 27–34.

[4] Y. Zeng, R. Zhang and T. J. Lim, "Wireless communications with unmanned aerial vehicles: opportunities and challenges," *IEEE Commun. Mag.*, vol. 54, no. 5, pp. 36–42, 2016.

[5] L. Gupta, R. Jain and G. Vaszkun, "Survey of important issues in UAV communication networks," *IEEE Commun. Surveys Tuts.*, vol. 18, no. 2, pp. 1123–1152, 2016.

[6] İ. Bekmezci, O. K. Sahingoz and Ş. Temel, "Flying ad-hoc networks (FANETs): a survey," *Ad Hoc Networks*, vol. 11, no. 3, pp. 1254–1270, 2013.

[7] S. Garrido-Jurado, R. Muñoz-Salinas, F. J. Madrid-Cuevas and M. J. Marín-Jiménez, "Automatic generation and detection of highly reliable fiducial markers under occlusion," *Pattern Recognition*, vol. 47, no. 6, pp. 2280–2292, 2014.

[8] ArduPilot Development Team, "ArduPilot and ArduCopter SITL documentation," ardupilot.org, 2026.

[9] N. Koenig and A. Howard, "Design and use paradigms for Gazebo, an open-source multi-robot simulator," in *Proc. IEEE/RSJ IROS*, 2004, pp. 2149–2154.

[10] S. Macenski, T. Foote, B. Gerkey, C. Lalancette and W. Woodall, "Robot Operating System 2: design, architecture, and uses in the wild," *Science Robotics*, vol. 7, no. 66, eabm6074, 2022.

[11] PUSHPAK Grand Challenge 2026 organisers, `uavsim` simulator and documentation, 2026.

---

## 16. Team & Contributions

| Member | Primary contribution |
|---|---|
| [TO FILL: name] | [TO FILL: role] |
| [TO FILL: name] | [TO FILL: role] |
| [TO FILL: name] | [TO FILL: role] |
| [TO FILL: name] | [TO FILL: role] |
| [TO FILL: name] | [TO FILL: role] |

---

## Stage 2 Submission Checklist

| | Deliverable | Notes |
|---|---|---|
| ☐ | Final source code | Commit `9a820cc`, tag [TO FILL: tag]; Table 13.1 |
| ☐ | Technical report (this document) | PDF |
| ☐ | Simulation logs | Archives and mission logs of §13.2 |
| ☐ | Reproducibility instructions | §13.3, `docs/RUN_IN_UAVSIM.md` |
| ☐ | Demonstration video | [TO FILL: link]; two losses and their recovery |

---

## Appendix A — Additional Results & Logs

**Table A.1.** Every twin profile at both ranges: 1 km, 24 drones, 10 seeds per row, code `747332d`. Mean ± standard deviation; closest pair is the minimum; "not" counts losses the line did not refill before its end; all 10 sites were found in every flight; events are collisions, separation breaches, geofence exits, flat batteries and sorties over T_MAX.

{{table:tableA1}}

**Table A.2.** Evaluator settings, one or two changed at a time: undisturbed, seeds 1–3, code `747332d`. At R_COMM 40 m the designer flies the nearest feasible line.

{{table:tableA2}}

**Pointers.** Per-flight records, pose judgements and harnesses: `eval_results/climbout_fix_20261201/` and `eval_results/final_rerun_747332d_20261201/`. `uavsim` evidence: `eval_results/uavsim_*`. Numbers and tables of this report: `docs/report/tables/`.
