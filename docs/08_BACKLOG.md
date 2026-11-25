# 08 · Backlog — ideas not in the plan, their sources, and the frozen baseline

Status: **v2 · 2026-11-15** (was `08_ROADMAP.md`, v1 2026-11-13). Facts cited as `[S#]` are in
[03](03_SOURCE_OF_TRUTH.md); decisions as `D#` are in [07](07_UPDATE_LOG.md); measured numbers come
from [06](06_VERIFICATION_CHECKLIST.md) §D.

**What this file is now.** The plan of record is [05](05_PLAN.md). This file holds (§1) the baseline
numbers every new change is compared with, (§2) where the old "what is left" items went, (§3–§5)
proposals that are **not** in the plan, (§6) their sources, and (§7) ideas added on 2026-11-15 with
their status. **Nothing here is built unless 05 says so.** To promote an idea: write it into 05 as
a step with a gate and a kill criterion, log a `D#`, and mark it "promoted → W#" here. Section
numbers and the ids `L#`, `P#`, `U#`, `R#` are cited from code comments and 07: do not renumber.

How to read the grades in this file: **done** = in the code with a test or a logged run ·
**proposal** = our idea, not built, effect not measured · **source** = an outside reference found by
web search on 2026-11-13. For every source only the abstract or summary was read, not the full
text, so none of them is in the 03 ledger yet. Read the paper before quoting it in the report
(03 rule 1).

---

## 1. Baseline measured on 2026-11-14 (frozen reference)

This table is not updated. It is the "before" for W3–W5; the live state is `docs/STATUS.md`. Two
things are now known about these runs that the table does not show: the 500 m drones carried
thermal and LiDAR sensors the organisers' drone does not have (05 W3.1), and sorties ran past
`T_MAX_BATTERY` (05 W3.2, 03 C10). W3.1's batch replaces this table as the comparison baseline.

Each row is 25 runs: profiles `baseline`, `fail1`, `fail3`, `ber_1e-4`,
`combined` × seeds 1–5, twin only (not uavsim). "Before" is 74d98df (start of 2026-11-14), "now" is
291ac00 (07 D35–D40). Same seeds and profiles in both. Values are per-run means except min
separation (worst run) and the safety counts (totals over the 25 runs). Source:
`python tools/compare_batches.py … --by-world` over `eval_results/l3_20261114/` (before) and
`eval_results/d40_20261114/` (now).

| World | R_COMM | Found (of ≈10.2) before → now | In 10 s before → now | Score before → now | Min sep (m) before → now | Sep. violations before → now | Collisions | Out of charge | Geofence |
|---|---|---|---|---|---|---|---|---|---|
| uavsim_forest_500 | 50 | 9.8 → 9.6 | 0.0 → 0.0 | 0.154 → 0.146 | 5.4 → 15.5 | 21 → 7 | 0 → 0 | 0 → 0 | 0 → 0 |
| uavsim_forest_500 | 100 | 10.0 → 9.8 | 3.2 → 3.0 | 0.332 → 0.329 | 16.7 → 17.1 | 6 → 2 | 0 → 0 | 0 → 0 | 0 → 0 |
| forest_1km | 50 | 6.4 → 6.4 | 0.0 → 0.0 | 0.048 → 0.047 | **0.6** → 15.8 | 26 → 3 | **2** → 0 | 1 → 0 | 0 → 0 |
| forest_1km | 100 | 7.1 → 6.9 | 0.1 → 0.1 | 0.057 → 0.058 | 14.4 → 17.6 | 12 → 2 | 0 → 0 | 0 → 0 | 0 → 0 |

Totals over 100 runs: collisions 2 → 0, out of charge 1 → 0, separation violations 65 → 14 (in 47 → 11
runs), worst separation 0.6 → 15.5 m. Finds, score and 10-second reports did not move beyond the
run-to-run spread. Two intermediate versions were measured on the same 100 jobs and rejected
(a3cb069: 56 collisions, the traced ones landing drones hitting the ground; 46dc3c2: 40 flat
batteries, landers deadlocked); see 07 D36–D40. Caveat: single runs of the "before" batch are not
replayable bit for bit (07 D39); the "now" batch is.

What that means in one paragraph: the organisers' 500 m world finds nearly every site under every
disturbance we inject, and the hard safety constraints now hold in all 100 twin runs; separation
still dips under R_SAFE in about one run in nine (worst 15.5 m against 20). The 1 km world finds
about two thirds of the sites. The 10-second reporting rule `[S24]` is not met at R_COMM 50 in
either world (0 reports inside 10 s). Those two, separation and the 10-second rule, are the
scored risks left in the model; the uavsim backend (L2) is the risk left in the project.

## 1b. RGB-only baseline, 2026-11-16 (the reference for W3.3; awaiting review, brief B01)

Code `5e20fee`: sortie cap (W3.2, 07 D50) and RGB-only 500 m mirror (W3.1, 07 D51). 500 m world,
fleet 8, seeds 1–5 × `baseline`, `fail1`, `fail3`, `ber_1e-4`, `combined` × `R_COMM` 50 and 100 (50
runs), twin only. Source: `eval_results/w31_20261116/` (`by_range.md`, `compare_d40*.md`), made by
`tools/compare_metrics.py` and `tools/compare_batches.py` against `eval_results/d40_20261114/b500`.
Hard constraints over the 50 runs: collisions 0, out of charge 0, geofence exits 0, sorties over
`T_MAX_BATTERY` 0 (longest 19.25 min).

| R_COMM | metric | d40 | w31 |
|---|---|---|---|
| 50 | finds per run | 9.6 ± 0.8 (N=25) | 9.9 ± 0.3 (N=25) |
| 50 | reports inside 10 s per run | 0.0 ± 0.0 (N=25) | 0.0 ± 0.0 (N=25) |
| 50 | connectivity % | 15.0 ± 4.3 (N=25) | 15.3 ± 4.6 (N=25) |
| 50 | appearance → detection (s) | 342.1 ± 82.7 (N=25) | 325.7 ± 69.1 (N=25) |
| 50 | recovery (s) | 261.7 ± 263.4 (N=14) | 165.5 ± 166.5 (N=14) |
| 50 | separation violations | 7 in 5 of 25 runs, worst 15.5 m | 5 in 5 of 25 runs, worst 15.9 m |
| 50 | longest sortie | not measured (20.8–23.8 min in the 2026-11-15 audit) | 18.86 min (max) |
| 100 | finds per run | 9.8 ± 0.7 (N=25) | 9.8 ± 0.5 (N=25) |
| 100 | reports inside 10 s per run | 3.0 ± 1.1 (N=25) | 2.8 ± 1.5 (N=25) |
| 100 | connectivity % | 44.3 ± 5.7 (N=25) | 42.9 ± 6.0 (N=25) |
| 100 | appearance → detection (s) | 264.6 ± 103.4 (N=25) | 266.0 ± 66.7 (N=25) |
| 100 | recovery (s) | 93.5 ± 213.8 (N=14) | 30.9 ± 62.0 (N=8) |
| 100 | separation violations | 2 in 2 of 25 runs, worst 17.1 m | 1 in 1 of 25 runs, worst 13.7 m |
| 100 | longest sortie | not measured (20.8–23.8 min in the 2026-11-15 audit) | 19.25 min (max) |

## 2. The old "what is left" list (superseded by 05 on 2026-11-15)

Kept because 07 and the tests cite `L#` ids. Where each item went: 05 §5. Do not work from this
section; work from 05.

### 2.1 Must happen before the hand-in

| # | Task | Why it matters | Where | Size |
|---|---|---|---|---|
| L1 | ~~Commit the work~~ **done 2026-11-14** (74d98df … 291ac00 on branch `claude/ui-terrain-improvements-1c0e17`, not pushed, not merged to `main`) | One bad edit away from losing three days | `git status` | minutes |
| L2 | **uavsim backend on Ubuntu/Docker** (Phase 6): MAVLink per drone from the manifest, ROS 2 camera, ArUco decode, land on own pad, never RTL `[S6][S7][S8][S9]` | The scored run is the organisers' simulator `[S29]`. Everything so far is our twin. This is the largest risk in the project | `cdawn/backends/uavsim*` (does not exist yet) | days |
| L3 | **Re-run the disturbance profiles** (`fail1`, `fail3`, `ber_1e-4`, `combined`) on the final code, both worlds, ≥ 5 seeds | The evaluators switch drones off and raise the bit-error rate `[S25]`. **Done 2026-11-14** for 74d98df and 291ac00 (§1); re-run after any autonomy change | `python -m cdawn.eval.batch …` | 1–2 h compute |
| L4 | **Separation** (§3.4): get violations to zero. **Partly done 2026-11-14** (07 D36–D40): 65 → 14 violations in 100 runs, worst 0.6 → 15.5 m; not zero | "Min inter-UAV separation" and collision count are in the metric table `[S30]`; R_SAFE is an evaluator parameter `[S22]` | `cdawn/autonomy/safety.py` | 1–2 days |
| L5 | **10 s reporting** (§3.3): decide and state what we can meet at R_COMM 50 | `[S24]` is a stated rule. Today 0 reports arrive inside 10 s at R_COMM 50 | `cdawn/autonomy/{relay,market}.py` | 1–3 days |
| L6 | **Report, figures, demo video, reproducibility steps** (Phase 7) | The deliverable `[S39]` | `docs/`, `eval_results/` | days |
| L7 | **Frame rate** (B4.6): open the console in a normal browser tab and write down the fps shown bottom right | Marked SKIPPED in 06: the embedded pane throttles animation | browser | minutes |

### 2.2 Should happen

| # | Task | Notes |
|---|---|---|
| L8 | Run the CEM policy tuner to completion and validate on held-out seeds (Phase 5.3, M10) | Objective should be the priority score with a hard penalty for any collision, flat battery, geofence exit or separation violation |
| L9 | Fleet-size sweep (G8) | `[S34]`: fleet size is ours to choose but large fleets are discouraged; a sweep gives the argued number |
| L10 | Bigger evaluation: ≥ 20 seeds per setting, paired comparison | Runs replay bit-for-bit, but outcomes swing with tiny code changes; 3 seeds told us nothing (see 06 §D, 2026-11-13) |
| L11 | Ask the organisers the six open questions in 03 §5 | Log format `[S33]`, battery swap, whether BER applies to telemetry |
| L12 | ~~Truth-side ground collision check in the twin~~ **done 2026-11-14** (07 D35); it immediately found landing drones diving into the ground (D38) | The twin checks drone–tree and drone–drone contact but **not drone–ground**. With 80 m of relief (D20) a drone could fly through a hill and nothing would be logged. No run so far went below ground (traces in 06), but the check must exist |
| L13 | Outer hold ring out of radio range | Hold slots for sysid ≥ 6 are 73.5 m from the mast, outside R_COMM 50. Mules now use delivery slots (D27), but a drone *holding* there cannot hear a landing clearance and falls back to the timed rule |
| L14 | False and unconfirmed reports | The GCS list counts every report, including thermal/LiDAR type-only ones and false alarms; in one run it held 8 entries for 4 real sites. See §3.1 |

### 2.3 Housekeeping

- ~~Tests write run logs into `runs/`~~ done 2026-11-14: the console test logs to a temp dir; `runs/` is git-ignored for new console sessions.
- `window.cdawn` in `web/app.js` is a debug handle used for verification. Keep it on purpose or remove it.
- ~~`tools/_tab.py`~~ done 2026-11-14: replaced by `tools/compare_batches.py`.
- `.claude/launch.json` starts the console for the preview pane. Decide whether to track it (git-ignored for now).
- ~~Replay-determinism test~~ done 2026-11-14 (`tests/test_truth_checks.py`, two processes, different hash seeds) and the cause of the one real non-determinism fixed (BLAS threads, 07 D39).
- Memory and docs: 05 status boxes and 06 §D are current as of this file's date.

## 3. Making the model more accurate

Each item says what is wrong today (with the evidence), what to change, and what it should buy.
"Expected effect" is our judgement until a batch measures it.

### 3.1 Detection and confirmation

**P1 · Stop accepting single-look, type-only reports (proposal, high value).**
Today a thermal cue above `belief.candidate_snr_report` or a LiDAR cue above
`belief.lidar_returns_report` becomes a report straight away, and the twin's false alarms can cross
those thresholds. Change: treat confirmation as a sequential test. Keep a log-likelihood ratio per
candidate, add evidence from each new look (distinct viewpoint for thermal `[S42]`, new returns for
LiDAR), report at an upper threshold and reject at a lower one (Wald's sequential probability ratio
test). The two thresholds come from the false-alarm and miss rates we are willing to accept, which
are scoring choices and belong in `scoring:`. Expected effect: far fewer false reports, and honest
"unconfirmed" counts.

**P2 · A sweep-width model instead of "inside the footprint = seen" (proposal).**
The belief update treats every cell inside a footprint the same. Search theory describes a sensor
by its lateral range curve (probability of detection against distance off track) and the area under
it, the sweep width (Koopman; source R1). Change: give each sensor a lateral range curve, derived
from the same decode and SNR models we already have evaluated at the slant range to each cell, and
thin the belief by that. Expected effect: the belief stops over-crediting the edges of the frame,
so lanes and revisits land where they are needed. D29 already made each sensor thin only its own
footprint; this is the continuous version of the same idea.

**P3 · Fly as low as the measured canopy allows (proposal, high value in the 1 km world).**
Plates decode only within about 35 m `[S15]` (12 of 30 at 35 m, none beyond in our fit). Over
unmeasured forest the drones cruise at prior canopy + clearance, 50 m and more. Changes:
(a) after the first pass has measured a sector's canopy, re-sweep its open cells at decode height;
(b) lower `policy.canopy_clearance_m` (8 m) once LiDAR height noise (0.3 m) and tree sway justify a
smaller number; (c) send the canopy map the GCS already holds back to the drones in the plan, so a
drone entering a sector another drone measured does not fall back to the 42 m prior.
Expected effect: more marker decodes (full credit and a marker id) instead of type-only reports.

**P4 · Re-fit the decode curve on real frames (Phase 6.2).**
The curve is fitted to five points from the manual `[S15]` and the table is not monotone (07 D7). Once
the uavsim backend runs, log decode outcomes against pixel size and re-fit. Expected effect: the
search height and lane spacing stop depending on a five-point fit.

**P5 · Two-estimate geolocation.**
Pointing error dominates position error (01 §2, D4). Reporting the mean of two looks from different
bearings shrinks it. Matters because a find only counts if it lands within the match radius, which
the organisers have not published (03 §5).

### 3.2 Search planning

**P6 · Plan for the site that always appears at 30 minutes (proposal, cheap, rule-derived).**
`[S12]`: the last site appears at exactly 1800 s, anywhere, uniformly. That is public. Today the
belief gets a birth term for it but the *fleet* is not prepared: drones launched together are
mostly on the ground swapping batteries around then. Change: schedule the rotation so that the
largest possible number of fresh drones is airborne at 1800 s and start a full fast re-sweep then.
Expected effect: the last site, which every team must find late, is found minutes sooner; "time
from appearance to detection" is scored `[S36]`.

**P7 · Several sectors per sortie (proposal).**
In the 1 km world a sortie is mostly transit. D29 made sectors three lanes wide; the general answer
is to give each drone a tour of sectors sized to its usable endurance (an orienteering problem:
maximise belief collected along a path with a time budget), deliver once, and repeat.

**P8 · Split the area between drones before planning paths (source R2).**
DARP divides an area into one connected region per robot, sized equally or by weight, and then
plans a coverage path in each. Benefit for us beyond coverage: drones stop crossing each other's
paths, which is where separation dips come from. The authors publish code (Java and a Python port);
check the licence before reusing any of it.

**P9 · Probability-weighted coverage instead of fixed lawnmower lanes (source R3, R4).**
Ergodic search spends time in each area in proportion to the probability that a target is there,
and has been applied to multi-UAV search with terrain, camera footprint and a target distribution
that changes over time, which is our problem. A cheaper middle route from the same literature:
choose per sector between "cover everything once" and "go where the belief is" (R4). This is a
research-size change; do it only if P6–P8 leave the finds short.

**P10 · Allocation that survives a GCS outage (source R5, R6).**
All tasking comes from the GCS. In a GCS outage `[S25]` drones finish their task and then wait. The
standard decentralised answers are CBBA (each drone bids on a bundle of tasks and the fleet reaches
a conflict-free assignment by consensus over whatever links exist) and Dec-MCTS (each drone plans
its own action sequence by tree search while sharing a compressed view of its plan; reported to hold
up under badly degraded communication). CBBA is the smaller step from our auction.

### 3.3 Communication and the 10-second rule

The arithmetic first. At R_COMM 50 with relays 40 m apart, a spine to the far corner of the 500 m
world (about 600 m) needs about 14 relays and the 1 km world about 30. With 8 or 12 drones,
whole-area coverage inside the deadline is not possible, and the feasibility analyser says so
`[S32]`. So the question is how much of the area, for how much of the time.

**P11 · A moving connected cluster instead of a fixed spine (proposal).**
Keep the fleet together as one connected group that sweeps the area as a front, with one or two
drones strung back toward the GCS. Inside the group every detection reaches a neighbour at once;
the chain to the GCS is the part that breaks. Report honestly which fraction of detections arrived
inside 10 s.

**P12 · Hand reports to whoever is heading home (proposal).**
A drone with a report flies all the way back. Delay-tolerant networking does better: give a copy to
any drone met on the way that will reach the GCS sooner (it is returning, or it is closer). The mesh
already does store-and-forward per node; what is missing is choosing the carrier on purpose.

**P13 · Recurrent connectivity (source R7).**
Let drones leave radio contact and require them to come back at planned times or places. The
exploration literature calls this recurrent connectivity and has algorithms that plan the
rendezvous. Our mule behaviour is the unplanned version of it.

**P14 · Place relays by measured link quality, not distance (source R8).**
We space relays at a fixed fraction of R_COMM. CARA places them where the estimated link quality
says the link is about to fail and reports using fewer relays than a distance rule. Our link model
already produces packet delivery ratio per link, so the input exists.

### 3.4 Safety

**P15 · Replace the push-apart rule with reciprocal velocity obstacles (source R9, high value).**
*Built 2026-11-14 as a sampled RVO plus a radio-horizon speed limit and landing right of way (07
D36–D40); results in §1. What is left: the remaining 14 violations in 100 runs are untraced.*
Evidence: minimum separation still dips to 15–19 m in some runs against R_SAFE 20 `[S22]`. The
safety layer predicts the closest approach for each pair and adds a sideways push and a vertical
split. That is a heuristic: with three or more drones the pushes can cancel or chase each other.
ORCA gives each drone a set of allowed velocities per neighbour, with each of the pair taking half
the responsibility, and picks the allowed velocity closest to the wanted one by solving a small
linear program; the 3D version exists with a reference library (RVO2-3D). It only needs neighbours'
positions and velocities, which our beacons carry. Keep our floor, fence and landing rules on top.

**P16 · Reserve landings by time, not by queue.**
D32 gives each drone a wait to budget for. The stronger form is a reservation: each drone holds a
landing time window issued by the GCS and flies to arrive in it, so nobody hovers in a queue at all.

**P17 · Ground collision in the twin (L12).** A model-fidelity gap, listed here so it is not lost.

### 3.5 Energy

**P18 · Measure consumption in flight and correct the model.**
The return trigger trusts the power model. The GCS already computes measured drain over model drain
per window for the battery-fault alarm (D12). Feed the same ratio back to the drone's return-energy
estimate, so wind, hills and an ageing battery move the trigger without anyone retuning `k_safety`.

### 3.6 Evaluation honesty

- Report means with the number of seeds and the spread, and compare versions on the same seeds.
- Put the determinism test in (2.3): it is what lets a judge replay a logged run.
- Show the truth-matched count beside the reported count in the console's judge view (L14).

## 4. Making the console better

Done so far (D26): terrain from the height raster with contours, sun and shadows, the forest drawn
tree by tree from the twin's list, aircraft glyphs with ground track and trails, belief tint, dark
layout. Next, in order of value for the demo video and for a judge using it live:

| # | Idea | What it gives | Size |
|---|---|---|---|
| U1 | **Cinematic follow camera** (§5): v1 built, see 5.7; motion still to be judged in a real browser | The demo video; also the fastest way to see what one drone is doing | v1 done; half a day to finish |
| U2 | **Timeline with replay**: a bar under the scene with the mission clock, markers for detections, failures and hot-swaps, and a scrub handle that replays from the run's own log | Lets a judge jump to "what happened at 12:40". Every run already writes `events.jsonl` | 1–2 days |
| U3 | **Minimap** (top-down, always on) with drones, links, sectors in progress and found sites | Orientation when the main view is following one drone | half a day |
| U4 | **Record button** using the browser's own canvas capture, writing a video file | The demo video without screen-capture software | half a day |
| U5 | **Selected-drone card**: battery and height sparklines, current task drawn on the terrain, its radio neighbours highlighted | The "why is it doing that" view | half a day |
| U6 | **Found-site cards** with the detection thumbnail slot, type, time since appearance, delivery latency, and confirmed / type-only / unmatched (judge view) | Makes the scored quantities visible per site | half a day |
| U7 | **Disturbance feedback**: a banner and a pulse on the affected drone or link when the operator injects something, then the recovery time when the swarm has re-planned | Shows resilience, which is what Stage 2 is about `[S25][S30]` | half a day |
| U8 | Role colours that also differ by **shape** on the glyph and in the legend | Colour-blind safe; role is the most-read attribute | hours |
| U9 | Keyboard shortcuts for camera shots, speed and select-next-drone; a help overlay on `?` | Live operation without hunting for buttons | hours |
| U10 | Scene detail: undergrowth and grass in clearings drawn from the cover map, cloud shadows, a water line in valley floors from the height raster, time-of-day presets | Looks; all derivable from data we already send | 1 day |
| U11 | Performance: draw aircraft as instanced meshes, cull tree tiles behind the camera sooner, cap shadow resolution on weak GPUs | Head-room for 24 drones and laptops | half a day |
| U12 | Panel layout: tabs for report and log, a collapsible right column, a compact mode for 1366 × 768 | Evaluation laptops are not all 1080p | half a day |
| U13 | **One console for both simulators** (the user's idea, 2026-11-19; B06 decides): the same 3D view and panel on the twin and on `uavsim`; the server gets a `uavsim` source that reads the runner's live state (`runner._log_state`, the twin's payload) and forwards panel commands to the runner's `--panel-port` (`inject.py`, 07 D156). 11 §5 item 9 | The evaluator watches and disturbs the scored simulation in our panel, beside Gazebo's own window; you watch a run on the simulator machine from the Mac over an SSH tunnel | about a day + one `uavsim` flight (estimate) |
| U14 | **Pick the simulator without a choice screen** (idea; B06 decides): connect to a running `uavsim` runner if its panel port answers, else start the twin; a TWIN / UAVSIM badge always on screen (11 §4.8); a backend switch in "New run" for demos | An evaluator lands on the scored simulation by default and cannot judge the twin by mistake | hours |
| U15 | **Their world in our view in `uavsim` mode** (idea; B06 decides): the 726 trunks from their fixed `worlds/fragments/roi_forest.yaml` (`generator_seed` 20251007; a run's `--seed` moves only the sites), read from their install at start-up and sent in `init`, drawn instanced; the twin keeps its own forest (it plants trees elsewhere). Display only: never reaches `cdawn/autonomy` (03 S17) | The view matches Gazebo tree for tree | hours |
| U16 | **Their Iris model** from `../upstream/uavsim/models/` for the drones in both modes, LGPL-3.0 notices kept (`NOTICE.md`, `model.config`) | Same aircraft as in Gazebo | hours |
| U17 | **Not chosen: Gazebo's own scene in the browser** (`gzweb` with the websocket server plugin): a build inside their container, scene only, no panel overlays | Recorded so nobody re-opens it without a reason | – |
| U18 | **Their whole look** (the user, 2026-11-19, B06): their grass ground (`grasspatch_visual`, 1 156 tiles), the 100 boundary posts and the origin axes, their GCS site, and their site objects (tent, wreckage, crate, ... with the ArUco plate, `worlds/templates/rois.sdf.j2`) drawn **where our swarm reports a site**, never where the truth puts it; true positions only in judge view, labelled, twin only (in `uavsim` the console never reads their truth during a run, 11 §1). After U15/U16, before B06 step 6's build, timeboxed to about half a day. **Built 2026-11-19 (07 D172)** except their GCS shelter, mast and windsock | The view matches Gazebo; a found site appears as their object, which reads on the demo video | half a day (estimate) |

U13-U16 are console work that 00 §6 freezes as cosmetics, except U13 and U14, which 11 §5 item 9 already plans. **The user wants U13-U16 in the hand-in (2026-11-19)**: the demo video (05 §2, recorded by Sun 29 Nov) shows this view, so the freeze is lifted for them, in this order: U13 and U14 first (the scored simulation in our panel), then U15 and U16, all before the video. B06 records it with a 07 D# and keeps U13-U14 ahead of anything cosmetic.

Rule for all of it (04): nothing about the world is typed in `web/`. Sizes and distances come from
the `init` message (extent, canopy height, cell size), as the existing camera code already does.

## 5. Cinematic drone-follow mode

### 5.1 What it is

A camera that stays with one aircraft and frames it like a film shot, plus an "auto director" that
changes shot and subject by itself. The current **Chase** button is the simplest case: it eases the
camera toward a point behind the selected drone.

### 5.2 Shots

Distances are multiples of one length, `span` = tallest tree + a few belief cells (what Chase uses
now), so the framing is right in both worlds without a typed number.

| Shot | Camera | Looks at | Use |
|---|---|---|---|
| Chase | behind and above, in the drone's own heading frame | a point ahead of the drone along its velocity | default follow |
| Lead (reveal) | ahead and slightly above, facing back | the drone, forest behind it | arriving at a site, the hero shot |
| Orbit | circles the drone at constant radius and height | the drone | confirm orbit, a relay on station |
| Top-track | straight above, north-up or heading-up | the drone and its sensor footprint | showing a sweep and its lanes |
| Fly-by | a fixed point beside the path ahead; re-placed when the drone has passed | the drone | variety between long shots |
| Site reveal | starts on the found site, pulls back to include the drone | the site, then both | the moment of detection |

### 5.3 Motion: what makes it look smooth

1. **Critically damped spring, not a fixed lerp.** Each camera quantity (position, look-at point,
   field of view) follows its target through a spring with no overshoot. The usual closed form is
   the "smooth damp" from *Game Programming Gems 4* ch. 1.10, the same routine Unity ships and the
   one the `camera-controls` library uses (sources R10, R11). It takes a smoothing time in seconds,
   so it behaves the same at 30 and 144 fps. A fixed per-frame lerp factor does not.
2. **Look ahead.** Aim at position + velocity × a fraction of a second. The drone then sits slightly
   behind centre and the frame shows where it is going.
3. **Smooth the heading separately.** Build the camera offset in the drone's heading frame and
   spring the heading angle itself (shortest way round). Otherwise the camera swings through the
   drone when it reverses, a known fault of naive chase cameras (source R10).
4. **Keep the camera out of the ground and the trees.** Clamp its height to the terrain under it
   plus the canopy height there (the client has both the height raster and the tree list), and
   never below the drone's own altitude on low shots.
5. **Cut or blend on purpose.** Blend between shots of the same subject over about a second; cut
   (no blend) when the subject changes or the camera would have to fly through the forest.

Drone-cinematography research states the same goals for real camera drones: smooth motion, no
occlusion of the subject, and shot framing rules, optimised together in real time (source R12).
We are only moving a virtual camera, so springs are enough, but the cost terms are a good checklist.

### 5.4 Auto director

- Holds a shot for 8–12 s, then picks another shot of the same drone, weighted so the same one
  never repeats.
- Changes subject on events it already receives in the state message: a detection (go to that
  drone, Site reveal), an injected failure (go to the failed drone, then to whoever takes over its
  task), a relay hot-swap, a landing.
- With no events, cycles through airborne drones, most recently changed role first.
- Any mouse drag hands control back to the operator.

### 5.5 Cinema presentation

- Key `C` or a button: hide the side panels and the KPI strip, add thin letterbox bars and a
  lower-third caption (drone name, role, height above ground, battery, current task). All of the
  caption comes from the state message.
- Combine with the record button (U4) for the demo video.

### 5.6 Build plan

1. `web/scene/director.js`: `smoothDamp`, shot definitions as functions of (drone position,
   heading, velocity, span) returning camera position and look-at point, and the director state
   machine. No world numbers.
2. `web/app.js`: replace the Chase branch in `animate()` with `director.update(dt)`; add the shot
   buttons and the cinema toggle; disable orbit controls while following and restore them on drag.
3. Check by eye in a normal browser tab: every shot on a sweeping drone, on a relay, during a
   landing, and through a role change; no camera inside terrain; no swing on reversal.

### 5.7 What is built (v1, 2026-11-13, 07 D34)

Built: `web/scene/director.js` and its wiring in `web/app.js`. **Follow** button (or `F`) follows the
selected aircraft, or the first airborne one. Shots: Chase, Lead, Orbit, Top, Fly-by (buttons or keys
`1`–`5`); `[` and `]` change aircraft; mouse wheel changes distance; a drag or `Esc` hands the view
back. **Auto** (`A`) changes shot every 8–12 s, moves on when the subject lands or fails, and cuts to
the drone that just reported a site. **Cinema** (`C`) hides the panels, adds letterbox bars and the
lower-third caption, and turns the data tints off. Springs are the smooth-damp form (5.3 item 1);
heading is eased the short way round; the camera is clamped above ground and canopy.

Checked in the embedded browser: follow starts, every button and key path runs without a script
error, cinema view and caption show, `Esc` restores the free camera and field of view
(screenshots `docs/img/console_follow_chase.jpg`, `console_follow_cinema.jpg`).

**Not checked: the motion itself.** The embedded pane renders about one frame a second, so blends,
the fly-by re-placement and the orbit could not be judged for smoothness. Look at each shot in a
normal browser tab before recording. Not built yet from this section: the Site-reveal shot, cutting
on injected failures and hot-swaps (the director only reacts to detections and to its subject
landing or failing), and the record button (U4).

## 6. Sources (candidates for the 03 ledger; abstracts only, read before quoting)

| ID | What | Where |
|---|---|---|
| R1 | Search theory: lateral range curve, sweep width, coverage; origin with Koopman | US Coast Guard, *Theory of Search*: https://navcen.uscg.gov/sites/default/files/pdf/Theory_of_Search.pdf · sweep-width modelling example: https://arxiv.org/pdf/2304.00983 |
| R2 | DARP: divide an area into one region per robot, then plan coverage in each. Kapoutsis, Chatzichristofis, Kosmatopoulos, *J. Intelligent & Robotic Systems* 86, 2017, doi:10.1007/s10846-016-0461-x | https://zenodo.org/records/2591050 · code https://github.com/athakapo/DARP |
| R3 | Ergodic multi-UAV search with terrain, camera model and a changing target distribution (HEDAC family); comparison of ergodic methods with lawnmower sweep | https://arxiv.org/html/2503.11235v1 · https://arxiv.org/pdf/2008.07436 |
| R4 | Choosing between coverage and probability-led routes for search and rescue | https://research-information.bris.ac.uk/en/publications/probability-informed-uav-route-generation-in-a-search-and-rescue-/ |
| R5 | CBBA: consensus-based bundle algorithm. Choi, Brunet, How, *IEEE Trans. Robotics* 25(4), 2009 | https://dspace.mit.edu/handle/1721.1/52330 |
| R6 | Dec-MCTS: decentralised tree search for multi-robot active perception. Best, Cliff, Patten, Mettu, Fitch, *IJRR* 38, 2019 | https://opus.lib.uts.edu.au/handle/10453/135053 |
| R7 | Multi-robot exploration under recurrent connectivity (Banfi et al. are the usual references; found only as citations) and an adaptive multi-UAV version | https://link.springer.com/10.1007/978-3-030-94822-1_48 |
| R8 | CARA: connectivity-aware relay placement from estimated link quality, *Sensors* 2022 | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9737801/ |
| R9 | ORCA: optimal reciprocal collision avoidance, 2D and 3D, with the RVO2-3D library. van den Berg, Guy, Snape, Lin, Manocha | https://gamma.cs.unc.edu/ORCA/ · https://github.com/snape/RVO2-3D |
| R10 | Damped springs for camera motion; chase-camera pitfalls in three.js | https://www.ryanjuckett.com/damped-springs/ · https://discourse.threejs.org/t/solved-smooth-chase-camera-for-an-object/3216 |
| R11 | `camera-controls` for three.js: smooth-time damping, look-at transitions, fit-to-box | https://github.com/yomotsu/camera-controls |
| R12 | Autonomous drone cinematography: smooth, occlusion-free, guideline-following trajectories in real time. Bonatti et al., 2018 | https://arxiv.org/abs/1808.09563v1 |
| R13 | Long-term area coverage and radio relay positioning using swarms of UAVs: relay drones that also take part in the coverage instead of relaying only | https://arxiv.org/abs/1810.12383 |
| R14 | Banfi, Quattrini Li, Basilico, Rekleitis, Amigoni: Asynchronous multirobot exploration under recurrent connectivity constraints, ICRA 2016; journal version Autonomous Robots 42(4) 2018 | https://link.springer.com/10.1007/s10514-017-9652-y |

Not everything above should be built. The order for the hand-in is 05, not this file.

## 7. Ideas added 2026-11-15 and the status of every proposal

`I#` ideas come from the strategy review of 2026-11-15, the team's Stage 1 report (**ST1**) and the
superseded 18 Oct build manual (**BM**). Effects are our judgement until a batch measures them.

| ID | Idea | From | Status |
|---|---|---|---|
| I1 | Connected sweep line: every drone both sensor and relay, the fleet sweeps as one line anchored at the forest edge nearest the GCS (the concrete form of P11) | review | **promoted → W3.3** |
| I2 | Report first, image after: the text report is its own small priority packet | review | **promoted → W4.1** |
| I3 | Packet size and redundancy chosen from the measured delivery ratio; simple repetition or block coding for the report | review | **promoted → W4.2** |
| I4 | Sortie capped in time at `T_MAX_BATTERY` as well as in energy | review (03 C10) | **promoted → W3.2** |
| I5 | Fixed-role baseline on the same seeds as the control group; "baseline is also a complete, submittable entry" | ST1 §7.1; BM §4 | **promoted → W6.2** |
| I6 | RGB-only sensor list in the scored-world mirror | review | **promoted → W3.1** |
| I7 | Two independent position estimates per decode (ray to ground, and a pose solve from the marker's own square) with a learned gimbal pointing bias | BM S6, F5 | not promoted. Promote only if organisers' match radius is under 2 m (00 §5 Q6) or W1.4 measures error over 2 m |
| I8 | Failure-injection rehearsal and portability drill as a scored batch | BM S13 | **promoted → W9** |
| I9 | Replay room: the judges scrub a timeline built from the mission log only (same as U2) | BM F7 | **promoted → W7.4**, last in W7 |
| I10 | Height and speed chosen to maximise finds per unit energy from measured curves | BM F6 | not promoted. The sweep line fixes height and speed from W1.5; revisit only if the optimum is shown not to be flat |
| I11 | Two-tier search: plate candidates from high up, descend to decode | BM F3 | not promoted. Plates are in the open and the line already passes at decode height |
| I12 | Per-drone drain factor measured in flight feeds the return trigger (same as P18) | ST1 §5.1 | not promoted; W3.2's time cap bounds the risk |
| I13 | Pivoting line (a "clock hand" about the forest-edge midpoint) to cut link relays at `R_COMM` 50 | review | not promoted. Consider only if W5.3 shows the rigid line cannot hold the area at 50 m with the chosen fleet |
| I14 | Learned relay placement and causal link diagnosis | ST1 §5.4, §6 | dropped for Stage 2 (00 §6) |
| I15 | **Conveyor repair (i), the floor: no local repair.** A lost drone's slot rides outward one slot per step and leaves at the far end; its later turns on the roster are holes too, one every `fleet_needed` steps. Safe at every loss rate by construction (clock slots, 07 D92). Measured (no repair): chain whole again 0–983 s after a loss at slot 16 … slot 1 at `R_COMM` 50 (harness, `eval_results/b02_worker4_20261117/step2_attempt3c_rcomm50.md`), 460 s after `fail1` at `R_COMM` 100 in the twin (`…/step3_twin_final/fail1_s1_r100.json`), until the lost drone's next turn reopens a hole | brief B02 step 4 | **the floor; in force** (07 D97) |
| I16 | **Conveyor repair (ii): silence-timed move by the inboard neighbour**, after a silence `T_s = beacon × ln ε / ln p` long enough for the loss `p` it measures on its other neighbour (ε = 1e-6: 12 s at 30 %, 27 s at 60 %, 131 s at 90 %, never at 100 %: arithmetic), with a drone that hears nothing leaving its slot on a shorter timer, timing its climb from the clock so it misses the scheduled return traffic. **Does not fill a hole** (07 D97): drones on the chain change only at a launch or an exit, so a move along the chain only moves the hole. Moving the inboard drone outward moves the hole one slot **inward**, toward the mast, which cuts off more of the line; the moved drone adopts the entry one step earlier and its sortie shortens (safe). Repeated, the hole reaches the gate and the next launch fills it: recovery ≈ k × (T_s + slide) + up to one period for a loss at slot k, against (n − k) periods riding out (estimate). Better than (i) only for losses near the mast. Its safety is probabilistic (ε per move), and the hard constraints are zero-tolerance | brief B02 step 4 | **rejected** (07 D99): it only moves the hole |
| I17 | **Conveyor repair (iii): the GCS orders it when it can name the lost drone**, and only drones it can reach act. The GCS cannot tell a lost drone from one flying with its radio off: both go silent. It can name a drone as lost only on positive evidence it is not flying: silent longer than its remaining endurance (`silent_past_endurance`), minutes after the event. Same hole-moving limit as I16 | brief B02 step 4 | **rejected** (07 D99) as a repair; its positive-evidence test may serve the hand-over of I18 |
| I18 | **A spare takes the lost drone's later turns on the roster** (removes the recurring hole of I15; the only option that adds a drone). Safe only if the owner then cannot launch on the same turn: (a) a pad drone launches on its turn only if it has heard the GCS or a neighbour since it landed (a deaf drone stays down: radio off, or bit-error rate near 1); (b) the GCS hands a turn to a spare only for an owner it has named lost on positive evidence (I17) and has not heard since, and every pad drone that hears the GCS takes its turns from the GCS's versioned roster; (c) with no plan heard for `health.fallback_return_s`, a pad drone falls back to the manifest roster, where spares have no turns. Residual risk: an owner alive on its pad that hears its neighbours but none of the GCS's plans, and is not heard by the GCS, for longer than the hand-over wait; both launch, and two entrants for one step meet at the waiting point. Probability bounded by the loss on the 6–10 m apron links over that wait (estimate; needs a measurement before it is called safe) | this session | **promoted** (07 D99): as a hand-over by the GCS with an effect time, which removes the residual risk written here; brief B02 fifth session, step 5; not built |
| I19 | **Fill faster**: hold the sweep still while the chain fills, so slots do not move and a slide can use nearly `v_max` (fill period ≈ 25–35 s instead of 58–70 s; estimate). Appearance → detection is 0–18 s for sites that appear after the chain is full and 339–948 s for those during the fill (14 steps, full at 986–1060 s at `R_COMM` 100; `…/step3_twin_final/`), mean 383 s against the 80 s target | this session | **promoted** (07 D100): brief B02 fifth session, step 4 |
| I20 | **Give the safety layer the clock schedule's intent**: the straight-line closest-approach test flags 4016–4354 conflicts per twin run at `R_COMM` 100, 2959–3218 of them changing a command, between drones 28–61 m apart on curved or stopping paths (an entrant braking at its waiting point, the gate drone, the arm's neighbours; `eval_results/b02_worker4_20261117/step3_interventions_trace.txt`). Conveyor drones could test the scheduled positions of the drones they hear (a function of the clock and the entry step in the beacon) instead of extrapolating | this session | **promoted** (07 D98): brief B02 fifth session, step 6 |
| I21 | **Two landings at once on apron pads `R_SAFE + buffer` apart** after a `T_MAX_BATTERY` drop: the organisers' apron (pads 6 m apart, about 18 × 30 m) has pairs of corner pads 25–35 m apart, so an unwind could land two drones at a time there, nearly doubling the landing rate for the first pair. Needs the arrival tracks and D128's apron rule extended to two landers. Estimate, not flown | B02 sixth session, F2 (07 D130) | not promoted |
| I22 | **Land a drone that cannot reach the apron in time in open ground** (inside the fence, west of the forest, away from the arm and the return track) instead of letting it run flat on its slot: no flat battery and no fall, but the drone is not home and `uavsim`'s ground there is not known to be clear. Estimate, not flown | B02 sixth session, F2 | not promoted; **2026-11-18, B04 step 4:** landing straight down instead (07 D141) hit a tree in 8 of 46 descents over the forest in the twin, so a landing on ground known to be open is the next attempt; **built the same day** (07 D142, `41a94e3`): 46 of 46 given-up drones landed outside the search area in twelve late-drop flights, 0 hard-constraint events. Still open: sensing a clear landing site (a map with trees outside the search area falls back to D130) |
| I23 | **Time an unwind's landings by each leaver's own pad**, not the slowest and fastest of all pads (`Schedule._space_unwind`): about 5–12 s a landing at `R_COMM` 100 (twin schedule); a handed-over turn flies from another pad, so the leaver's pad must be the one that flies it. Estimate | B02 sixth session, F2 | not promoted |
| I24 | **A shorter conveyor step at `R_COMM` 50** (slow the sweep, or hold it during the slide, so the slide uses more of the vehicle's speed): the step falls from 59.5 s to 47.0 s (sweep 4.5 m/s) or 43.4 s (3.5 m/s), but the line stays 16 slots, held by the apron (landing then take-off hold, 60.1 s a period); analyser, `eval_results/b02_worker7_20261118/f6_o1_step.txt`. Estimate | B02 seventh session, F6 (O1) | rejected by arithmetic (07 D133) |
| I25 | **The conveyor's split between arm relays and search slots follows the sweep**: one chain of slots one hop apart, the arm as long as the reach from the gate to the line's start (at least a fixed minimum, folded in the Z where the reach is shorter), the freed relays extending the line. 94.0 % of the area at `R_COMM` 50 with 16 slots against 75.5 % of the width today (arithmetic, `f6_o2_estimate.txt`); the line slides east–west as the arm grows, so the sweep slows | B02 seventh session, F6 (O2) | **promoted** (07 D133): brief B02 seventh session, F6 |
| I26 | **Spare drones search the strip beyond the conveyor line and carry finds home** (store-and-forward, P12): the apron is busy 60.1 s of each 65.6 s rotation period at `R_COMM` 50, and an extra sortie needs 60.1 s more of it. Estimate | B02 seventh session, F6 (O3) | rejected by arithmetic (07 D133) |
| I27 | **A wider relay spacing at `R_COMM` 50** (`policy.relay_spacing_fraction` 0.9): about 84 % of the width (estimate), at the cost of the link margin at every range against drones off their schedule (up to 24.8 m at sweep turns in `uavsim`, B08) | B02 seventh session, F6 (O4) | not promoted: trades communication resilience (25 %) |
| I28 | **A spare bridges a lost drone's hole one separation above its slot** (B04 step 2 (a)): it flies the lost drone's own scheduled point 25 m above the search layer, so a silent drone still there is straight below it (rule 3), and both neighbours are in range (47.2 m at `R_COMM` 50); route checked against every scheduled drone, the apron as columns. Estimate before flying (schedule only): a clear route in 22 of 40 losses at 50, 32 of 40 at 100. Flown: connectivity under a loss at 50 higher in 7 of 8, mean 77.7 → 80.2 % (`eval_results/b04_worker2_20261118/try3_s1/`); limited by the apron's launch gaps at 50 | B04 worker, second session | **built** (07 D144) |
| I29 | **Close up**: on a silence, every drone outboard of the hole steps one slot inward, so the hole is at the far end at once | B04 worker, second session | rejected: a silent drone still there is run into (rule 3); a rule that makes a drone that is not heard leave first cascades from one cut link to the gate |
| I30 | **A denser chain at `R_COMM` 100**: hops short enough that a drone reaches across one empty slot (2-connected), so a single loss cuts nothing | B04 worker, second session | not promoted: more slots and a new geometry for the analyser to verify, past step 2's time box |
| I31 | **Do nothing** (08 I15, the floor): the hole rides out one slot per step | B04 worker, second session | the reference for I28 |
| I32 | **The image follows the link too**: above about 3e-3 the 16 kB thumbnail cannot cross 15 hops inside 10 s (2 ms of processing an attempt dominates: about 0.8 kB/s a hop at 1e-2), so the 10 s rule is lost although every text report arrives (`eval_results/w4_ber_20261119/after/`: 4 of 29 and 16 of 30 inside 10 s at 3e-3, none at 1e-2). A smaller crop or lower quality chosen from the measured delivery would bring the image under the deadline; S24 needs "an image", not a size. Estimate, not flown | B04 worker, step 3 | not promoted: past step 3's time box |
| I33 | **Lean repeated beacons in `uavsim`**: the twin's beacons follow the sender's measured links (07 D149); the `uavsim` runner (B09's file) still draws one 64 B beacon a step, so at 1e-2 and above its drones fall back to the positive-clearance hold and miss turns | B04 worker, step 3 | for B05 / B09: one call to `Network.beacon_plan` in the runner's beacon loop |
| I34 | **Station points the airframe can follow (B04 S5)**: the split chain's slot point has velocity steps where the arm length `max(arm_min_m, reach x (1 + slack))` switches and where a sliding slot passes the arm-line corner: scheduled speed 2.5 -> 8.5 m/s in about 1 s (peak 49 m/s^2, 732 deg/s) on B10's slide 7 -> 8, a peak of 13-70 m/s^2 in every station entry against `a_max_mps2` 2.25 per axis; ArduCopter (about 2.4-2.9 m/s^2 flown) fell 10.3 m behind, the twin's airframe 4.4 m. It breaks 07 D120's own rule (no slot faster than a_max / SLIDE_MARGIN). Fix: ease the arm-length switch and round the junction (or time-average the station point over about 3 s), then gate items 1 and 2, the check set and a B05 flight | B04 worker, third session (`eval_results/b04_worker3_20261119/s5_accel.txt`, `s5_twin_track.txt`) | not built: measured cost about nothing (uavsim route to the mast 93.31 % against the twin's 93.41 %; hop 8-9 at most 48.1 m of 50), and a geometry change this close to the freeze needs its own uavsim flight; promote if B05 sees a hop past R_COMM |
| I35 | **Bridge or hand-over after a lost link drone**: when a link drone is lost, the GCS hands its next turns to the spare (07 D118) and drops any bridge (D144) that would still be airborne when that turn starts (D155), so in B05's case the hole is never bridged. **Twin dry run of B05 step 2** (fleet 20, `R_COMM` 50, seed 1, `3cd4cac` + B05 step 1, the same events on the old code; `eval_results/uavsim_b05_20261119/switchoff/`): `uav_16`, turn 17, link slot 3 with 12 slots outboard, switched off at 700 s. `bridge_none` 83 times, no bridge ordered. The planner (`bridge_probe.py`, at 712 s) does return a bridge for the spare `uav_19`, ready on its pad: **take-off at 1252 s (552 s after the loss), on station 1339.3 s (639 s after), off station 1469.7 s, down 2116 s**. The spare's handed-over turn 36 takes off at **1789.8 s (1090 s after the loss)**, before that bridge is down, so the GCS drops the bridge. Connectivity 80.86 % against 93.41 % undisturbed (twin, same case). Not traced yet: why the earliest bridge starts only 552 s after the loss. Options: (a) bridge first, and give turn 36 to a drone with slack; (b) a shorter bridge that is down before turn 36; (c) keep D118's hand-over (today) | B05 worker, step 2 dry run (2026-11-19) | **not promoted: weighed with B04's follow-ups F1–F3 after B05's `uavsim` switch-off flight** (07 D160: B05 owns `cdawn/autonomy`; no change before then) |
| I36 | **Two spares to bridge a hole on a widened line** (07 D199 follow-up, 07 D200): a single spare over a lost drone's slot must stay one separation (`R_SAFE + separation_buffer_m`) from it and reach both neighbours within `bridge_reach_fraction` x `R_COMM`, so it bridges only if the hop is at most sqrt((0.95 R_COMM)^2 - (R_SAFE + 5)^2): at `R_COMM` 50, 40.4 m at 20 m, 39.8 m at 21 m, 36.0 m at 26 m. Every line that flies at `R_SAFE` 21-26 m has hops of 42.5-47.5 m, so no bridge reaches in 475 of 476 (entry, loss step) cases (twin schedule, `eval_results/rsafe_loose_20261122/bridge_reach_*.txt`; 519 of 555 at 20 m). Flown (twin, `fail1` / `fail3` / `relay_loss` at 20, 23, 25, 26 m, seeds 1-2, 24 flights on `19ff025` and 24 on 07 D200's `43f0de9`): 0 hard-constraint events, no bridge above 20 m; with `relay_loss` the route to the mast is 0.771 / 0.838 at 23 m, 0.740 / 0.799 at 25 m, 0.701 / 0.748 at 26 m against 0.932-0.934, 0.885-0.886 and 0.849-0.850 undisturbed (`eval_results/rsafe_loose_20261122/after_43f0de9/`). Two spares, each half a hop from the hole and one separation up, would close hops of up to 0.95 `R_COMM` (two links of about one separation, one of a hop). Estimate, not built | 07 D200 worker | **not promoted**: a new bridge geometry in B05's files two days before the autonomy freeze, for the case of a raised `R_SAFE` with a lost link drone only; known limitation in the report |
| I37 | **The gate gap at a raised `R_SAFE`**: on the schedule alone (no tracking, no radio loss; twin code) the line is cut from the mast for a few seconds every step, while the gate drone has slid more than `R_COMM` from the mast and the entrant, held `R_SAFE + buffer + 1 m` from every sliding drone (07 D115), has not reached the gate; slots 2 to the end lose the route together. It grows with the separation: route to the mast on the schedule 0.947 at 22 m, 0.936 at 23 m, 0.888 at 24 m, 0.874 at 25 m, 0.841 at 26 m (0.95 spacing, the line 07 D200 flies there; `eval_results/rsafe_loose_20261122/schedule_route_095.txt`). The twin's flights reproduce it within 0.012 (0.945, 0.944, 0.932, 0.900, 0.885, 0.849 at 21-26 m). A narrower spacing makes it worse, not better (0.86 at 23 m: 0.874; `schedule_route_fine.txt`), so finer fallback steps were rejected. Ideas: a waiting point for the entrant chosen to relay the mast to the sliding gate drone (07 D115 option B, none at `R_COMM` 50 and 20 m; not checked at 0.95 hops), or a gate slot that slides last | 07 D200 worker | **not promoted**: past the freeze for a case only a raised `R_SAFE` reaches |
| I38 | **1 km: do nothing more** (band line, 07 D222, plus B12's sweep with 07 D223's two early pieces). Twin, R_COMM 50 seeds 1–8 band alone: 4.12 of 10 sites, 3.75 inside 10 s, 0 hard-constraint events (`eval_results/km1000_20261123/band_only_3e4a1c4/`); the frontier fallback 7.5 sites, 0 inside 10 s, 43 separation violations in 10 flights | B13 ideation 2026-11-24 | **chosen to merge now** (safe, beats the fallback on hard constraints and reports) |
| I39 | **1 km: launch windows for the outer search while the line rotates.** Today no spare can take off once the line rotates: the route check lets any later turn move to any spare's pad (07 D99) and every pad is within R_SAFE + buffer of another, so 4 of 6 spares sit on their pads until about 1700 s. Name one spare (a corner pad) as the only hand-over target and exempt excursion drones from hand-overs; their take-offs then need only the line's own columns to be clear (one gap per 74 s period, estimate). Expected: every uncovered lane searched 2–3 times over the mission instead of once late (estimate: sites +2 to +4, reported by store-and-forward, not inside 10 s). Cost about a day in the GCS hand-over code (B05's files). Kill: launches still refused in the twin, or any pair below R_SAFE | B13 ideation | **next, not promoted** |
| I40 | **1 km: a band that moves north and south between passes.** The line's union could cover the west half (it reaches about 470–530 m east of the edge with 24 drones) instead of 27–28 % of the area, every find inside 10 s. Each move unwinds and refills the line (about 14 steps of 74 s, estimate), so two or three bands per mission; the change between lines is new flying. Cost 1–2 days; gain smaller than I39 for sites (the east half stays out of reach) | B13 ideation | not promoted |
| I41 | **1 km: the frontier planner with its separation fixed.** Finds 7.5 / 5.5 of 10 at R_COMM 50 / 100 (twin) but routes to the mast 12 % / 43 % and almost no report inside 10 s, so it gives up most of the communication criterion; its separation has broken in every fix so far (9.3 m in `uavsim`, 8.53 m here) | B13 ideation | rejected (hard constraints, 25 % criterion) |
| I42 | **1 km, R_COMM 100: the gapped pivot ray shifted by half a hop on alternate passes** (branch `b14-pivot-line`; renumber at merge if I42 is taken). Since B14-2 the line at R_COMM 100 is a gapped ray (hop 95 m, lane 53 m): 68.7 % of the area in one pass with fleet 14. Shifting every ray slot 47.5 m inward on odd passes (inward keeps the gate hop in range) would see the rings left between them: 88.2 % over two passes (analyser estimate, `eval_results/b14_20261124/analyser/half_shift_r100_0.95.txt`; the shift itself not checked for separation, timing or the fence). Needs a pass-parity coordinate in `conveyor.Schedule` and `pivot.points`, the slide at each sweep end in `formation._check` and `step_timing`, and `residual.uncovered` over both passes. Twin gain unknown: the 10 spares already fly the rings (9.80 of 10 sites, twin). Gate if built: sites and inside 10 s on the same twin table, 0 hard-constraint events. Estimate 1–2 days | 2026-11-24, B14 follow-ups |
| I43 | **1 km pivot line: put the outer search inside radio reach** (branch `b14-reports`, B14-3; renumber at merge if I43 is taken). Every late report on the pivot line undisturbed is an outer-search drone with no route to the GCS when it sees the site: twin, fleet 24, 31 of 31 late at R_COMM 50 (seeds 1–10, median wait 342 s) and 10 of 10 at R_COMM 100 (gapped ray, seeds 1–5, 185 s); away from the apron those drones have a route 0–4.5 % of their search time at R_COMM 50 and 5–15 % at 100 (`eval_results/b14_reports_20261124/diag_*.txt`, `reach_*.txt`). Nothing on the reporting side shortens it: a report already goes out the second a route exists. Every fix moves drones, so none is built under the motion freeze for the `uavsim` flight of row 0b: (a) at R_COMM 100, a fixed relay spur one separation above the search layer along the ray's centre line (about 10 spares at 95 m reach about 950 m east; the ray crosses it every pass, so the separation and the 3-D reach, `hypot(0.95 R, R_SAFE + buffer)` = 98.2 m, are the work); (b) at R_COMM 100, outer-search lanes over the rings between gapped slots timed to trail the ray, so the drone stays within reach of a slot while it searches; (c) at R_COMM 50, nothing short of a second chain reaches the east half (22 drones at 47.5 m), so the late reports are the price of finding those sites at all. Gate if built: reports inside 10 s up, sites found not down, 0 hard-constraint events, on the B14 twin table, then a `uavsim` flight | 2026-11-24, B14-3 |
| I44 | **1 km pivot line: close a hole left by a lost drone** (branch `b14-reports`, B14-3; renumber at merge). After a loss on station every drone outboard of the hole is cut from the GCS until the hole slides out at the tip (up to (N − q) periods: about 900 s for a loss at the gate at R_COMM 100). No bridge flies on the pivot line: at the ray's 0.95 R hop a spare one separation above the empty slot is 53.7 m (R_COMM 50) / 98.2 m (100) from its neighbours, beyond the 47.5 / 95 m reach `bridge.plan` asks (08 I36's geometry; twin: `bridge_none` on every hole in 10 + 10 `fail1` flights). Cost under `fail1` (twin, fleet 24): 5 of 85 sites late at R_COMM 50 and 7 of 49 at 100 from line drones cut off. Options, all motion: (a) the outboard drones hold one step while the inboard ones slide (07 D205's pause step, applied only outboard of the hole): the hole closes at once, the tip slot stays empty until those drones are out, and each one leaves at its own step from one slot nearer, so no sortie gets longer. **Blocked by the messaging, not the geometry:** the drones that must hold are exactly the ones the hole cuts off from the GCS, so they cannot hear the order. Judged on board from the inboard neighbour's silence, it would be unsafe: a drone whose radio is dead but which still flies its slot would slide into the holder. (b) A bridge at a lower reach margin, R_COMM 100 only (98.2 m against R_COMM 100). Needs a `uavsim` fault flight either way | 2026-11-24, B14-3 |
| I45 | **1 km pivot line: a spare takes over a switched-off drone's entry, version 2** (branch `b14-reports`, B14-4; renumber at merge). B14-4 (07 B14-4, rejected) cut the reconnect time after a lost link drone from 760–929 s to 144–285 s and raised reports inside 10 s under faults. It took the spare from the outer search, so sites found fell at R_COMM 50, and one take-off beside an outer-search drone exposed a 17.18 m pair at an open-ground landing spot. To retry: `main`'s 07 D228 (spots two separations apart) merged first; take over only with a spare holding no outer-search piece and none left to fly, or only where the hole cuts off more drones than the outer search's share of finds; gate on sites found and inside 10 s on the 20-seed fault table, 0 hard-constraint events, then a `uavsim` fault flight. Estimate half a day plus a batch **B14-5 (2026-11-25, branch `b14-takeover2`, twin): built as 07 D233 behind `policy.takeover` (off) and killed after two fixes.** Passed: 0 hard-constraint events, no takeover drone closer than 25.00 m, undisturbed flights event-identical, reports inside 10 s up in every fault cell, R_COMM 100 sites held with reconnect 817 → 82 s and 845 → 148 s. Failed: R_COMM 50 `relay_loss` sites 8.90 → 7.60 on fresh seeds 11–20 with both fixes: the takeover takes a drone idle at 853–889 s whose pad holds the outer search's next take-off window; R_COMM 50 reconnect median 892 → 880 s. To retry: a takeover only where the outer search has no piece left to fly during the takeover's span (it would keep few takeovers before about 1300 s), flown first at R_COMM 100 (`eval_results/b14_takeover2_20261125/`, B14 brief B14-5). **B14-6 (2026-11-26, branch `b14-takeover3`, twin): version 3, 07 D234, gate passed.** A takeover takes a spare only from a surplus (its own drone + 07 D213's bridge reserve + `policy.takeover_outer_spares`, 1). On `59239f8`, switch on against off, seeds 1–20: R_COMM 50 identical (no takeover); R_COMM 100 reconnect median 530 → 107, 653 → 359, 832 → 96 s, inside 10 s up everywhere, sites within −0.10; 0 hard-constraint events; closest takeover drone 25.00 m; R_COMM 75 and fleet 20 no takeover, no lost site. Left: the `uavsim` fault flight (FLIGHTS_PENDING row 0c), then merge; a possible v4 lets the takeover reach a drone the outer search wants for its second round (07 D226) only if it is down first (the 2 lost sites, `eval_results/b14_takeover3_20261125/`) | 2026-11-24, B14-4 |
| I46 | **1 km, R_COMM 50: do nothing to the outer search; present it as delay-tolerant store-and-forward.** Where the late reports come from (twin, `29d5e8a`, seeds 1–5, `runs/km1000/`): 18 of 41 sites found were late, all seen by outer-search drones while the line was flying; at detection the site lay a median of about 460 m past radio range of the planned line (52–870 m; estimate from the schedule, not logged poses). The outer drones find 3.6 of 8.2 sites a flight, 0 on time; without them the on-time count stays 4.6. The literature's answer for a team too small to keep a large area connected is the one we fly: a relay chain whose drones also search (R13) plus drones that leave contact and come back (R7, P13). Cost 0; the report says why. Killed by an organiser answer that every UAV must keep a live route | 2026-11-24, ideation | not promoted |
| I47 | **1 km, R_COMM 50: outer search in radial lanes in the sector the pivot ray points at (planned recurrent connectivity, P13).** Each outer drone flies lanes running out from the ray's tip and back, in the sector the ray is sweeping, so every lane brings it back within R_COMM of the tip; the wait for a late report is bounded by one lane's round trip (about 670 m of lane at 6 m/s, at most about 220 s, against a median of 342 s now: estimate) and finds near the tip arrive inside 10 s. Changes `residual` planning and how outer drones meet the line (separation at the tip to check). Gate: twin 10 seeds at R_COMM 50, sites found no lower than 8.60 − 0.3, reports inside 10 s up by ≥ 0.5, 0 hard-constraint events, then one `uavsim` flight. Kill: sites down more than 0.3, or on-time gain under 0.5. Estimate 2–3 days + a 13–14 h `uavsim` flight | 2026-11-24, ideation | not promoted |
| I48 | **1 km: a dedicated data ferry (P12 made a role).** One outer drone shuttles between the outer searchers and the ray tip and carries their reports. Shortens late reports (estimate: median 342 s → about 100 s) but adds no report inside 10 s, and costs one searcher (fewer sites). Below I47 | 2026-11-24, ideation | not promoted |
| I49 | **1 km, R_COMM 50: event-triggered detour (fly into range on detection).** Measured against the twin flights above: a full detour gets 1–2 of 18 late reports inside 10 s; only when the line is within about 60 m past range does it reach range inside about 8 s (2 of 18). Each detour costs about 100 s of search. Rejected on the measurement | 2026-11-24, ideation | not promoted |
| I51 | **I47 generalised: connectivity-aware outer search at any R_COMM.** Every drone holds the relay line's schedule, so it knows where every line slot will be at any future time (`Schedule.point`). The outer-search planner orders and times its lanes to stay within R_COMM of a line slot as much of the time as it can (searching the strip just ahead of or behind the turning ray), and plans a rendezvous with the ray at least once per sweep when it cannot. Nothing in metres: R_COMM, R_SAFE, the schedule and the speeds come from the inputs. At R_COMM 100 the gapped ray leaves rings between its camera lanes that the outer drones search; late reports there are outer-search drones too (twin, `b14-reports`: 10 of 49 over seeds 1-5, median 185 s), and a 100 m range makes staying near the ray easier, so the gain there may be larger than at 50 (I47 said 50 only: corrected). Gate as I47 at both ranges (reports inside 10 s up >= 0.5 per flight at 50 and at 100, sites found no lower than today's minus 0.3, 0 hard-constraint events). Estimate 2-3 days + one `uavsim` flight; separation where outer drones run beside the ray is the risk | 2026-11-24, ideation | not promoted |
| I50 | **1 km: a landing field, so the apron only launches and the relay ray grows.** What caps the pivot ray is the apron, not the battery or the radio: every longer ray at R_COMM 50 is refused by `_sizing` with "apron" (one landing and one take-off per step on pads 6 m apart, 07 D128), while the battery bound `n_ray_max` allows 19 slots. Sized again with landings off the apron (the designer's own analyser, `_period` with no landing hold; estimate, nothing flown): **R_COMM 50: 14 -> 19 slots, connected coverage 0.502 -> 0.757, period 74.0 -> 53.3 s, fleet 18 -> 24** (no drone left for outer search); **R_COMM 100 (gapped ray): 11 -> 15 slots, 0.687 -> 0.888, fleet 14 -> 20**. Mechanism: returning drones land on their own open-ground spots on the strip between the pads and the forest, two separations apart (07 D228's spots), take their battery swap there and relaunch from there. Everything the longer ray sees is reported live and fewer drones fly out of range; at R_COMM 50 the far quarter is not searched unless the fleet is capped below 24 to keep outer drones (a trade to measure). Risks: new take-off and landing paths (separation proven only in `uavsim`); organiser advice to land on the spawn pose (03 S6, advice; no rule, 07 D214; e-mail question 4 unsent). Gate: twin 10 seeds at R_COMM 50 and 5 at 100, reports inside 10 s up by >= 1.0 per flight at 50, sites found no lower than today's minus 0.5, 0 hard-constraint events. Kill: either not met after two attempts. Estimate 2-4 days + one `uavsim` flight. Evidence `eval_results/b14_ideation_20261124/apron_sizing.txt`. Ranks above I47 | 2026-11-24, ideation | not promoted |

Status of the earlier proposals: P6 → **W3.4** · P11 → **W3.3** (as I1) · P15 → built (07 D36–D40),
remainder in **W5.1** · P4 → **W1.5** · U7 → **W7.2** · U2 → **W7.4** · U4 → **W7.5** · L12/P17 → built
(07 D35). P1, P2, P3, P5, P7–P10, P12–P14, P16, P18, U3, U5, U6, U8–U12: not promoted. P3 and P7
concern the frozen 1 km world (00 §6).
