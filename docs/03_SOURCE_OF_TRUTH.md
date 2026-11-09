# 03 · Source of truth — verified facts, conflicts, and anti-hallucination rules

Status: **ledger v1 · verified 2026-11-08** against organiser repos at
`uavsim@a09359a` (2026-11-05) and `meity_grand_challenge@d42d39e` (2026-11-05).

## 0. Rules (read first)

1. **A fact enters this file only with a source** that someone else can open: a repo file and line
   or commit, a PDF and page or question number, or a paper's DOI or arXiv id. "I remember" is not a
   source.
2. Every fact has a **grade**:
   - **V** (verified): read in the source on the date shown.
   - **A** (assumption): our modelling choice, stated as such, configurable.
   - **O** (open): not knowable yet; there is a question to the organisers.
3. Code may use a V fact only through configuration ([04](04_NO_HARDCODE_CONTRACT.md)), with a comment
   or docstring citing its `S#`. Code may use an A only if the parameter is exposed in config and
   logged in provenance. Code must **never** silently resolve an O.
4. When sources conflict, the conflict goes in §3 with the resolution and who decided it. Never pick
   silently.
5. Re-verify upstream with `python tools/check_upstream.py` ([07](07_UPDATE_LOG.md)). If a V fact
   changes upstream, update it here first, then the code.
6. Numbers in the report come **only** from logged runs ([02](02_GOALS_AND_METRICS.md) §4), never from
   this ledger. Ledger numbers are inputs and check values, not results.

Source abbreviations: **MAN** = `uavsim/docs/MANUAL.md` · **WLD** = `uavsim/uavsim/world.py` ·
**SITE** = `uavsim/uavsim/site.py` · **PAR** = `meity_grand_challenge/test/params.yaml` ·
**QA** = "GC1 Online Session on 29 October" PDF · **FAQ** = "Stage 2 FAQs" PDF ·
**TPL** = Stage 2 report template PDF · **BM** = teammate build manual (18 Oct) ·
**ML30** = organiser email about time-dependent spawning (30 Oct).

## 1. Organiser facts

| ID | Fact | Source | Grade |
|---|---|---|---|
| S1 | Search area 500 m × 500 m, x,y ∈ [−250, 250] ENU around the world origin; 726 trees (oak canopy radius 5 m, pine 1.6 m); tree collision shapes reach 6.5 m; cruise ≥ 10 m above the forest; flat ground | MAN §1; `worlds/fragments/roi_forest.yaml` | V |
| S2 | GCS at x = −365 m; apron of 24 pads (4 rows × 6 cols), 6 m apart, pad rows x = −374…−356; every drone spawns on a pad; apron front 100 m short of the forest edge | MAN §1; SITE lines 4–79; `scenarios/forest_rescue.yaml` | V |
| S3 | Geographic origin = forest centre: lat −35.389138, lon 149.219188, elevation 580 m | MAN §1 | V |
| S4 | Gazebo ENU (x east, y north, z up); MAVLink local NED: north = y, east = x, down = −z | MAN §1 | V |
| S5 | 10 sites, two each of survivor, wreckage, tent, crate, signal fire | MAN §1 | V |
| S6 | Every ArduPilot home = world origin; `RTL` flies into the forest; to return, fly to the spawn pose from the manifest and land | MAN §1, §9 | V |
| S7 | Drone *i*: sysid i+1; MAVLink `udp:127.0.0.1:14650+10i`; extra out `14750+i`; SITL `tcp:5760+10i`; "never hardcode these, read the manifest" | MAN §4.3 | V |
| S8 | Camera: ROS 2 `/<drone>/gimbal_cam/image_raw`, 640×480, HFOV 2.0 rad (≈115°), 10 Hz nominal; nadir via `MAV_CMD_DO_MOUNT_CONTROL` pitch −90; gimbal limits pitch −135…+45°, roll ±30°, yaw ±160° | MAN §4.1, §5.2 | V |
| S9 | Manifest at `/tmp/uavsim/rescue/manifest.json`: world.origin, roi.mission_extent_enu, gcs.pose_enu, targets.marker{dictionary,size_m,ids}, vehicles[]{name,sysid,spawn{enu,geo},endpoints,capabilities}. No site positions | MAN §5.3 | V |
| S10 | Simulation runs below real time with several drones (~0.3× for a full fleet); ArduPilot runs in lock-step with Gazebo | MAN §4.2, §9 | V |
| S11 | The run log records true poses of all moving models at 10 Hz of sim time, plus `ground_truth.json`; always end with `uavsim down` | MAN §7 | V |
| S12 | **Timing:** 1–3 sites at t = 0 (`ROI_AT_START=(1,3)`); the rest uniform in `ROI_APPEAR_WINDOW_S=(30,1800)`; **the last always at exactly 1800 s**. Fixed in code; teams cannot tune it | WLD L234–289 @ a09359a; MAN §1 | V |
| S13 | ArUco 4x4_50, ids 0–9, on a 3 m × 3 m white plate (marker 2.4 m), face up, **never under canopy**, never under its prop; manifest `marker.size_m = 3.0` | MAN §1, §5.3; WLD L87 | V |
| S14 | Placement is area-uniform rejection sampling: 5 m edge margin, ≥ 15 m between props and between plates, plate clear of the oak canopy. Types `("survivor","wreckage","tent","crate","signal_fire")`; site *i* has `type = types[i % 5]` and `aruco_id = first_id + i`, so **marker id → type is fixed across layouts** | WLD L35, L192–289 | V |
| S15 | Detection test (nadir, 3 m plate, still camera): 15 m → 47 m footprint, 41 px, 30/30; 20 m → 62 m, 31 px, 30/30; 25 m → 78 m, 25 px, 26/30; 30 m → 93 m, 21 px, 30/30; 35 m → 109 m, 18 px, 12/30 | MAN §6 | V |
| S16 | Advice: search at 15–25 m; trees reach ~7 m; slow down or hover to confirm | MAN §6 | V |
| S17 | Fair play: only own camera, own telemetry and the manifest; no Gazebo world/scene/pose topics or services, no `ground_truth.json`, no run-log contents during a run, no world SDF parsing; do not change the world, placement or logging | MAN §8 | V |
| S18 | Iris `base_link` mass 1.5 kg; 4 rotors at 0.025 kg; SITL battery `SIM_BATT_VOLTAGE 12.6`, `SIM_BATT_CAP_AH 5.0` | `models/iris_with_standoffs/model.sdf` L12, L276…; `config/gazebo-iris-gimbal.parm` L43–46 | V |
| S19 | The organiser sample client `test/test.py` hardcodes `udp:0.0.0.0:14550/14560/…`, which does not match S7; `test/swarm_repl.py` uses 14650/14660/…, which matches | meity `test/test.py` L14–34; `test/swarm_repl.py` L14–34 | V |
| S20 | Max endurance 20 min, cannot be assumed higher; algorithms must adapt if it changes (e.g. to 15 min); **no minimum return reserve** prescribed | QA Q7, Q8, Q9; WLD comment @ b168f40 | V |
| S21 | Max comms range 100 m; cannot assume more | QA Q13 | V |
| S22 | `R_SAFE: 20` (min inter-UAV distance), `R_COMM: 50` (max distance for communicating target points between UAVs and GCS), `T_MAX_BATTERY: 20` min; "**we will modify** these during evaluation; must be incorporated in your code" | PAR (meity `test/params.yaml`) | V |
| S23 | Max speed "not fixed, recommended 10 m/s" | QA Q12 | V |
| S24 | Detection → GCS report within **10 s**, and the captured image must be available within that limit (post-processing does not count) | QA Q23, Q24 | V |
| S25 | Provide a **centralised control panel**: select and switch off any UAV mid-mission; a BER slider 0–1; dynamic parameter changes without restart | QA Q32–Q35; FAQ Q3 | V |
| S26 | PUSHPAK runs our Docker on their hardware, with their scripts; they may vary comms parameters; vehicle failure is dynamic; search area and sensor parameters are fixed per scenario | QA Q3, Q25, Q27, Q43; FAQ Q2 | V |
| S27 | Evaluated from logs: positions and trajectories, inter-UAV comms range, battery and endurance, mission start and end, comms reliability, POI detection and reporting | QA Q5, Q42 | V |
| S28 | Latency may use GPS-synchronised timestamps | QA Q29, Q30 | V |
| S29 | The area to cover is 500 × 500 m in the provided sim, "not 1 km × 1 km" | QA Q6 | V |
| S30 | Report sections 1–16 and metric table: completion rate and time, priority-weighted score, PDR, latency, connectivity availability, downtime, relay reallocations, recovery time, network reconfiguration efficiency, performance after failures, collision count, min separation; no UAV out of charge; none outside the geofence | TPL §1–16, §10 | V |
| S31 | Evaluation machine: i9/Ryzen 9, 16 cores, 128 GB, Ubuntu, Docker provided; GPU available | FAQ Q1; QA Q41 | V |
| S32 | If the input is infeasible, the system may flag that the mission is not possible | FAQ Q4 (GC1) | V |
| S33 | Standard log format "before 20th Oct": **not in our files** | FAQ Q3 | **O** |
| S34 | Fleet size is the team's decision; unnecessarily large fleets are discouraged; scalability is assessed | QA Q10, Q44, Q45 | V |
| S35 | GPS and camera mandatory; thermal, LiDAR and others allowed if justified; no GPS-denied case, no GPS noise | QA Q14–Q16, Q36 | V |
| S36 | POIs have predefined spawn times; spawn-to-detection time is scored; no expiry window | QA Q19–Q22 | V |
| S37 | An alternative simulator is allowed if the UAV physics is captured and the whole thing is packaged in Docker | QA Q1, Q2, Q4 | V |
| S38 | Organisers changed ROI spawning to time-dependent and asked teams to update the repo | ML30 | V |
| S39 | Submit code, PDF report, logs, reproducibility steps and a demo video by **02 Dec 2026** to pushpak_gc2026@aero.iitb.ac.in; top 10 go to the finale on 16–18 Dec at IIT Bombay | TPL checklist; FAQ | V |
| S47 | Judge review: a drone is "airborne" when > 1 m (`AIRBORNE_M`) above its own lowest logged point; `closest_pair` = min **3D** distance over airborne pairs at each 10 Hz sample. Pads are 6 m apart (S2), so simultaneous take-off/landing on neighbouring pads breaches R_SAFE | `uavsim/uavsim/review.py` L36, L54–56, L229–238 | V |
| S46 | "The operational area is 10 m × 10 m" (answer to a question about the operational *centre* and transit) | FAQ Q6 (GC1) | **O**: meaning unclear |

## 2. External research facts

| ID | Fact | Source | Grade |
|---|---|---|---|
| S40 | Canopy transmittance follows Beer–Lambert; gap fraction varies with view zenith angle (1 − crown closure at zenith, 0 at horizontal); extinction ≈ 0.5 for a spherical leaf distribution near vertical, a clumping index corrects non-random foliage; LiDAR ground-return fraction is *related to but not equal to* gap fraction | Hopkinson 2007 (ISPRS XXXVI-3/W52); Song et al., *Remote Sensing* 12(2):217, 2020; Heiskanen et al. 2015; OzFlux LAI notes | V (equation form A: we use the standard form, check before quoting in the report) |
| S41 | Weibull distributions are widely used for tree diameter and height class distributions; Chapman–Richards and Weibull-type functions fit height–diameter well | ForestFit (arXiv 1911.11002); Huang et al. (Alberta H–D comparison); *Banko Janakari* (Nepal blue pine) | V (use), A (parameters) |
| S42 | Airborne optical sectioning (synthetic-aperture thermal, integrating many views): 17 field trials, 38/42 hidden people found, 86 % AP on preset paths, 100 % with adaptive sampling; processing on board; transmits only results | Schedl, Kurmi, Bimber, *Science Robotics* 6(55), 2021, doi:10.1126/scirobotics.abg1188; earlier NMI 2020 (arXiv 2009.08835): 96 % / 93 % precision / recall | V |
| S43 | Thermal YOLOv5 on FLIR data mAP ≈ 0.83; tested terrestrial LiDAR gave limited penetration for object-level detection | Jain & Kothari 2026, arXiv 2605.15326 (preprint) | V (preprint) |
| S44 | `PER = 1 − (1 − BER)^bits` for independent, uncoded bit errors | Textbook relation | **A** |
| S45 | Rotary-wing power `P(V) = P0(1 + 3V²/U_tip²) + Pi·κ(√(κ² + V⁴/4v0⁴) − V²/2v0²)^½ + ½·d0·ρ·s·A·V³`, with `P0 = (δ/8)ρsAΩ³R³`, `Pi = (1+k)W^{3/2}/√(2ρA)`, `v0 = √(W/2ρA)`, κ ≈ 1 | Zeng, Xu, Zhang 2019, arXiv 1804.02238, eq. 61–66 (read from the PDF on 2026-11-08) | V |

## 3. Conflicts and resolutions

| # | Conflict | Resolution | Decided by |
|---|---|---|---|
| C1 | User wants a 1 km × 1 km forest; the organisers' sim and QA Q6 say 500 m | Both presets. `forest_1km` is the default for development and demo; `uavsim_forest_500` mirrors S1–S16 for the scored run. Area always comes from config | User (1 km) + ledger (S29) |
| C2 | `R_COMM = 50` (PAR) vs "max 100 m" (QA Q13) | Read `R_COMM` from `params.yaml` at runtime; the slider may change it live but never above `comms.r_comm_ceiling_m` (100, from S21) | Ledger |
| C3 | BM and the earlier review: sites out by 5 min / 20 min | Superseded: 30 s–30 min, last at 1800 s (S12 @ a09359a) | Upstream |
| C4 | BM §12: "no radio model, don't invent one" | Superseded: a comms model is required (S21–S25) | Upstream |
| C5 | uavsim plates never under canopy (S13) vs the user's request for through-canopy sensing | `sites.under_canopy_fraction` per scenario: 0 in `uavsim_forest_500`, >0 in `forest_1km` | User + ledger |
| C6 | Endurance 20 min (S20) vs the SITL battery of 5 Ah (S18), whose drain in SITL is unmeasured | The mission-level budget `T_MAX_BATTERY` governs; the SITL battery is logged, not trusted | Ledger |
| C7 | Max speed "recommended" 10 m/s (S23) | `vehicle.v_max_mps` in the scenario, default 10; never exceeded unless the config changes | Ledger |
| C8 | BM F1 "safe bet" vs S14 (uniform generator) | F1 dropped; the uniform prior is correct by construction | Ledger |

## 4. User requirements (from the chat, 2026-11-08)

| ID | Requirement |
|---|---|
| U1 | Three.js representation of every drone, in the style of the Stage 1 console (screenshots), but more controlled and user-friendly |
| U2 | Nothing hardcoded; real, cross-verified, optimised |
| U3 | Multiple situations: malfunction, comms loss, self-harm (crash/energy) |
| U4 | Our own working model, novel; composing open models or resources is fine |
| U5 | MetaMuse API key later (optional LLM adapter, off by default) |
| U6 | 1 km × 1 km forest |
| U7 | Sensing into the forest (LiDAR, thermal; researched) |
| U8 | Large variety in tree heights and terrain; drones tuned ("trained") on it |
| U9 | Plan first as 6–7 MD files: anti-hallucination, update checker, build phases, what we build, goals, no-hardcode, verification |

## 5. Questions to send to the organisers

1. The standard log format promised before 20 Oct (S33): has it been published, and where?
2. FAQ GC1 Q6, "operational area 10 m × 10 m": is that the landing/recharge zone? Is transit outside
   the geofence?
3. Is `R_COMM` in `params.yaml` the inter-UAV range for every link, or only for target-point
   reporting? (Its comment says "for communicating target points between UAVs and GCS".)
4. Is a recharge-and-relaunch model allowed during the 30-min mission (needed by S12 vs S20), and how
   long does a battery swap take?
5. Will the scored run use the uavsim 500 m world (S29), or our submitted simulator (S37)?
6. Must the BER slider affect telemetry links (MAVLink) as well as inter-UAV data?
