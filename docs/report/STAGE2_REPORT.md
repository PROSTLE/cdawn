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
| Members (up to 5) | Harshit Aryan, Aryan Kalra, Param Vansh Singh, Aashman Biyani |
| Submission Date | 02 December 2026 |
| Track | GC-1 · UAV-X: Resilient BVLOS Swarm Challenge |

---

## 1. Abstract / Executive Summary

Searching a disaster area beyond radio range means finding survivors and reporting them within seconds while batteries run down, links fail and aircraft are lost. We present C-DAWN, a 24-drone swarm in which one line of drones both searches and relays. Anchored at the ground control station (GCS), it sweeps a 1 km forest like a clock hand. Fresh drones enter at its base, each steps outward on a shared clock, and the one longest in the air flies home. Spares search the remaining area and replace lost drones.

**In 80 flights of the submitted flight code in our calibrated twin**, every site was found, with no collision, separation breach, geofence exit or flat battery. Under combined disturbance, completion was 100 %, the priority-weighted score 0.456 (0.481 undisturbed), packet delivery of reports 95.9 %, connectivity availability 71.7 % and mean recovery time 504 s, with all 20 lost drones recovered. **In `uavsim`, the organisers' simulation environment**, the undisturbed flight on the submitted flight code ({{b.id}}) found {{b.sites}} of 10 sites, had connectivity availability of {{b.conn}} %, never broke its relay chain in {{b.nline}} logged line positions, and delivered {{b.in10}} of {{b.sites}} finds, with images, within 10 s (median {{b.p50}} s). Into flight {{d.id}}, on the same code, we injected a GCS outage, two drone losses, 20 % packet loss and a new emergency region; it found {{d.sites}} of 10 sites, delivered all {{d.in10}} finds with images within 10 s, sent a spare that reached the new region {{d.reg20}} s after it was marked, and kept {{d.sep}} m separation (limit 20 m).

The novelty is one moving formation that searches, relays, separates and rotates batteries together. Disturbances delayed reports but did not stop the mission.

**Table 1.1.** Results by judged criterion. `uavsim`: {{b.id}} undisturbed, {{d.id}} with all four disturbance types. Twin: 80 flights, eight profiles.

| Criterion | `uavsim` (organisers' simulator) | Twin |
|---|---|---|
| Mission completion (25 %) | {{b.sites}} of 10 sites undisturbed, {{d.sites}} of 10 disturbed; mean location error {{b.geo}} m and {{d.geo}} m; no false report | 10 of 10 sites in all 80 flights |
| Communication resilience (25 %) | Connectivity availability {{b.conn}} %, relay chain never broken; {{b.in10}} of {{b.sites}} finds with image within 10 s, median {{b.p50}} s. Disturbed: {{d.conn}} %, {{d.in10}} of {{d.sites}}, {{d.p50}} s | Report delivery 98.5 %, combined disturbance 95.9 % |
| Relay and role management (20 %) | {{b.re}} relay hand-overs, all planned; a lost drone's turn reassigned in {{d.handover}} s | 32 per flight; two unplanned under combined disturbance |
| Fault recovery (15 %) | Route restored {{d.net1}} s and {{d.net2}} s after two losses; GCS resumed at once; no false alarm | All 80 lost drones replaced |
| Safety (10 %) | 0 collisions, 0 geofence exits, 0 flat batteries; closest pair {{b.sep}} m and {{d.sep}} m | 0 hard-constraint events; closest pair {{minsep}} m |
| Innovation (5 %) | One formation searches, relays, separates and rotates | Against our earlier design: reports in time 0.2 → 7.4 of 10, breaches 4.2 → 0 per flight |

---

## 2. Introduction & Changes Since Stage 1

### 2.1 Mission recap

Find ten sites in a forest, with drones that can stay up for only 20 minutes and talk over only 100 m, and get every find back to base in seconds. A ground control station stands west of a 1000 m × 1000 m forest, beside 24 launch pads. The sites (two each of survivor, wreckage, tent, crate and signal fire) carry ArUco plates and appear at random places over 30 minutes. Each Iris quadcopter has one RGB camera and a 20-minute battery (T_MAX), must stay 20 m from every other drone (R_SAFE) and can talk only to radios within 100 m (R_COMM). A find counts as on time if it reaches the GCS, with its image, within 10 s. The far corner is 1.2 km away, so reports must hop from drone to drone. During the run the evaluators may switch drones off, silence the GCS, add bit errors or packet loss, mark emergency regions and change R_COMM, R_SAFE and T_MAX.

### 2.2 Summary of changes from Stage 1

Stage 1 was a different problem, evaluated on our own simulator: mountain valleys, a 4.2 km corridor and five to six drones. Its numbers cannot be compared with Stage 2 and are not repeated here. These are the changes that matter:

| Change | Why |
|---|---|
| **Searchers and relays merged into one sweeping line** | With separate roles the searchers flew out of range: a route to the GCS for only 37–42 % of airborne time and almost no report within 10 s (Figure 16) |
| **Line pivots about the GCS** instead of translating north to south | On 1 km, a line that moves sideways must stretch its connecting arm up to tenfold, and covers 27–28 % of the area. The pivot covers 69 % |
| **Clock-slot conveyor** instead of per-drone battery swaps | Only one drone can land at a time, so independent swaps overran the battery. A clock schedule meets T_MAX by construction and needs no message to continue |
| **Separation by structure**, with reactive avoidance underneath | An early reactive design let two drones pass at 9.3 m in `uavsim`: ArduCopter needs 2–3 s to respond, so reacting alone is not enough |
| **Outer search, bridges and emergency dispatch** for spare drones | The line alone does not reach the whole forest, and a lost relay must be replaced in the air |
| **Thermal, LiDAR and learned relay placement dropped** | The organisers' drone carries only an RGB camera, and on flat ground radio range is a simple distance, so there is no terrain shadow to learn |
| **Bridge to the standard autopilot simulator delivered** | Promised in Stage 1: the same agents now fly ArduPilot SITL over MAVLink and ROS 2 and write the organisers' log format |

---

## 3. Final System & Software Architecture

### 3.1 System architecture

The GCS plans, the drones fly, and everything between them passes through a modelled radio (Figure 1).

- **Inputs.** The organisers' manifest (pads, GCS position, ports, camera topics) and `params.yaml`, re-read while flying. No world value is typed into the code; an automatic audit fails the build if one is.
- **GCS.** Designs the line for the current parameters, checks it before take-off, plans the outer search, monitors every drone, re-plans on events and writes the mission log.
- **Communication layer.** Every packet between drones and the GCS passes through our radio model (§5.1). There is no side channel, so the communication results measure the radio alone.
- **UAV agents and sensing payload.** Every drone runs identical code. It follows its clock slot, looks for markers in its own RGB camera frames, sends a report and then the image, and passes every movement command through the safety filter.
- **Truth boundary.** The autonomy sees only its camera, its telemetry, the radio and the manifest. Importing the simulator's ground truth is blocked by a test.

**[Insert Figure 1: `figures/fig1_system_architecture.png`]**
*Figure 1. System architecture. Changed since Stage 1: one line of dual-role drones replaces searchers plus a relay spine; the GCS issues a clock schedule instead of per-drone tasks; `uavsim` replaces our own physics as the primary simulator.*

### 3.2 Software architecture

**[Insert Figure 2: `figures/fig2_software_modules.png`]**
*Figure 2. Modules and data flow. The upper four layers are the same code in both simulators; only the backend changes.*

- **Language and middleware.** Python 3.10 with ROS 2 Humble, pymavlink, OpenCV and NumPy inside the organisers' container, plus SciPy. The twin, console and batch tools use Python 3.13 (FastAPI, NumPy, SciPy; Three.js in the browser).
- **Interfaces.** One MAVLink link per drone in GUIDED mode (arm, take-off, setpoints, gimbal, land; RTL is refused in code). Camera frames come from the ROS 2 topic named in the manifest, stamped with capture time.
- **Evaluation.** One module computes every metric of §10 from logged events, for both simulators, so the two are scored alike.
- **Tests.** 817 automated tests pass, with no failures. They include two audits that run every time: one blocks any use of the simulator's ground truth, the other blocks any world value typed into the code (§13.3).
- **Operator console.** One web page shows and commands either simulator: the evaluators' control panel (Figure 3).

**[Insert Figure 3: `figures/fig3_console_map.jpg`]**
*Figure 3. The operator console (commit `9a820cc`), replaying `uavsim` flight q3h (commit `28a8ae8`) from its log at T+25:48: the gate relay (UAV-9) is off, the line has no route to the GCS and the spare UAV-23 is taking off. (1) Switch off a drone, silence the GCS, add an emergency region. (2) Bit errors, packet loss and the live parameters. (3) Each disturbance, timed. (4) Drones, radio links and sites. (5) Live limit checks. (6) Every drone, with its own off switch. (7) Log, reports and the mission-log download. (8) Five of the six judged criteria; the tiles hold running values, and the final ones are in Table 10.1.*

### 3.3 Coordination scheme

**Hybrid: planned centrally, flown independently.** Before take-off the GCS designs the line, the rotation roster and the search lanes, and checks them all. In flight, each drone works out where it should be from GPS time and its own roster entry, with no message needed. The GCS is needed only to change the plan. Our Stage 2 results support this choice:

- **The formation survives losing the GCS.** With its radio silent for 90 s the line flew on unchanged. The GCS planned again 0.2 s after its radio returned, in all 10 seeds (twin). In `uavsim` {{d.id}} it resumed as the {{d.outage}} s outage ended, with no false loss alarm.
- **Decisions that need the whole picture stay central:** who takes a lost drone's turn, whether a setting can be flown at all, and which spare can reach an emergency region first.

---

## 4. Swarm Autonomy & Mission Planning

One line searches and relays; spare drones search the rest (Table 10.1, Figures 4–6, 12–14).

### 4.1 Task allocation & coverage

**[Insert Figure 4: `figures/fig4_console_3d.jpg`]**
*Figure 4. The same replay in 3D, 44 s later (T+26:32): the spare (UAV-23) has closed the gap and the whole line has a route. All six reports so far reached the GCS within 10 s.*

- **Pivot relay line** (Figures 4 and 5). The first slot, the gate relay, is fixed. The others lie on a straight line that turns about it. Where the tip would leave the forest, the whole line shortens in proportion, so no two drones close in. Slots are 0.80–0.95 × R_COMM apart, within radio range; the designer picks the widest coverage that passes every check.
- **Sizing by analysis.** Nothing is tuned by hand: the designer computes slots, spacing, rotation period and fleet from the live parameters and the manifest. At R_COMM 100 m this gives 11 slots 95 m apart, one step every 90.9 s and 14 drones in rotation, with 69 % of the forest under the line's cameras.

**[Insert Figure 5: `figures/fig5_sweep.jpg`]**
*Figure 5. The line sweeps and turns back: `uavsim` flight {{b.id}}, the hand-in log (commit `{{b.code}}`), replayed in the console, about two minutes per frame. White: radio routes. Blue: camera images on the ground.*

**[Insert Figure 6: `figures/fig6_line_and_rotation.png`]**
*Figure 6. The relay line in `uavsim` flight {{b.id}}, from logged positions. (a) The drones on station at four moments; the dashed outline is the organisers' geofence. (b) Distance of every drone from the GCS. One line drone is highlighted over two sorties: it steps outward slot by slot, then flies home from the tip. Where the turning line meets the forest edge the whole line shortens together, which gives the repeated dips.*

- **Outer search.** The remaining drones each spend a full battery on the area the line never reaches, on routes checked in advance for separation, battery, landing place and geofence. They report as soon as they are back in range. A late wave searches again after the last site can appear. In `uavsim` {{b.id}} the cameras had passed over {{b.cov15}} % of the forest after 15 minutes and {{b.cov}} % by the end (Figure 13).
- **Key parameters**, all in scenario files: search height 20 m (in `uavsim` frames, four of five tested markers decode in 86–99 % of frames at 20 m; decoding collapses by 25 m), separation buffer 5 m, landing budget 36.5 s and take-off cycle 19 s, both measured in `uavsim`.

### 4.2 Dynamic re-tasking & priority handling

- **New emergency region.** When the operator marks one, the GCS raises its search priority, turns the line early if every airborne drone can follow the turn safely, and sends a spare if its checked route gets there before the line. In the twin (10 seeds each) the line itself arrives first: a region marked at 900 s is covered after **546 s**, or after **141 s** in the combined profile, where it is nearer.
- **What `uavsim` shows.** On the hand-in code ({{d.id}}) the GCS sent a spare 199 s after the mark, as soon as its checked route beat the line, and the first drone came within 20 m of the region {{d.reg20}} s after the mark, against {{f.reg20}} s in q3f (code `91f002d`, no dispatch). In q3e (code `35b0e74`, looser climb-out checks) a spare got there after {{e.reg20}} s. The hand-in code's stricter geofence and climb-out checks make a passing route rarer: in its twin rehearsal no spare beat the line, so the gain is real but not guaranteed (§11.2).
- **Priority.** The score weights survivors 5, signal fires 4, wreckage 3, tents 2 and crates 1. The search itself cannot favour a class, because a site's class is known only once its plate is read.
- **Live parameter changes.** A new R_COMM, R_SAFE or T_MAX re-runs the same designer. In `uavsim` Q2, T_MAX was cut from 20 to 10 minutes at 300 s: the line unwound, a shorter-period line took its place at 832.5 s, the longest sortie was 561.7 s against the new 600 s, and the closest pair 25.00 m.

### 4.3 Endurance & recharge management

- **Rotation by schedule.** The line never stops for batteries. At each step the tip drone, which has flown longest, climbs to the return layer and goes home; every other drone slides one slot outward; a fresh one enters slot 1. The step period is the usable battery time (T_MAX less take-off, flight home, landing and reserve) divided by the number of slots, and never shorter than one landing plus one take-off. An energy trigger remains as a backstop.
- **Battery model.** Rotary-wing power against speed [1], scaled to the Iris, normalised so that hover endurance equals T_MAX and floored at hover power, so no sortie can be planned longer than T_MAX.
- **Landing and recharge.** Each drone lands on its own pad, or on a planned open-ground spot inside the geofence two separations from any other, and is ready for its next turn after a battery swap (90 s, an assumption). The autopilot's return-to-launch (RTL) is never used.
- **Result.** No battery ran flat. Longest sortie {{sortie}} s of 1200 s in {{n}} twin flights, {{b.sortie}} s in `uavsim` {{b.id}} and {{d.sortie}} s in {{d.id}}.

---

## 5. Resilient BVLOS Communication

The line is also the radio network: holding the formation holds the link, and what cannot be sent now is kept and sent later. Results: Table 10.1, Figures 7 to 10.

### 5.1 Communication model

- **Link.** A link exists only between radios within R_COMM (read live, capped at 100 m). Signal-to-noise ratio follows log-distance path loss with exponent 2.2, anchored at 10 dB at the edge of range; the bit-error rate is that of BPSK in white noise.
- **Errors.** The evaluators' bit-error rate is added independently: BER = 1 − (1 − BER_link)(1 − BER_slider), and a packet of L bytes is lost with probability 1 − (1 − BER)^(8L). Their packet-loss setting then drops that share of transmission attempts.
- **Capacity.** 2 Mbit/s per link, 2 ms processing per hop, up to four link-layer retries. Reports are 40 bytes, images 16 kB in 1 kB fragments. These values are assumptions, set in the scenario file.
- **Adaptation.** Each radio estimates the error rate of its own links from what was and was not acknowledged, then chooses the fragment size and number of repeats that deliver best.

### 5.2 Multi-hop relay & routing

- **Topology.** The line is a chain of radios from the GCS outward, connected by construction while every slot is held. Outer-search drones join when they come in range.
- **Routing.** Packets follow the path with the fewest expected transmissions [2], retry hop by hop, and wait in store-and-forward queues [3]. A report with no route waits on its drone instead of being lost.
- **Report first, image after.** The short report goes ahead of the image. A find counts as delivered only when its image is acknowledged, and is sent again until then.
- **Measured (R_COMM 100 m).** Twin: report PDR 98.5 ± 2.4 %, 95.9 ± 3.6 % under combined disturbance. `uavsim`: {{b.rpdr}} % undisturbed ({{b.rpk}} packets), {{d.rpdr}} % in {{d.id}} ({{d.rpk}}). Median time from detection to image at the GCS: {{b.p50}} s and {{d.p50}} s. Relay-line drones on station had a route {{b.line}} % of the time undisturbed ({{b.nline}} logged positions) and {{d.line}} % in {{d.id}}. Over all airborne drones, including outer searchers sent out of range on purpose, availability is {{b.conn}} % and {{d.conn}} % in `uavsim`, 78.4 % and 71.7 % in the twin.

### 5.3 Connectivity-aware planning

- Slot spacing follows R_COMM, so every search position is also a working relay.
- Every outer-search lane is planned together with the point where the drone comes back into range to deliver its finds.
- A hole in the chain is bridged by a spare, ordered {{d.bridge2}} s after the gate relay's loss in `uavsim` {{d.id}}.
- If no safe line exists at the given R_COMM, the designer flies the line of the nearest feasible range whose hops still close, or refuses to start and says why.

---

## 6. Autonomous Relay & Role Management

No drone is only a relay or only a searcher. Its role follows from its place in the line, and changes as it moves.

- **Roles follow position.** Every drone in the line relays, and every one beyond the gate also searches. The gate only relays; spares search outside the line or fill holes in it. Roles change at each conveyor step with no negotiation.
- **Assignment is a roster.** The GCS works out which drone flies which launch turn. Knowing its turn, a drone knows its slot at every moment.
- **Planned departures break nothing.** A drone going home to recharge leaves from the tip, where no one depends on it, so the hand-over is complete before it goes.
- **Unplanned departures** are healed in three steps: (1) a spare at once inherits the lost drone's later launch turns; (2) a spare flies into the hole; (3) if none can, the line pauses one step, so it stays whole at the GCS end and gives up a slot at the far end instead.
- **Where decisions are made.** The GCS decides reassignments, since it alone knows the spares and the schedule. Each drone executes its slot and its own safety filter.
- **Measured (Table 10.1).** 32 relay reallocations per flight at R_COMM 100 m, all planned when undisturbed, two unplanned under combined disturbance (twin). In `uavsim` {{d.id}} the lost search drone's next turn was handed over {{d.handover}} s after the loss and bridges were ordered {{d.bridge1}} s and {{d.bridge2}} s after the two losses (the first waited for a free spare). Every relay-line drone on station had a route again after {{d.net1}} s and {{d.net2}} s (Figure 7).

---

## 7. Response to Injected Disturbances

Every disturbance the challenge names was injected, alone and in combination. Across the twin profiles of Table 7.1 none cost a site; what they cost is time.

**Table 7.1.** Response to each disturbance. Twin: R_COMM 100 m, 10 seeds per row, hand-in flight code; impact is the paired difference from the undisturbed flight on the same seed, mean with a bootstrap 95 % interval. Sites found did not change in any flight.

| Disturbance | Detection | Response / reconfiguration | Recovery time | Δ reports within 10 s (of 10) | Δ connectivity (points) |
|---|---|---|---|---|---|
| UAV failure: 1 drone switched off | Switch-off seen at once; silence judged by chain neighbours (§7.1) | Launch turn handed to a spare; bridge or slot refill; pause step if neither | 345 ± 451 s, 10 of 10 healed. `uavsim` {{d.id}}, two losses: {{d.rec}} s to the full line, {{d.net1}} and {{d.net2}} s to the route | {{fx.fail1.in10}} | {{fx.fail1.conn}} |
| 2 drones at once | As above | As above | 545 ± 517 s, 20 of 20 healed | {{fx.fail2.in10}} | {{fx.fail2.conn}} |
| 3 drones at once | As above | As above | 645 ± 461 s, 30 of 30 healed | {{fx.fail3.in10}} | {{fx.fail3.conn}} |
| Communication outage: GCS radio silent 90 s | Missing plan and beacon traffic | Line flies its schedule; reports queue on drones; GCS re-plans on return | 0.2 s after the radio returns, all 10 seeds. `uavsim` {{d.id}}: at once | {{fx.gcs_outage.in10}} | {{fx.gcs_outage.conn}} |
| Packet loss: 20 % of attempts, every link | Each radio's own failed attempts | Routes avoid weak links; more retries; store-and-forward | No outage; median image delay +0.1 s | {{fx.loss_20.in10}} | {{fx.loss_20.conn}} |
| Bit errors: BER 1e-4, every link | As above | Smaller fragments, repeats | No outage; median image delay +0.3 s | {{fx.ber_1e-4.in10}} | {{fx.ber_1e-4.conn}} |
| New emergency task: region marked at 900 s | Operator's mark | Belief raised; line turns early if safe; spare sent if it beats the line | Region covered after 546 s. `uavsim` {{d.id}}: spare sent, within 20 m after {{d.reg20}} s | {{fx.emergency.in10}} | {{fx.emergency.conn}} |
| All combined: bit errors, relay lost, region, searcher lost | As above | As above | 504 ± 266 s, 20 of 20 healed; region covered after 141 s | {{fx.combined.in10}} | {{fx.combined.conn}} |

### 7.1 Detection & diagnosis

- **Drone loss.** A drone's neighbours in the chain judge it lost when it falls silent, and only if a route to it should exist, so a searcher out of range raises no alarm. When the evaluators switch a drone off from the panel, the GCS issues that command itself and knows at once. `uavsim` flights Q1, Q2, q3f, q3h, both b100 flights and q3e raised no false loss alarm.
- **GCS outage.** Drones notice missing plans and beacons. On its return, the GCS does not count the silence of its own outage against them, so none is declared lost.
- **Link degradation** is measured on each link from acknowledged and failed frames, which locates it. Routing, fragment size and image pacing then adapt.
- **Battery fault.** A running comparison of measured against modelled drain (a windowed CUSUM test) is kept as a backstop.

### 7.2 Reconfiguration & recovery

- **Three clocks run after a loss.** The *decision* takes seconds: the turn is handed over and a spare ordered. The *network* and the *full line*, with every slot held, take minutes, because spares must take off under the one-at-a-time apron rule and lines move in whole conveyor steps of 90.9 s. In {{d.id}} the route came back after {{d.net1}} s and {{d.net2}} s (Figure 8) and every slot was held again after {{d.rec}} s (0: the line was never short).
- **Worst case.** All 80 drone losses in the four loss profiles were healed, the slowest after 1454 s, and every site was still found.
- **No disturbance broke a hard constraint** in any twin flight, nor in any disturbed `uavsim` flight except for the geofence exits before code `91f002d`, described in §8.

**[Insert Figure 7: `figures/fig7_disturbed_flight.png`]**
*Figure 7. `uavsim` flight {{d.id}}: four disturbance types in one mission. (a) Airborne drones and those with a route to the GCS. (b) Packets held in store-and-forward queues. (c) Closest airborne pair in each 15 s window, clipped at 80 m. Grey bands and dashed lines mark the injections.*

**[Insert Figure 8: `figures/fig8_relay_break.png`]**
*Figure 8. The gate relay is switched off at T+25:00 in `uavsim` flight q3h (commit `28a8ae8`): logged positions, one-minute trails and radio links over the organisers' trees. Connected: airborne with a route to the GCS. (b) The line beyond the gate has lost its route. (c) The spare (UAV-23) takes off from the apron. (d) It holds the gate slot and the whole line has a route again, 90 s after the switch-off; the two without a route are outer-search drones flying out and home.*

### 7.3 Robustness analysis

- **Degradation is gradual.** From 0 to 3 simultaneous losses, reports within 10 s fall from 7.2 to 6.1 of 10 and connectivity from 78.4 % to 71.4 %, with all 10 sites found (Figures 9, 10).
- **20 % packet loss and BER 1e-4 cost** at most 0.3 s of median delay.

**[Insert Figure 9: `figures/fig9_paired_effects.png`]**
*Figure 9. Cost of each disturbance (twin, R_COMM 100 m): paired difference from the undisturbed flight on the same seed, mean and bootstrap 95 % interval, n = 10 per row. An interval reduced to its dot is narrower than the marker.*

**[Insert Figure 10: `figures/fig10_robustness.png`]**
*Figure 10. Performance against disturbance level (twin, 1 km, 24 drones). (a, b) Reports within 10 s and connectivity against simultaneous losses: dots are the 10 seeds, bars bootstrap 95 % intervals of the mean. All 10 sites were found in each of these 40 flights. (c) Empirical distribution of recovery time. (d) Bit errors from take-off, 10 seeds per point.*

- **Severe bit errors.** At BER 1e-3 on every link nothing changes: 10 of 10 sites, 7.2 within 10 s. At 1e-2 every site is still found and 99.6 % of report packets arrive, but images take longer than 10 s (median 168 s). A 300 s burst of 1e-1 mid-mission costs no site. A jump to 1e-1 for the rest of the mission leaves 5.2 ± 1.3 sites. At 1e-1 from take-off no packet gets through: three drones fly their turns and land, and no site is reported. None of these 50 flights broke a hard constraint.

---

## 8. Safety & Collision Avoidance

Drones are kept apart first by where the plan lets them fly, and only then by reacting to each other.

- **Structural separation.** Searching and outbound drones share one height (20 m); returning drones fly 25 m higher, one behind another; outer-search drones cross above both. A drone changes height only over the last slot or its own pad, and among neighbouring pads only one drone moves vertically at a time. Every pair of slots is checked, at rest and during every step, before take-off.
- **Reactive layer underneath.** A safety filter predicts the closest approach of every airborne pair and separates them vertically if it would fall below the protection radius, which is at least R_SAFE. Every setpoint passes through it, and a test enforces this.

**[Insert Figure 11: `figures/fig11_separation.png`]**
*Figure 11. Closest pair of airborne drones per flight, from every logged pose. (a) Twin, hand-in flight code: 80 flights, R_SAFE 20 m; the plan keeps 25 m. (b) `uavsim` flights on the 1 km forest, oldest at the top, against R_SAFE. The two early faults, since fixed, are described below.*

- **Geofence.** Forest, corridor and GCS apron, as the organisers confirmed on 30 November. Planned points and legs stay 2 m inside; the safety layer keeps each drone's stopping point 1 m inside. **No drone left it at any pose in {{nfence}} twin flights, nor in `uavsim` q3f, q3h, both b100 flights and q3e.** Earlier `uavsim` flights (code up to `81beeb5`) were planned against a box we had assumed before that message, and 8 to 16 drones crossed the confirmed outline beside the apron. Code `91f002d` fixed it.
- **No UAV without charge.** Sorties are capped by schedule below T_MAX. No drone exceeded the limit in any twin flight, nor in any `uavsim` flight but B.
- **Collision count: zero** in all {{n}} twin flights and all {{uav.n}} `uavsim` flights. Minimum separation: {{minsep}} m in the twin and {{uav.lo}}–{{uav.hi}} m in {{uav.ok}} `uavsim` flights at R_SAFE 20 m.

**Two early `uavsim` flights exposed faults, both traced and fixed:**

- **B (commit `5439ba7`, 25 November): 1.04 m, no contact; longest sortie 3304 s.** A planning step stalled our runner for 32–48 s. It then mistook its own delay for 11 dead autopilots and cut them off, and seven hovered to the end of the run while the line flew past. Both faults were fixed. The re-flight B2, with the same settings, kept 23.14 m with a longest sortie of 1161.4 s, and no later flight repeated the fault.
- **Q4 (commit `1547526`, R_SAFE 15 m): 12.79 m.** After the line ended, two returning drones met at the apron entry. The end-of-mission waits now keep returning drones apart. On the hand-in flight code the twin holds 20.02 m at these settings (3 seeds, flown to the last landing). The fix is shown in the twin; this setting has not been re-flown in `uavsim`.

---

## 9. Experimental Setup & Benchmark Scenarios

### 9.1 Simulation framework & configuration

**Why two simulators.** The organisers' simulator [11] runs a full ArduPilot autopilot, physics and a rendered camera for each of 24 drones. On our workstation (24 CPU cores, 64 GB RAM, NVIDIA RTX A4000 16 GB) simulating one mission takes 9 to 11 hours. The mission itself lasts only 47 minutes of flight, as it would with real drones: the hours are computing time, about 13 times slower than real time. (Cameras render on the CPU; a four-drone GPU trial was no faster.) So we built a twin: the same GCS, agent, planner and radio code, with the aircraft and camera replaced by models fitted to `uavsim` measurements. It simulates the same mission in under 8 minutes on a laptop (median 457 s). The 288 twin flights of the submitted flight code behind this report took 41 hours of computing; in `uavsim` they would need over 100 days (estimate).

**Scale.** During development we recorded over 2,100 twin flights on the 1 km world, more than 24,000 drone-hours in the air, and 56 `uavsim` runs, including 17 full-fleet 1 km flights with more than 170 drone-hours (`docs/report/count_flights.py`). These span all code versions; each result names its own.

**Design in the twin, prove in `uavsim`.** Changes were screened in the twin over many seeds, and the main behaviours then flown in `uavsim`: sweep and rotation (A, B2, M1, b100), drone losses (P1, P2, q3f, q3h), GCS outage and new region (Q1, q3f, q3h), bit errors (Q1), packet loss (q3f, q3h) and live T_MAX changes (Q2, Q5). `uavsim` proves what depends on the aircraft: separation, flight times, landing and detection in rendered frames. The twin supplies the repetitions. Seven of the eleven quantities compared on the same site layout agree, with equal counts and event times within 5 s (Table 9.3).

**Table 9.1.** The two simulators. They run the same `gcs.py`, `agent.py`, planner and radio model.

| | `uavsim` (organisers', primary) | Twin (ours, for statistics) |
|---|---|---|
| Stack | Gazebo Harmonic, ArduPilot SITL (Copter 4.7.1), ROS 2 Humble; the organisers' Docker image of 24 Nov 2026 | Kinematic drones with measured acceleration, delay, take-off and landing times; 0.2 s step |
| World | `uavsim_forest_1000`: 1000 m × 1000 m, 1452 trees, GCS at x = −615 m, 24 pads | The same geometry |
| Fleet | 24 Iris with RGB gimbal camera | 24 |
| Parameters | `params.yaml`: R_COMM 100 m, R_SAFE 20 m, T_MAX 20 min, unless stated | The same |
| Repetitions | One flight per scenario, site layout seed 1734979148 | Seeds 1–10: take-off delays, site layout, time and victim of each loss |
| Mission time | Until every drone is down (47 min) | 3500 s, past the last landing |
| Hardware | The workstation above; Docker only | Apple-silicon laptop, 4–6 workers |
| Logs | Organisers' pose archive, unmodified; mission log in their JSON Lines format | One record per flight; every pose judged against the geofence |

### 9.2 Scenarios evaluated

**Twin**, 1 km, 24 drones, R_COMM 100 m, seeds 1–10:

| ID | Description | #PoIs | #UAVs | Disturbances |
|---|---|---|---|---|
| baseline | undisturbed | 10 | 24 | none |
| fail1, fail2, fail3 | drone failures | 10 | 24 | 1, 2 or 3 random airborne drones switched off at once, at 450–1050 s |
| gcs_outage | comms outage | 10 | 24 | GCS radio silent for 90 s, from 450–1050 s |
| ber_1e-4 | bit errors | 10 | 24 | BER 1e-4 on every link from 300 s |
| loss_20 | packet loss | 10 | 24 | 20 % of transmission attempts lost on every link from 300 s |
| emergency | new task | 10 + region | 24 | region at (300, 300) marked at 900 s |
| combined | all at once | 10 + region | 24 | BER 1e-5 at 400 s, relay lost 450–900 s, region (200, −200) at 900 s, searcher lost 1050–1200 s |
| severity | bit-error curve | 10 | 24 | BER 1e-3, 1e-2, 1e-1 from 0 s (seeds 1–10); BER 1e-1 from 1200 s to the end, or for 300 s (seeds 1–5) |
| settings | evaluator settings | 10 | 24 | R_COMM 40–100 m, R_SAFE 15–35 m, T_MAX 8–20 min (seeds 1–3; Appendix A.2) |

**Table 9.2. `uavsim`** flights behind the results, at R_COMM 100 m, 1 km, 24 drones: every flight on code since the geofence was confirmed on 30 November. Every value is recomputed from that flight's own pose archive and events. Earlier development flights are in Table A.3.

{{table:table_flights}}

Disturbances came from a file at fixed mission times (`--inject`, §13.3).

**Table 9.3.** Twin against `uavsim`, same site layout and settings, each pair on the same code unless stated.

| Quantity | Flight | Twin | `uavsim` |
|---|---|---|---|
| Sites found; within 10 s | A | 8; 6 | 8 (the same markers); 6 |
| Delivery time of the two late reports (s) | A | 195.4 and 594.8 | 194.8 and 594.8 |
| Sites found; within 10 s | B2 | 9; 9 | 9 (the same markers); 9 |
| Recovery time after a switch-off at 900 s (s) | P2 | 591.9 | 591.8 |
| Replacement line after the T_MAX cut, first step (s) | Q2 | 837.0 | 832.5 |
| Sites found; within 10 s | q3f | 9; 7 | 9; 7 |
| First drone within 20 m of the emergency region (mission s) | q3f | 1765 | 1765 |
| Recovery of the lost search slot (s) | q3f | 454.3 | 726.8 |
| Sites found; within 10 s | b100 | 9; 9 | 9 (the same markers); 8 |
| Sites found; within 10 s | q3h | 9; 7 | 9 (the same markers); 9 |
| Recovery of the lost search slot (s) | q3h | 726.8 | 272.6 |

Seven of the eleven agree. Of the four that differ, two favour the twin and two favour `uavsim`. On the hand-in code, q3h did better in `uavsim` than in its twin rehearsal: every report within 10 s against 7 of 9, the slot refilled in 272.6 s against 726.8 s, and an emergency spare sent, which the twin did not predict. q3f's slot came back three conveyor steps sooner in the twin, and one b100 report was on time only in the twin: there a drone in range found the site and reported it at once, at 1971 s. In `uavsim` an outer-search drone found it 195 s earlier, out of range, and its image reached the GCS at 1963 s, before the twin's report, but 187 s after detection, so it counts as late.

---

## 10. Results & Evaluation

In the twin, the combined disturbance left the completion rate at 100 % and lowered the priority score from 0.481 to 0.456 and connectivity from 78.4 % to 71.7 %. In `uavsim` the undisturbed and the disturbed flight found {{b.sites}} and {{d.sites}} of 10 sites, and neither broke a hard constraint.

**Table 10.1.** Official metrics, 1 km, 24 drones, R_COMM 100 m, R_SAFE 20 m, T_MAX 20 min. Twin: mean ± standard deviation over 10 seeds, hand-in flight code; baseline = `baseline`, under disturbance = `combined`. `uavsim`: one flight each, {{b.id}} and {{d.id}}, both on the hand-in flight code `{{d.code}}`.

{{table:table10}}

**How to read it.** A mission always lasts past the 30-minute appearance window, so completion time is measured per site, from its appearance to its detection. No formula was given for the priority score; ours weights each site by class, decays with time since it appeared (time constant 600 s) and credits a late report at 25 %. The twin marks an emergency with a dummy survivor that has no plate; it is excluded from completion and score. Connectivity includes outer-search drones, which are out of range by design. Report latency is 0.2 s higher in the twin because it sends on a 0.2 s step. Recovery in `uavsim` lists both losses; 0 means the line was never short. Connectivity over time is in Figure 7.

**Hard constraints: met in every flight of Table 10.1.** In all {{n}} twin flights on the hand-in flight code (8 profiles, 10 seeds) no drone ran out of charge (longest sortie {{sortie}} s of 1200 s) and none left the geofence. With no event in these 80 flights, and treating flights as independent, the 95 % upper bound on the rate of any hard-constraint event is 3.7 % per flight. A further 208 flights on the same code (packet loss, bit-error severity, other evaluator settings and R_COMM 50 m) had none either. The same holds for `uavsim` {{b.id}} and {{d.id}}: longest sorties {{b.sortie}} s and {{d.sortie}} s, {{b.fence}} and {{d.fence}} drones outside.

**[Insert Figure 12: `figures/fig12_trajectories.png`]**
*Figure 12. Trajectories of all 24 drones in two `uavsim` flights, from the organisers' pose log, with each site's outcome.*

**[Insert Figure 13: `figures/fig13_coverage.png`]**
*Figure 13. Coverage over time in `uavsim`. (a) Share of 10 m cells that have been inside a nadir camera image (62 m × 47 m at the 20 m search height). (b) When each cell was first seen. This is geometric coverage; a plate must also be visible and decoded.*

**[Insert Figure 14: `figures/fig14_sites.png`]**
*Figure 14. Every site in two `uavsim` flights: when it appeared, when it was detected, and the time from detection to its image at the GCS. Site 2 was missed in both (§11.2).*

**[Insert Figure 15: `figures/fig15_camera_frames.png`]**
*Figure 15. One decoded frame per site class from the {{b.id}} mission log (commit `{{b.code}}`), cropped around the plate. The outline is the marker found in the drone's own image.*

Appendix A has every profile, changed evaluator settings and other radio ranges.

---

## 11. Discussion

### 11.1 Strengths

- **Battery rotation never breaks the chain.** In `uavsim` {{b.id}}, with real autopilots, drones leaving for new batteries and fresh ones joining, every line drone on station had a route to the GCS in all {{b.nline}} logged positions, over hops of 95 m with a 100 m radio. {{b.in10}} of {{b.sites}} finds arrived with their image within 10 s (median {{b.p50}} s) and the last as soon as its outer-search drone was back in range, with a mean location error of {{b.geo}} m and no false report.
- **No disturbance profile cost a site.** All 10 of 10 sites were found in each of {{n}} twin flights: undisturbed, with one to three drones lost, with the GCS silent, with bit errors, with a new region, and with everything combined.
- **All four disturbance types in one organisers'-simulator flight, on the hand-in code.** We injected a GCS outage, two drone losses, packet loss and a new region into the single mission {{d.id}}, and it still delivered every find with its image within 10 s. A spare reached the new region {{d.reg20}} s after the mark, against {{f.reg20}} s without dispatch; after each loss the route to the GCS came back ({{d.net1}} s and {{d.net2}} s) and queued packets drained (Figure 7).
- **Hard constraints hold.** 288 twin flights on the hand-in flight code, across eight disturbance profiles, packet loss, severe bit errors, changed evaluator settings and other radio ranges, had no collision, separation breach, geofence exit, flat battery or overlong sortie. The same is true of `uavsim` {{b.id}} and {{d.id}}.
- **Separation is designed in, not reacted to.** The checked schedule kept {{minsep}} m or more in all {{n}} twin flights. Our earlier reactive design broke the 20 m limit in 9 of 10 (Figure 16).
- **The swarm survives losing its base.** With the GCS silent for 90 s the line flew on unchanged and no site was lost (twin), and in `uavsim` q3f and q3h the outage raised no false loss alarm.
- **It adapts to settings it was not tuned for.** R_COMM, R_SAFE and T_MAX can change before or during flight, and the same designer re-plans. A setting that cannot be flown safely is refused with its reason (R_COMM 40 m with R_SAFE 35 m) or flown as the nearest feasible line.
- **Claims can be checked.** One code base runs in two simulators, which found the same sites in each of the five flights compared for it and agree in seven of eleven quantities, with no systematic bias (Table 9.3). Seeds repeat exactly, and the flight records are in the repository.

### 11.2 Limitations & failure cases

- **A site can appear just behind the line.** Site 2 appeared 12 s after a line drone had passed it at 37 m, at 29 minutes, in the south-west corner. No drone came within 45 m of it again, so it was missed in every `uavsim` flight on this layout. The late search wave does not revisit cells the line has swept, and can leave a lane unflown that would still fit. *Next: revisit those cells (§14).*
- **Some reports arrive late.** 7.2 ± 0.8 of 10 reach the GCS within 10 s in the twin, because outer-search drones deliver when back in range. Halving the battery (T_MAX 10 min) lowers sites found to 7.7 of 10 (Appendix A.2). *Next: a short relay hop for outer finds.*
- **We traded some speed for safety margin.** The last climb-out and bridge-leg checks raised connectivity from 75.5 % to 78.4 % and the closest pair from 22.26 m to 24.38 m. In return, reports within 10 s went from 7.4 to 7.2, healing under combined disturbance from 382 s to 504 s, and in the twin emergency dispatch no longer beats the line, though in `uavsim` q3h it still did (undisturbed values unless stated). Restoring the full line takes minutes, since a spare must take off under the one-at-a-time apron rule. *Next: hold one spare airborne near the gate.*
- **Scope of the `uavsim` evidence.** One flight per scenario on one site layout, since each takes 9 to 11 hours to simulate; spread comes from the twin. Both result flights, {{b.id}} and {{d.id}}, flew the hand-in flight code; q3f (`91f002d`) and q3e (`35b0e74`) are the same disturbed flight on earlier code (Table 13.1). Early flights exposed three faults, in separation (B, Q4) and the geofence outline; all were traced and fixed (§8).

---

## 12. Innovation & Technical Merit

**[Insert Figure 16: `figures/fig16_design_comparison.png`]**
*Figure 16. The final design against our own earlier one (separate searchers and relays, reactive avoidance) on the same seeds 1–5 (twin, 1 km, 24 drones; line on the hand-in flight code, earlier design on `81beeb5`). Large markers are means, small dots single flights. Closest approach of the earlier design: 8.53 m.*

1. **A relay chain that is also the search pattern.** Relay chains for UAV networks are established [4–6]. Here the chain itself sweeps the forest, and it shortens in proportion at the boundary, so a single geometry provides search, multi-hop connectivity and separation.
2. **Battery rotation as a conveyor.** All drones step outward together on a shared clock. There is no handshake and no crossing path, and the endurance limit is met by the schedule itself.
3. **Separation that does not depend on reaction time.** Radio range gives too little warning for a real autopilot to dodge, so layers and one-way flows are checked before take-off instead.
4. **A planner that knows its limits.** It states what the fleet can hold at the given R_COMM, R_SAFE and T_MAX, and degrades or refuses openly.
5. **Dispatch by arrival time.** A spare is sent to an emergency region only if its checked route gets there before the line.
6. **Evidence that can be audited.** One code base in two simulators, a tested truth boundary, and every data figure and the main results tables built from the records by script.

Taken together, these change the outcome, not just the design. Against our earlier design, undisturbed: sites 7.2 → 10.0, reports within 10 s 0.2 → 7.4, connectivity 41.6 % → 78.4 %, separation breaches per flight 4.2 → 0 (seeds 1–5). The system builds on the rotary-wing energy model [1], ETX routing [2], delay-tolerant forwarding [3], ArUco markers [7], ArduPilot [8], Gazebo [9] and ROS 2 [10].

---

## 13. Reproducibility

### 13.1 Final source code

- **Repository:** `https://github.com/PROSTLE/cdawn`, tag [TO FILL: tag], commit `9a820cc192e77a9bdda4275249a51c31c9f43b41` or a later one that changes only documents and evidence. Every result names the commit that produced it; the IDs below and in Tables 9.2 and A.3 are in this repository's history.
- **Structure:** `cdawn/` code, `scenarios/` world and policy values, `scripts/` run scripts, `tools/` checks, `tests/`, `web/` console, `eval_results/` the flight records, `docs/`.
- **Dependencies:** `requirements.txt` (twin, console), `requirements-uavsim.txt` (SciPy, inside the organisers' container), `Dockerfile`. **Licence:** all rights reserved, with permission for the organisers, mentors and jury to run and evaluate it; third-party parts (three.js MIT, Iris model LGPL-3.0, tree models CC0) keep their own licences (`LICENSE`).

**Table 13.1.** Exact code behind each result.

| Commit | What it is | Results |
|---|---|---|
| `9a820cc` | Submitted. Differs from `28a8ae8` only in the console and replay tool | Test suite |
| `28a8ae8` | Hand-in flight code; its `cdawn/` and `scenarios/` are identical to `747332d` | `uavsim` b100 and q3h, the hand-in logs: Tables 1.1 and 10.1, Figures 3–8 and 12–15 |
| `747332d` | The same flight code, as flown in the twin | Table 7.1, Table 10.1 (twin), Figures 9, 10, 11a and 16, Appendix A |
| `35b0e74` | Before the climb-out and bridge-leg checks; has emergency dispatch | `uavsim` b100a (first b100, 30 Nov), q3e |
| `91f002d` | Geofence fix; before emergency dispatch | `uavsim` q3f |

### 13.2 Simulation logs

Each run has the organisers' archive, unmodified, and beside it `<archive>_mission_log/` with `mission.jsonl` (kinds `mission`, `report`, `comms`, `command`), the image behind each report and a README. `tools/mission_log_check.py` passes on b100, q3f and q3h.

| Result | Log |
|---|---|
| Table 10.1 and figures, undisturbed flight {{b.id}} | `{{b.archive}}`, SHA-256 `{{b.sha}}…` |
| Table 10.1 and figures, disturbed flight {{d.id}} | `{{d.archive}}`, SHA-256 `{{d.sha}}…` |
| §4.2 and Table 9.3, q3f (code `91f002d`) | `{{f.archive}}`, SHA-256 `{{f.sha}}…` |
| §4.2, q3e (stopped at 29 min) | `{{e.archive}}`, SHA-256 `{{e.sha}}…` |
| Flights of Table A.3 | archive names and sums in `eval_results/uavsim_*/` |
| Twin: Tables 7.1, 10.1, A.1; Figures 9–11 | `eval_results/climbout_fix_20261201/gate34_747332d/` |
| Twin: packet loss, settings (A.2), BER jump | `eval_results/final_rerun_747332d_20261201/` |
| Twin: bit-error severity at R_COMM 100 m (Figure 10d) | `eval_results/severity_r100_747332d_20261202/` |
| Earlier design (Figure 16) | `eval_results/final_t3t5_20261130/rec_t5/` |
| Appendix A, emergency dispatch at R_COMM 50 m | `eval_results/climbout_fix_20261201/gate34_747332d/gate4_emergency_vs_91f002d.txt` |

### 13.3 Reproducibility instructions

These steps are written for the organisers' evaluation machine (i9 or Ryzen 9, 16 cores, 128 GB, Ubuntu, Docker) and use nothing specific to ours. They need only the organisers' repository and Docker image; a GPU and a display are optional. Our code is added to the organisers' container, which is what they asked for. Missions run in simulated time, so a faster or slower machine changes the waiting time (9 to 11 h on ours), not the mission.

1. **Set up** (once; internet needed). On Ubuntu x86-64 with Docker, clone the organisers' `meity_grand_challenge` at `9619409` or later (1 km world, R_COMM 100 m) and this repository at the tag, anywhere on the host.
2. **Fly in `uavsim`** with one command, from this repository:
   ```bash
   scripts/run_uavsim.sh --their-repo <path>/meity_grand_challenge --detach
   ```
   It creates or reuses their container, copies our code into their `test/`, installs SciPy there, and runs `uavsim up`, our runner, `uavsim down` and our checks, with their `test/params.yaml`, `forest_rescue.yaml` and 24 drones. Follow `test/cdawn_runs/<name>/flight.log`; it ends with `ALL_DONE`. Each step is the one our `uavsim` result flights used, through `eval_results/flights_1km_20261127/q_flight.sh`; `docs/RUN_IN_UAVSIM.md` §6 covers a step that stops.
3. **Change the conditions.** Edit R_SAFE, R_COMM and T_MAX in `test/params.yaml`; add `--seed random` for an unseen site layout or `--fleet N`. For disturbances on a timetable add `--inject <file>`; q3h's is `eval_results/uavsim_q3h_20261202/inject_q3r_ab.jsonl`. For live disturbances open the control panel at `http://localhost:8765`:
   ```bash
   docker build -t cdawn . && scripts/uavsim_console.sh <path>/meity_grand_challenge/test/cdawn_runs/<name>
   ```
4. **Expected output.** In the run folder: the organisers' archive path and checksum, the mission log, and `checks/` with closest pair, longest sortie and landings. For comparison, b100: {{b.sites}} of 10 sites, closest pair {{b.sep}} m, longest sortie {{b.sortie}} s, none outside the geofence. More options: `docs/RUN_IN_UAVSIM.md`.
5. **Twin environment** (Python 3.13, any machine):
   ```bash
   python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
   ```
6. **Re-fly the twin batches.** The scripts in `eval_results/climbout_fix_20261201/harness/` (`run_gate3c.sh`, 160 flights) `eval_results/final_rerun_747332d_20261201/harness/` (`run.sh`, 93 flights) and `eval_results/severity_r100_747332d_20261202/harness/` (`run.sh`, 36 flights); their READMEs give the set-up. A seed repeats exactly: 13 of 13 flights re-flown with logging on matched every metric.
7. **Regenerate the data figures and main results tables** from the records (needs matplotlib, and the run archives for the first line):
   ```bash
   python3 docs/report/flight_metrics.py
   python3 docs/report/make_assets.py
   python3 docs/report/report_figures.py
   ```
8. **Tests and audits:** `python -m pytest -q`. Expected: 817 passed and 0 failed; 3 long optional tests are skipped unless `CDAWN_SLOW=1` is set, and 1 test marks the known late-wave limit of §11.2 (xfail). **Docker fallback (twin and console):** `docker build -t cdawn .`, then `scripts/run.sh console`. Image digest: [TO FILL: digest].

### 13.4 Demonstration video

[TO FILL: video link]. One full `uavsim` flight on the hand-in code ({{d.id}}: 1 km forest, 24 drones, R_COMM 100 m), replayed from its log. While the line sweeps the forest we inject a 90 s GCS outage, two drone losses (one of them the gate relay), 20 % packet loss and a new emergency region. It recovers from each, with all {{d.in10}} reports at the GCS within 10 s, every pair of drones at least {{d.sep}} m apart and none outside the geofence.

---

## 14. Conclusion & Path to the Grand Finale

One line of drones that searches and relays at once, rotated by a clock, found every site in {{n}} twin flights in eight profiles, seven of them disturbed, and kept every hard constraint. In `uavsim`, with an outage, two losses, packet loss and a new region injected into one flight, it found {{d.sites}} of 10 sites and recovered from each. It is built for scenarios it has not seen: the designer reads its world from the manifest and its limits from `params.yaml`, so a new scenario changes its inputs, not its code.

**For the Grand Finale**, where an unseen scenario is run live before the jury, in order of value:

1. **Find every site:** let the late wave revisit swept cells, which closes the one way a site was missed in `uavsim`.
2. **Report faster:** a short relay hop for outer-search finds, so more reports arrive within 10 s.
3. **Recover faster:** hold one spare airborne near the gate.
4. **Respond faster:** make emergency dispatch fire every time under the stricter climb-out and geofence checks (it fired in `uavsim` q3h but not in its twin rehearsal), and re-fly R_SAFE 15 m in `uavsim`.
5. **Rehearse the unseen:** fly random site layouts and unannounced disturbances from the control panel.

**After the challenge (Build & Test phase).** The agents already speak MAVLink to ArduPilot and read a ROS 2 camera topic, so the step to a small real fleet changes the backend, not the autonomy. Its first task is to measure the radio link that is modelled today.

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
| Harshit Aryan | **Swarm autonomy and safety.** Relay-line planner, clock-slot conveyor, separation and geofence safety layer, drone-loss recovery |
| Aryan Kalra | **Simulator integration and evaluation.** `uavsim` backend (MAVLink, ROS 2 camera), `uavsim` flights, twin calibration, metrics, report |
| Param Vansh Singh | **Research and development.** Problem analysis and literature review; researched the radio model, routing and relay placement |
| Aashman Biyani | **Algorithm evaluation and strategy selection.** Benchmarked candidate swarm designs on the judged metrics and selected the final architecture |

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

**Table A.1.** Every twin profile at R_COMM 100 m: 1 km, 24 drones, 10 seeds per row, code `747332d`. Mean ± standard deviation; closest pair is the minimum; all 10 sites were found in every flight; events are collisions, separation breaches, geofence exits, flat batteries and sorties over T_MAX.

{{table:tableA1}}

**Table A.2.** Evaluator settings, undisturbed, seeds 1–3, code `747332d`: every setting flown at R_COMM 100 m, and other ranges at the default R_SAFE and T_MAX. At R_COMM 40 m the designer flies the nearest feasible line; with R_SAFE 35 m it refuses to start.

{{table:tableA2}}

**Table A.3.** Earlier `uavsim` development flights, 1 km, 24 drones, oldest first; columns as in Table 9.2. They were planned against the geofence assumed before 30 November (§8). Commits are from each run's record. B and Q4, whose faults were fixed, are described in §8.

{{table:tableA3}}

P1 and P2 were commanded from our console; all other disturbances came from a file at fixed mission times. Three notes: Q3's switch-offs were misnamed in that file and refused, so it counts as undisturbed; a start at R_COMM 40 m (Q0, code `352382e`) was refused before take-off; and one further flight (q3r, code `81beeb5`) was stopped after 1.5 h to free the machine and is not used.

**Other radio ranges.** The same code adapts to a shorter radio range. At R_COMM 50 m the designer builds a longer chain (14 slots, 18 drones). In {{n50}} twin flights (the same 8 profiles and 10 seeds) all 10 sites were found in every flight, with no hard-constraint event and a closest pair of {{minsep50}} m. Undisturbed, 5.6 ± 1.5 reports arrive within 10 s, 89.1 % of report packets are delivered and connectivity is 83.0 %; combined, 4.7 ± 1.4, 89.8 % and 76.1 %. Of the multiple losses, 4 of 20 and 6 of 30 left the line one slot short. A spare reaches a new region first: 464 s, against 1829 s without dispatch. Harder settings at 50 m were also flown: R_SAFE 15 m finds 10.0 sites, R_SAFE 25 m 5.0, T_MAX 10 min 5.3 and T_MAX 8 min 1.7, all with no hard-constraint event.

**Pointers.** Flight records: `eval_results/` (§13.2); report tables: `docs/report/tables/`.
