# 00 · Strategy — how this entry wins

Status: **v2 · 2026-11-16** (v1 2026-11-15; §1, §2, §4, §7 revised and §8 added by review R01, 07 D58–D67; §4 link chain, step and size table revised the same evening, 07 D68–D70) · Facts cited as `[S#]` are in [03](03_SOURCE_OF_TRUTH.md); decisions as
`D#` in [07](07_UPDATE_LOG.md); packages as `W#` in [05](05_PLAN.md). Numbers marked **measured**
come from logged runs; numbers marked **estimate** come from geometry and have not been simulated.

Read this before proposing any change of direction. Change it only with a `D#` row in 07.

---

## 1. What winning requires

1. **Run in a Docker container on the organisers' machine, in their simulator.** Everything is
   judged by Team PUSHPAK running our Docker on its hardware and reading logs with its own scripts
   `[S59]`. Their Stage 2 scenario is the `uavsim` forest world; its manual says the final run is on
   their machine with an unseen layout and the hand-in is a `uavsim` run archive `[S49]`; the finale
   executes an unseen scenario before the jury `[S51]`. A simulator of our own is **allowed** if it
   "captures the required physics of the UAV" and is Dockerised `[S37]`, but ours is kinematic, and
   their scripts are written for their logs. So we hand in **both, each for what it is good at**
   (07 D64): the twin, **calibrated against the organisers' simulator** (D58), in one Docker image
   with the control panel, where an evaluator can switch drones off and move sliders at
   interactive speed; and the same autonomy flying their Gazebo and ArduPilot fleet with one
   command, plus our run archives. Status 2026-11-16: the twin image exists (W3.0); our agents fly
   four drones in their simulator (W2.1) but **break two hard constraints there** (§2).
2. **Score where the weight is.** 45 % of the score is communication (resilience 25 %, relay and
   role management 20 %) `[S48]`, and the organisers confirmed that "connected at all times" is
   the nominal requirement, with outages scored through downtime and recovery time `[S60]`. Those
   are our weakest measured numbers (§2).
3. **Break no stated rule.** The judges read positions, ranges, battery time and reporting from logs
   `[S27]`. A rule breach visible in a pose log (separation, a 20-minute sortie, geofence) costs
   more than any feature gains.
4. **Show evidence a jury can check.** Baseline against ours on the same seeds, mean and spread,
   every number traceable to a run. Stage 1 was judged on exactly this `[S50]`.
5. **Answer the organisers' own list** `[S61]`: survey the area, detect and track sites, coordinate
   the UAVs, manage communication, handle failures and disturbances, optimise battery use and
   mission time, and show reliability, scalability and adaptability, as something that could become
   a practical system. The report's section order follows this list (09 §2).

## 2. Score map: where we are and where we must be

Measured in the twin on the organisers' world, RGB camera only, sortie cap in
(`uavsim_forest_500`, 8 drones, 25 runs per range, `eval_results/w31_20261116`), **before** the
twin was calibrated to the organisers' simulator (D58): the calibrated baseline of brief B02
replaces this column. The two rows marked `uavsim` are from the organisers' simulator
(`eval_results/uavsim_w21_20261116`, 4 drones, `R_COMM` 50). Targets are set here, before
building; a missed target is reported as missed (02 §5).

| Criterion `[S48]` | Weight | Metric | Measured, `R_COMM` 50 / 100 | Target, 50 / 100 | Brief |
|---|---|---|---|---|---|
| Mission completion | 25 % | sites found of ≈ 10.2 | 9.9 / 9.8 | ≥ 9.5 / ≥ 9.8 | B02 |
| | | appearance → detection, mean | 326 s / 266 s | ≤ 150 s / ≤ 80 s | B02 |
| | | new emergency region: marked → first UAV over it | not measured | ≤ 60 s | B04 |
| | | every UAV on its pad at the end of the allotted time | not checked | yes | B04 |
| Communication resilience | 25 % | connectivity availability | 15 % / 43 % | ≥ 90 % where the analyser says the fleet can hold the area; else the covered share, stated / ≥ 90 % | B02 |
| | | reports at the GCS inside 10 s, of 10 | 0.0 / 2.8 | ≥ 9 where feasible / ≥ 9 | B02, B04 |
| | | report delivery at bit-error rate 1e-3 | not measured | ≥ 95 % of reports (text part) | B04 |
| Relay and role management | 20 % | relay reassignments per run | 14 / 121–217, none planned | every one explained; planned rotation steps > unplanned repairs | B02 |
| | | fleet chosen from a measured curve | no | yes | B06 |
| Fault recovery | 15 % | recovery time after 1 and 3 failures | 199 s, 252 s / 9 s, 67 s | ≤ 30 s / ≤ 15 s | B02, B04 |
| | | disturbance types batch-tested | 6 of 11 profiles | 11 of 11 | B04, B06 |
| Safety | 10 % | collisions, flat batteries, geofence exits | 0, 0, 0 | 0, 0, 0 | all |
| | | runs with separation below `R_SAFE` (twin) | 6 of 50 (worst 13.7 m) | 0 | B02 |
| | | closest airborne pair, `uavsim` | **9.3 m** (`R_SAFE` 20) | ≥ `R_SAFE` in every archive | B03, B05 |
| | | sorties longer than `T_MAX_BATTERY` (twin) | 0 of 80 runs | 0 | — |
| | | longest airborne time, `uavsim` | **381–384 s on a 360 s limit** | ≤ `T_MAX_BATTERY` in every archive | B03, B05 |
| Innovation | 5 % | — | birth-term belief, feasibility analyser, calibrated twin | add the conveyor line | — |

## 3. The four bets

**B1 · The organisers' simulator first (W1, W2, W9).** Build the `uavsim` backend as a thin layer
under the existing autonomy (10). Order: one drone end to end, then the fleet, then our comms model
and control panel on top, then Docker. The twin stays for development speed and for statistics
over many seeds, which `uavsim` at about 0.3× real time cannot give `[S10]`.

**B2 · A conveyor line replaces "searchers plus a separate relay spine" (W3.3, D60).** §4.

**B3 · Communication that degrades gracefully (W4).** The evaluators move a bit-error slider from 0
to 1 and switch drones off `[S25]`. Send the small text report first and the image after; shrink
packets and add redundancy as the error rate rises; keep flying and searching with no GCS.

**B4 · Evidence over features (W6, W8).** A fixed-role baseline on the same seeds (the comparison
that carried Stage 1 `[S50]`), at least 20 seeds per setting, all 11 disturbance profiles, a fleet
size argued from a curve `[S34]`.

## 4. The conveyor line (bet B2, decision D60)

**Problems it solves, all measured.** (1) Searchers and relays are different drones today, so most
of the fleet stands behind a few searchers or searchers fly out of range and back: connectivity
15–43 %, at most 3 of 10 reports inside 10 s. (2) In the organisers' simulator an outbound and an
inbound drone met head-on while changing height and passed at 9.3 m; with a 50 m radio range and
ArduCopter's 2–3 s response no avoidance rule can prevent that (D61). (3) The apron handles one
drone at a time, so battery rotation by many independent hot-swaps overruns the battery limit
(D62). (4) Markers are read at 20 m and not above (D59).

**The idea.** One ordered chain of slots runs from the GCS to the far side of the forest:

```
   slot:  L1  L2  L3 |  S1   S2   S3   S4   S5   S6   S7   S8   S9
   GCS ●──○───○───○──●────●────●────●────●────●────●────●────●      ● search slot: camera + relay
        link chain   │←──────────── forest, 500 m ───────────→│      ○ link slot: relay only
   apron             west edge                         east edge
        ←←←←←←←←←←←←←←←← return layer, one way, toward the apron ←←←←←←←←←←┘ (S9 leaves here)
```

- **Search slots** lie on an east–west line across the forest, spaced so that camera footprints
  touch and neighbours are inside `policy.relay_spacing_fraction × R_COMM`. The line sweeps
  north–south and back, at the search height, and repeats. One pass covers the whole forest.
- **Link slots.** Slot 1 is a fixed **gate relay**, at most one radio spacing from the GCS mast and
  `R_SAFE + buffer` clear of every pad. The rest are the **arm** between the gate and the west end
  of the line: one smooth curve of constant length with two equal bends, nearly straight when the
  line is farthest and folded like a Z when it is nearest, relays at equal distances along it
  (D68). A straight segment cannot do it: its length changes by a factor of 2.4 to 3.9 over a sweep
  and evenly spaced relays would come closer than `R_SAFE + buffer`.
- **Every slot position is a pure function** of (slot number, GPS time, live parameters, manifest
  geometry). A drone that knows its slot number needs no message to know where to be.
- **Rotation step (the conveyor).** A new drone takes off and enters slot L1. Every drone moves
  one slot outward at the same moment (L1→L2 … L3→S1 … S8→S9), sliding along the chain, all in
  the same direction, so no two paths cross. The drone in the last slot, which has always flown
  the longest, climbs to the return layer **first** and flies home; only then do the others slide
  (D68). Steps happen on the clock, every
  `(T_MAX_BATTERY − take-off − flight home and any hold over the pad − apron.landing_budget_s −
  reserve) / number of slots` seconds, so the battery limit is met by schedule, with the energy
  trigger kept as a backstop. The period can never be shorter than one landing plus one take-off
  (D69).
- **A lost drone** (**withdrawn as written, 07 D89**: silence cannot tell a lost drone from one
  flying with its radio off; the hole rides outward with the rotation and leaves at the far end,
  and a spare is handed the lost drone's later launch turns by the GCS with an effect time, 07 D99,
  planned: brief B02 fifth session) was to be repaired by the same step, at once: every drone inboard of the gap moves one
  slot outward, a spare takes off into L1. Drones outboard of the gap do nothing. Neighbours
  notice the loss from silence; no flag from the panel is needed.
- **Start.** Launch one drone per apron cycle; run rotation steps at that rate until the chain is
  full, then at the scheduled rate. The line is useful from the first drones on: it reaches
  eastward as it grows.
- **Changed parameters.** A new `R_COMM`, `R_SAFE` or `T_MAX_BATTERY` changes the slot spacing,
  the number of slots or the step period through the same function; the feasibility analyser says
  what the fleet can hold and the chain re-forms by steps (D63).
- **New emergency region** `[S58]`: the line turns toward it at once and passes over it; nothing
  leaves the chain. Response time is the line's travel time to the region.
- **End of the mission.** When every marker id in the manifest has a delivered report, or when the
  allotted time minus the time to land everyone is reached, the chain unwinds from the far end:
  the same exit movement, repeated at the apron's rate.

**Traffic rules that make separation structural (D61, D62).** Two layers: the search layer and a
return layer `R_SAFE + buffer` above it. Outbound drones never use the return layer. Everything on
the return layer flies toward the apron in trail. A drone changes layer over the last slot and
over its own pad, nowhere else. On the apron, one vertical movement at a time among pads closer
than `R_SAFE + buffer`. `SafetyLayer` remains underneath and should never have to act.

**Sizes. Analyser output, not simulated** (`python tools/conveyor_estimate.py --fleet 24 --needs`,
which runs `cdawn/autonomy/formation.py::design`, the function the autonomy will use: hop spacing
0.8 × `R_COMM`, search height 20 m, 6 m/s, 90 s swap, `T_MAX_BATTERY` 20 min, `R_SAFE` 20 m, the
organisers' 24 pads). One pass takes 76 s and the mean wait for a new site is about 50 s at every
range. **The apron, not the fleet or the radio range, decides how wide the line is**: the first
row of each range is the scenario value, measured by B03 step 2 in the organisers' simulator
(45 s landing, 19 s take-off; `eval_results/w33cal_20261116/conveyor_estimate_45_19.txt`); the rows
below it are the earlier provisional value and what other aprons would give.

| `R_COMM` | landing + take-off | link + search = airborne | width covered | rotation period | fleet |
|---|---|---|---|---|---|
| 100 m | **45 + 19 s (measured, scenario values)** | 4 + 10 = 14 | **100 %** | 74 s | 18 |
| | 60 + 25 s (provisional until 2026-11-16) | 4 + 7 = 11 | 75 % | 91 s | 14 |
| | 45 + 25 s | 4 + 10 = 14 | **100 %** | 74 s | 18 |
| | 35 + 20 s | 4 + 10 = 14 | **100 %** | 75 s | 17 |
| 75 m | **45 + 19 s** | 5 + 10 = 15 | **100 %** | 70 s | 19 |
| | 60 + 25 s | 5 + 6 = 11 | 65 % | 91 s | 14 |
| | 45 + 25 s | 5 + 9 = 14 | 96 % | 74 s | 18 |
| | 35 + 20 s | 5 + 10 = 15 | **100 %** | 70 s | 19 |
| 50 m (the organisers' default `[S22]`) | **45 + 19 s** | 7 + 9 = 16 | 75.5 % | 66 s | 20 |
| | 60 + 25 s | 7 + 4 = 11 | 36 % | 91 s | 14 |
| | 45 + 25 s | 7 + 7 = 14 | 60 % | 74 s | 18 |
| | 35 + 20 s | 7 + 11 = 18 | 92 % | 56 s | 23 |

A full-width line needs 10 search slots at `R_COMM` 75–100 and 13 at 50 (`policy.lane_overlap`
applied). With the measured 19 s take-off it is held only if a landing takes at most **55 s at
`R_COMM` 100, 47 s at 75 and 15 s at 50**: the measured 45 s holds it at 75 and 100, not at 50
(with a 25 s take-off the limits were 49, 41 and 9 s). The first
estimate in this section (9 + 3, 9 + 4, 12 + 6 airborne) ignored lane overlap, the arm and the
apron (D70).

**Why it should score.** Connectivity: every drone has a path to the GCS by construction `[S60]`.
10 s rule: a detection is already connected. Appearance → detection: one pass every 76 s against
266–326 s now. Recovery: one step, seconds. Relay and role management: role is the slot; every
change of role is a planned step or a logged repair, and the oldest battery is always the next to
leave. Safety: parallel paths, one-way return. What the judges can verify from the pose log
alone: every hop under `R_COMM`, every pair over `R_SAFE`, every flight under `T_MAX_BATTERY`
`[S27]`.

**What it costs and where it is weak.**
- Fleet size. `[S34]` discourages unnecessarily large fleets, so the report argues the number from
  geometry (a 500 m forest cannot be spanned at 50 m range with fewer than about a dozen nodes) and
  from the measured score-against-fleet curve. Only as many launch as the live `R_COMM` needs (D63).
- At `R_COMM` 50 the full line is out of reach of this apron (table above). The analyser shortens
  the line and states the share of the width held connected; the rest is searched by the existing
  store-and-forward mode `[S32]` or left unsearched and reported. Never claim coverage that is not
  held.
- **The apron limits every scheme, not only this one.** Every airborne drone lands once per
  `T_MAX_BATTERY`, and with pads 6 m apart and `R_SAFE` 20 m in 3D the apron does one landing and
  one take-off at a time: at the measured 45 + 19 s that is 16 drones kept in the air at `R_COMM`
  50 (11 at the provisional 60 + 25 s), whatever they are doing. Frontier searchers use the same apron, so "whatever drones are left" is only what the
  apron can still rotate. A take-off may overlap a landing only on pads `R_SAFE + buffer` clear of
  each other's tracks, and only 8 of the organisers' 24 pads qualify, so overlap does not help
  here (D69). **The landing and take-off times measured in B03 step 2 decide the width of the
  line**; the analyser applies them.
- Simulation speed in the organisers' simulator falls with fleet size `[S10]`: the full-fleet run
  may take many hours. Measured in B03; the rule is in §8.
- The whole fleet depends on the step being right. It is one movement, so it is tested hard:
  with a drone lost at every slot, during a step, and with no GCS.

**Gate (W3.3, brief B02).** On the calibrated twin, same seeds and profiles as its baseline, at
`R_COMM` 100: connectivity ≥ 90 %, reports inside 10 s ≥ 9 of 10, mean appearance → detection
≤ 80 s for sites that appear after the chain is first whole, with the mean over all sites reported
beside the baseline's (07 D100, D101: 80 s over all sites cannot be met at any fill rate), and **zero** collisions, separation violations, geofence exits, flat batteries and
overtime sorties in every run. At `R_COMM` 50 with the analyser's fleet: the same, or the stated
covered share if the analyser says the fleet cannot hold it.

**Kill criterion.** Three working days after B02 Part 2 starts: if the conveyor does not beat the
baseline on connectivity and in-deadline reports at `R_COMM` 100, or cannot reach zero separation
violations, stop. Fallback, in order: (a) the same line without mid-mission rotation: two shifts,
the second relieving the first slot by slot from the far end inward; (b) the current
frontier-and-mule mode with the D61 layer rules. Write the comparison into the report as a
negative result.

The current frontier-and-mule mode stays in the code as the mode for ranges where the line is
infeasible and as the fixed-role baseline's sibling.

## 5. Open questions and what each answer changes

**Only Q3 and Q4 are sent to the organisers** (draft in `drafts/organiser_email.md`, 07 D48).
Everyone has the same rules, and some of these gaps may be open on purpose: the brief promises
"hidden disturbances" `[S58]`. So the rule for an open point is: **take the stricter reading, make
it a parameter the evaluators can change, and state the assumption in the report.** A conservative
assumption cannot lose points; a guess in our favour can. The table is the list of open points and
what we assume; the plan never waits for an answer. If an answer or a new organiser message
arrives, record it in 03 and here.

Sent: **Q3** (a fixed rule that changes the fleet size and that nobody can design around); **Q4** (the log
format the organisers themselves promised) left the e-mail on 2026-11-24, answered by `uavsim/docs/LOGGING.md` `[S71]`. Not sent: Q1 and Q2 are already
answered well enough by the 29 Oct session `[S25][S37][S59]`; Q5–Q9 are designed around.

| # | Open point | What we assume and build for | If we learn otherwise |
|---|---|---|---|
| Q1 | We plan to submit our controller inside your Docker image, flying your `uavsim` forest scenario. Is that the configuration you will run, with your own layout? Would a kinematic simulator of our own (velocity and acceleration limits, no attitude dynamics) count as capturing "the required physics" `[S37]`? | `uavsim` is the scored path `[S49][S59]`; the Dockerised twin is the fallback | If the twin is accepted as is: W1 and W2 shrink to a demonstration run and W3–W6 carry the score. If it is not: the twin is evidence only and tier A depends on W2 |
| Q2 | Who switches drones off and changes parameters during the run: the evaluators with their own tools, or our control panel? | Both: our panel can do it `[S25]`, and the swarm also detects a drone that just goes silent | If only their tools: make sure nothing depends on our panel announcing the event |
| Q3 | The brief has UAVs "return to home for recharging" `[S58]`. How long must a UAV stay on its pad before it may fly again with a full 20 minutes? | Relaunch is allowed; 90 s on the pad (`vehicle.battery_swap_s`, grade A) | If much longer, or no relaunch: two shifts, fleet from the "no swap" column of §4 |
| Q4 | ~~The standard log format promised before 20 Oct `[S33]`: where is it?~~ **Answered 2026-11-24 without asking:** published as `uavsim/docs/LOGGING.md` `[S33][S71]` | Their run archive unmodified, plus our mission log in their JSON Lines schema written by every run (`cdawn/eval/mission_log.py`, 07 D241) | Closed. If LOGGING.md changes again, `tools/check_upstream.py` reports it; update S71, then the writer |
| Q5 | Does the bit-error slider apply to MAVLink telemetry and commands, or only to data between drones and the GCS? And is `R_COMM` the range of every link, drone to drone as well as drone to GCS? | Bit errors apply to our mission data (reports, images, plans, beacons); `R_COMM` applies to every link | If telemetry too: onboard autonomy must hold with no command link; test in W4 |
| Q6 | What position error still counts as "found"? | 10 m (`scoring.match_radius_m`, grade A); our measured error is about 1 m in the twin | If tighter than 2 m: promote two-estimate geolocation (08 I7) |
| Q7 | "Operational area 10 m × 10 m" in the FAQ `[S46]`: is that the landing zone? Is transit outside the geofence? | Geofence = forest plus apron and corridor (07 D18) | Adjust `Airspace` fence |
| Q8 | What is "the allotted time" `[S58]`: when does a scored run end, given the last site appears at 30 minutes `[S12]`? | 40 minutes (`mission.duration_s` 2400, grade A); every UAV on its pad by then | Change `mission.duration_s`; the end-of-mission recall follows it |
| Q9 | How will "new emergency tasks" `[S58]` be given to the swarm during a run: through our control panel, a file, or a message? | Through our panel: the evaluator clicks a region (11 §3) | Add the input they name; the handling is the same |

## 6. What we stopped doing, and why

Frozen: bug fixes only, no new work, not in the headline of the report (D41).

| Item | Why it is frozen | What survives |
|---|---|---|
| `forest_1km` world, hill terrain | The organisers' area is 500 m, "not 1 km × 1 km" `[S29]`. It finds 6.4–6.9 of 10 and is not scored | One short "scalability" section in the report from the existing batches |
| Thermal and LiDAR sensing, optical sectioning, canopy maps | The organisers' drone carries one RGB camera `[S8]` and plates are never under canopy `[S13]` | Stays in the 1 km preset; switched off in the scored-world mirror (W3.1) |
| Console cosmetics (08 U8–U12, more camera shots) | Not scored | The control panel and live metrics are scored evidence `[S25]`: keep those working |
| CEM policy tuning (M10) | Tuning a mode we are about to replace | Run once on the final mode if time allows (W6.5) |
| Learned relay placement and causal link diagnosis from Stage 1 | The organisers' radio rule is a distance threshold over flat ground; there is no terrain for them to act on | One paragraph in the report explaining the change of problem `[S50]` |

## 7. Minimum submission, target and stretch

| Tier | What exists on 02 Dec | Packages |
|---|---|---|
| **A · minimum** | The twin, console and batch runner in one Docker image that starts with one command (W3.0); a `uavsim` run archive with at least 4 drones that take off, search, decode markers, report, and land on their own pads; twin batches for the statistics; report; video | W0, W3.0, W1, W2 (reduced), W3.1, W3.2, W6, W8 |
| **B · target** | Full fleet in `uavsim` flying the conveyor line with our comms model and the control panel injecting failures live, no hard-constraint breach in any archive; all targets in §2 measured on the calibrated twin | + W2 full, W3.3, W4, W5, W7, W9 |
| **C · stretch** | Replay timeline, policy tuning, decode curve re-fitted on real frames | 08 |

Tier A is protected: no tier B or C work starts on the Ubuntu machine before W1's gate passes.

## 8. Decisions already taken, and what would change them

Written 2026-11-16 for the sessions that carry the project to the hand-in without the reviewing
model (07 D65). Use the default. Change it only when the trigger in the third column is **measured
or received**, then do what the fourth column says and write a `D#` row in 07. Anything not in
this table: choose the option that cannot break a hard constraint, then the simpler one.

| # | Decision (default) | Change it if | Then |
|---|---|---|---|
| 1 | Hand in the calibrated twin image **and** the `uavsim` path (D64) | The organisers say only their simulator counts | Twin becomes evidence only; all remaining effort to B05 |
| | | The organisers say a custom simulator is enough, or the `uavsim` full run is not reached by 2026-11-27 | Hand in tier A for `uavsim` (the four-drone archive plus the best archive that breaks no hard constraint) and say so in Known Limitations |
| 2 | Search height 20 m (D59) | Detector tuning reads 25 m at ≥ 0.8 per frame for every marker in the saved frames | Re-measure one flight at 25 m, then re-fit and re-size the line (fewer slots at `R_COMM` ≥ 75) |
| 3 | Conveyor line (D60) | Kill criterion in §4 | Fallback (a), then (b) |
| 4 | Hop spacing 0.8 × `R_COMM` | Measured hop lengths in a `uavsim` run stay ≥ 3 m under `R_COMM` at a larger fraction | Raise `policy.relay_spacing_fraction` to at most 0.9; re-run the analyser |
| | | Any hop exceeds `R_COMM` in a pose log | Lower it; never ship a log with a hop over `R_COMM` |
| 5 | Sweep speed 6 m/s | The calibrated twin and one `uavsim` pass show every marker still read on every pass at a higher speed | Raise `policy.search_speed_mps` toward `vehicle.v_max_mps`; shorter passes, same fleet |
| 6 | Fleet sized for `R_COMM` 50 (D63) | A full mission at that fleet takes more than about 8 wall-clock hours on the simulator machine (measured, B03) | `uavsim` hand-in run sized for `R_COMM` 100; twin carries the `R_COMM` 50 evidence; say so |
| | | The fleet the analyser asks for exceeds the pads (24) | Shorten the line, state the covered share `[S32]` |
| 7 | A drone may relaunch after 90 s on its pad (`vehicle.battery_swap_s`, assumption) | The organisers answer the e-mail | Set the value; if relaunch is not allowed, the analyser sizes two shifts |
| 8 | Mission ends at `mission.duration_s` 2400 s (assumption), or earlier when every manifest marker id is delivered | The organisers name the allotted time | Set the value; the unwinding follows it |
| 9 | ~~Our JSONL plus the `uavsim` archive are the logs~~ **Taken 2026-11-24 (07 D241):** the `uavsim` archive, unmodified, plus a `mission_log/` folder in the organisers' schema `[S71]` beside our `events.jsonl` | LOGGING.md changes (`tools/check_upstream.py` pins it) | Update S71, then `cdawn/eval/mission_log.py`; nothing else changes |
| 10 | Organiser repositories pinned at `uavsim@a09359a`, `meity@d42d39e` | `python tools/check_upstream.py` reports drift | Stop feature work; update 03 first; re-run the W1 and W2.1 gates on the new commit |
| 11 | Submission prepared for both e-mail and a link (03 C11) | Instructions arrive | Follow them; update 09 §1 first |
| | | Nothing by 2026-11-24 | Ask the user to have the team leader e-mail the organisers |
| 12 | The report follows the organisers' template | The template has not reached a session by 2026-11-24 | Draft on the five hand-in items and the metric list `[S30]` in the topic order of 09 §2; ask the user again |
| 13 | `apron.landing_budget_s` starts at the worst landing measured | A new measurement in `uavsim` after the apron protocol | Set it to the worst new value plus 20 %; never from the twin alone |
| 14 | If behind schedule, cut in this order | A calendar checkpoint in 05 §2 is missed | Console steps W7.6–W7.8, then policy tuning W6.5, then the fleet curve reduced to three sizes, then block coding in W4.2, then the 1 km appendix. **Never cut:** zero hard-constraint events, the one-command Docker run, the clean-machine rehearsal, Known Limitations |
| 15 | The line is as wide as the measured landing and take-off times allow (D69); the analyser decides, per `R_COMM` | B03's times give less than the full width at the range in force | Fly the shortened line and state the covered share. Split what the apron can rotate between the line and frontier searchers by a twin batch (B02 Part 2), never by feel, and never launch more drones than the apron can rotate. A faster descent is worth more than any other change: try it in B03 before accepting a short line |
| 16 | The organisers' simulator is the main path; the twin is a filter for shared code and for statistics, and gets no new work beyond its calibration (D72, CLAUDE.md §3 rule 1) | The organisers say a custom simulator alone is enough (answer to the e-mail's question 3) | Row 1 applies; the twin may then carry results, and its calibration table becomes the main argument |
