# 00 · Strategy — how this entry wins

Status: **v1 · 2026-11-15** · Facts cited as `[S#]` are in [03](03_SOURCE_OF_TRUTH.md); decisions as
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
   their scripts are written for their logs. So: **their simulator is the primary path, our twin in
   Docker is the fallback and the statistics engine.** Today neither is Dockerised. This is the
   largest risk in the project.
2. **Score where the weight is.** 45 % of the score is communication (resilience 25 %, relay and
   role management 20 %) `[S48]`. Those are our weakest measured numbers (§2).
3. **Break no stated rule.** The judges read positions, ranges, battery time and reporting from logs
   `[S27]`. A rule breach visible in a pose log (separation, a 20-minute sortie, geofence) costs
   more than any feature gains.
4. **Show evidence a jury can check.** Baseline against ours on the same seeds, mean and spread,
   every number traceable to a run. Stage 1 was judged on exactly this `[S50]`.

## 2. Score map: where we are and where we must be

Measured on the organisers' world as mirrored in the twin (`uavsim_forest_500`, 8 drones, 25 runs
per range, `eval_results/d40_20261114/b500`). Targets are set here, before building; a missed target
is reported as missed (02 §5).

| Criterion `[S48]` | Weight | Metric | Measured, `R_COMM` 50 / 100 | Target, 50 / 100 | Package |
|---|---|---|---|---|---|
| Mission completion | 25 % | sites found of 10 | 9.6 / 9.8 | ≥ 9.5 / ≥ 9.8 | W3 |
| | | appearance → detection, mean | 317–394 s / 200–298 s | ≤ 150 s / ≤ 80 s | W3 |
| | | new emergency region: marked → first UAV over it | not measured | ≤ 60 s | W4.6 |
| | | every UAV on its pad at the end of the allotted time | not checked | yes | W4.6 |
| Communication resilience | 25 % | connectivity availability | 13–17 % / 41–47 % | state coverage honestly / ≥ 90 % | W3 |
| | | reports at the GCS inside 10 s, of 10 | 0.0 / 2.6–3.4 | ≥ 5 / ≥ 9 | W3, W4 |
| | | report delivery at bit-error rate 1e-3 | not measured | ≥ 95 % of reports (text part) | W4 |
| Relay and role management | 20 % | relay reassignments per run | 14 (0 planned) / 119–263 | every one explained; planned hot-swaps > unplanned | W3, W4 |
| | | fleet chosen from a measured curve | no | yes | W5 |
| Fault recovery | 15 % | recovery time after 1 and 3 failures | 245 s, 399 s / 10 s, 91 s | ≤ 30 s / ≤ 15 s | W3, W4 |
| | | disturbance types batch-tested | 5 of 11 profiles | 11 of 11 | W6 |
| Safety | 10 % | collisions, flat batteries, geofence exits | 0, 0, 0 | 0, 0, 0 | W5 |
| | | runs with separation below `R_SAFE` | 11 of 100 (worst 15.5 m) | 0 | W5 |
| | | sorties longer than `T_MAX_BATTERY` | 15 of 16 drones (2 runs) | 0 | W3.2 |
| Innovation | 5 % | — | birth-term belief, deadline tether, feasibility analyser | keep; add the sweep line | — |

## 3. The four bets

**B1 · The organisers' simulator first (W1, W2, W9).** Build the `uavsim` backend as a thin layer
under the existing autonomy (10). Order: one drone end to end, then the fleet, then our comms model
and control panel on top, then Docker. The twin stays for development speed and for statistics
over many seeds, which `uavsim` at about 0.3× real time cannot give `[S10]`.

**B2 · A connected sweep line replaces "searchers plus a separate relay spine" (W3.3).** §4.

**B3 · Communication that degrades gracefully (W4).** The evaluators move a bit-error slider from 0
to 1 and switch drones off `[S25]`. Send the small text report first and the image after; shrink
packets and add redundancy as the error rate rises; keep flying and searching with no GCS.

**B4 · Evidence over features (W6, W8).** A fixed-role baseline on the same seeds (the comparison
that carried Stage 1 `[S50]`), at least 20 seeds per setting, all 11 disturbance profiles, a fleet
size argued from a curve `[S34]`.

## 4. The connected sweep line (bet B2)

**Problem it solves.** Today searchers and relays are different drones. With 8 drones at `R_COMM`
100 the planner puts most of the fleet behind a few searchers or lets searchers leave radio range
and fly back to deliver. Result: connectivity under 50 %, 3 of 10 reports inside the 10 s limit.

**The idea.** Every drone is both a sensor and a relay. The fleet flies as one line across the
forest, east–west, with neighbours closer than `R_COMM`, and the line sweeps north–south and back.
The west end stays at the forest edge nearest the GCS, and a short chain of link relays joins it to
the GCS mast. Camera footprints of neighbours touch, so one pass covers the whole area.

```
        GCS ●──○──○──○                       ○ link relay   ● line drone (camera + relay)
                       ╲
   y ↑                  ●──●──●──●──●──●──●      the line sweeps ↑ then ↓ and repeats
     │   apron          │←────── 500 m ─────→│
     └──→ x             forest west edge      forest east edge
```

**Why it should score better.** Estimates from geometry only, printed by
`python tools/sweep_line_estimate.py` from the scenario values; **not simulated**:

| `R_COMM` | height | line + link = airborne | fleet with 90 s swap | fleet with no swap | one pass | mean wait for a new site |
|---|---|---|---|---|---|---|
| 100 m | 25–30 m | 7 + 3 = 10 | 14 | 20 | 72–74 s | about 50 s |
| 100 m | 20 m | 9 + 3 = 12 | 16 | 24 | 76 s | about 50 s |
| 75 m | 20–25 m | 9 + 4 = 13 | 17 | 26 | 74–76 s | about 50 s |
| 50 m | 20 m | 12 + 6 = 18 | 24 | 36 | 76 s | about 50 s |

Assumptions: hop spacing 0.8 × `R_COMM` (`policy.relay_spacing_fraction`), sweep at 6 m/s
(`policy.search_speed_mps`), camera 2.0 rad × 640 × 480 `[S8]`, 210 s per sortie not on station,
24 pads `[S2]`.

- **Connectivity:** every line drone has a multi-hop path to the GCS by construction.
- **10 s rule:** a detection is already connected; no fly-back.
- **Appearance → detection:** a full pass every 72–77 s against 200–390 s now.
- **Recovery:** a lost drone is a gap; neighbours close it by shifting, in seconds.
- **Safety:** drones fly parallel paths 40–80 m apart and never cross.
- **Relay and role story:** role is position in the line; hot-swap replaces a member in place.
- **What the judges can verify:** the pose log alone shows every hop under `R_COMM` `[S27]`.

**What it costs and where it is weak.**
- A bigger fleet than today's 8. `[S34]` discourages unnecessarily large fleets, so the size must be
  argued from the measured score-against-fleet curve (W5).
- At `R_COMM` 50 the full line needs all 24 pads with no spare. The honest answer there is a
  shorter line that covers part of the area connected, the existing store-and-forward mode for the
  rest, and the feasibility flag `[S32]`.
- At 25–30 m the marker is 21–25 px; the organisers measured 26/30 decodes at 25 m and 30/30 at
  30 m with a still camera `[S15]`. Decode rate while moving must be measured in `uavsim` (W1.5).
- If battery swap is not allowed (Q3), the fleet doubles or the line shortens.

**Gate and kill criterion (W3.3).** On the same seeds and profiles as the d40 batch, at `R_COMM`
100: connectivity ≥ 90 %, reports inside 10 s ≥ 9 of 10, mean appearance → detection ≤ 80 s, no
hard-constraint regression. If after three working days it does not beat the current mode on
connectivity and in-deadline reports, stop, keep the current mode, and write the comparison into
the report as a negative result.

The current frontier-and-mule mode stays in the code as the fallback and as the mode for ranges
where the line is infeasible.

## 5. Open questions and what each answer changes

**Only Q3 and Q4 are sent to the organisers** (draft in `drafts/organiser_email.md`, 07 D48).
Everyone has the same rules, and some of these gaps may be open on purpose: the brief promises
"hidden disturbances" `[S58]`. So the rule for an open point is: **take the stricter reading, make
it a parameter the evaluators can change, and state the assumption in the report.** A conservative
assumption cannot lose points; a guess in our favour can. The table is the list of open points and
what we assume; the plan never waits for an answer. If an answer or a new organiser message
arrives, record it in 03 and here.

Sent: **Q3** (a fixed rule that changes the fleet size and that nobody can design around) and
**Q4** (the log format the organisers themselves promised). Not sent: Q1 and Q2 are already
answered well enough by the 29 Oct session `[S25][S37][S59]`; Q5–Q9 are designed around.

| # | Open point | What we assume and build for | If we learn otherwise |
|---|---|---|---|
| Q1 | We plan to submit our controller inside your Docker image, flying your `uavsim` forest scenario. Is that the configuration you will run, with your own layout? Would a kinematic simulator of our own (velocity and acceleration limits, no attitude dynamics) count as capturing "the required physics" `[S37]`? | `uavsim` is the scored path `[S49][S59]`; the Dockerised twin is the fallback | If the twin is accepted as is: W1 and W2 shrink to a demonstration run and W3–W6 carry the score. If it is not: the twin is evidence only and tier A depends on W2 |
| Q2 | Who switches drones off and changes parameters during the run: the evaluators with their own tools, or our control panel? | Both: our panel can do it `[S25]`, and the swarm also detects a drone that just goes silent | If only their tools: make sure nothing depends on our panel announcing the event |
| Q3 | The brief has UAVs "return to home for recharging" `[S58]`. How long must a UAV stay on its pad before it may fly again with a full 20 minutes? | Relaunch is allowed; 90 s on the pad (`vehicle.battery_swap_s`, grade A) | If much longer, or no relaunch: two shifts, fleet from the "no swap" column of §4 |
| Q4 | The standard log format promised before 20 Oct `[S33]`: where is it? | Our JSONL plus the `uavsim` run archive | Add an exporter in `cdawn/twin/recorder.py`; one adapter point |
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
| **B · target** | Full fleet in `uavsim` flying the sweep line with our comms model and the control panel injecting failures live; all targets in §2 measured | + W2 full, W3.3, W4, W5, W7, W9 |
| **C · stretch** | Replay timeline, policy tuning, decode curve re-fitted on real frames | 08 |

Tier A is protected: no tier B or C work starts on the Ubuntu machine before W1's gate passes.
