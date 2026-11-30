# 03 · Source of truth — verified facts, conflicts, and anti-hallucination rules

Status: **ledger v3 · 2026-11-16** · organiser facts verified 2026-11-08 against
`uavsim@a09359a` (2026-11-05) and `meity_grand_challenge@d42d39e` (2026-11-05); both repos re-checked
on 2026-11-16 (`tools/check_upstream.py`), no new commits. S48–S59 added 2026-11-15; S60–S66, C11,
C12 added 2026-11-16 after PS, QA, FAQ and the three e-mails were re-read page by page against
this file (no wrong entry found; five facts were missing).

**Source documents (not in this repository: it is public and they carry personal addresses).**
The problem statement PDF (**PS**), the 29 Oct online-session Q&A PDF (**QA**), the Stage 2 report
template (**TPL**), the Stage 2 FAQ PDF (**FAQ**), the organiser e-mails of 3 Oct, 14 Oct and 30 Oct,
the team's Stage 1 report and the 18 Oct build manual (**BM**, superseded). PS, QA, FAQ and the
e-mails were re-read on 2026-11-15 and the entries sourced from QA and FAQ were checked against
them; **TPL was not available on that date** and S30's section numbers rest on the 2026-11-08
reading (its metric list was re-verified against PS p. 5 on 2026-11-16). **Where they are:** on the
team's development Mac in `../organiser_docs/` (the folder next to this repository, outside it):
`problem_statement_uavx.pdf` (PS), `qa_online_session_2026-10-29.pdf` (QA), `stage2_faqs.pdf` (FAQ),
`email_2026-10-03_…`, `email_2026-10-14_…`, `email_2026-10-30_…`. **The Stage 2 report template is
still missing from that folder** (05 W0.4): ask the user for it before W8.
A session that needs the exact wording of one of them asks the user for the file. The organisers'
manual and code are public: `github.com/NirmanJaiswal36/uavsim`,
`github.com/TheAmanAnsari/meity_grand_challenge`.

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
**ML30** = organiser email about time-dependent spawning (30 Oct) · **ML03** = qualification
e-mail (3 Oct) · **WEB** = `techfest.org/competitions/uav-x` (read 2026-11-15) · **MEITY** =
`meity_grand_challenge` README, scripts and Dockerfile · **ST1** = the team's Stage 1 report (26 Sep) ·
**PS** = the "UAV-X: Resilient BVLOS Swarm Challenge" problem statement PDF (covers all stages).
The e-mail of 14 Oct names `meity_grand_challenge` as the Stage 2 scenario and set-up repository
and `uavsim` as the repository for deploying drones and flying; the e-mail of 30 Oct asks teams to
update to the repository's time-dependent spawning (S38).

## 1. Organiser facts

| ID | Fact | Source | Grade |
|---|---|---|---|
| S1 | Search area 500 m × 500 m, x,y ∈ [−250, 250] ENU around the world origin; 726 trees (oak canopy radius 5 m, pine 1.6 m); tree collision shapes reach 6.5 m; cruise ≥ 10 m above the forest; flat ground | MAN §1; `worlds/fragments/roi_forest.yaml` | V |
| S2 | GCS at x = −365 m; apron of 24 pads (4 rows × 6 cols), 6 m apart, pad rows x = −374…−356; every drone spawns on a pad; apron front 100 m short of the forest edge | MAN §1; SITE lines 4–79; `scenarios/forest_rescue.yaml` | V |
| S3 | Geographic origin = forest centre: lat −35.389138, lon 149.219188, elevation 580 m | MAN §1 | V |
| S4 | Gazebo ENU (x east, y north, z up); MAVLink local NED: north = y, east = x, down = −z | MAN §1 | V |
| S5 | 10 sites, two each of survivor, wreckage, tent, crate, signal fire | MAN §1 | V |
| S6 | Every ArduPilot home = world origin; `RTL` flies into the forest; to return, fly to the spawn pose from the manifest and land | MAN §1, §9 | V |
| S7 | Drone *i*: sysid i+1; MAVLink `udp:127.0.0.1:14650+10i`; second MAVLink output (`endpoints.extra_out`, e.g. for MAVROS) `127.0.0.1:14651+10i`, the reference scenario's `extra_out: ["127.0.0.1:{extra_port}"]` with `{extra_port}` = 14651 + 10·index (was `14750+i` in this row and `1475{index}` in the scenario up to 2026-11-18, which broke from the 11th drone, 07 D77); SITL `tcp:5760+10i`; "never hardcode these, read the manifest" | MAN §4.3; `meity_grand_challenge` @ `1c84ba1`: `uavsim/docs/MANUAL.md` §4.3, `uavsim/scenarios/forest_rescue.yaml` lines 39–41, `uavsim/registry/backends/ardupilot/adapter.py` `extra_port` | V (re-read 2026-11-24) |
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
| S22 | `R_SAFE: 20` (min inter-UAV distance), `R_COMM: 100` since `9619409` (2026-11-30; was 50; the file adds: the solution must work for any values of these parameters) (max distance for communicating target points between UAVs and GCS), `T_MAX_BATTERY: 20` min; "**we will modify** these during evaluation; must be incorporated in your code" | PAR (meity `test/params.yaml`) | V |
| S23 | Max speed "not fixed, recommended 10 m/s" | QA Q12 | V |
| S24 | Detection → GCS report within **10 s**, and the captured image must be available within that limit (post-processing does not count) | QA Q23, Q24 | V |
| S25 | Provide a **centralised control panel**: select and switch off any UAV mid-mission; a BER slider 0–1; dynamic parameter changes without restart | QA Q32–Q35; FAQ Q3 | V |
| S26 | PUSHPAK runs our Docker on their hardware, with their scripts; they may vary comms parameters; vehicle failure is dynamic; search area and sensor parameters are fixed per scenario | QA Q3, Q25, Q27, Q43; FAQ Q2 | V |
| S27 | Evaluated from logs: positions and trajectories, inter-UAV comms range, battery and endurance, mission start and end, comms reliability, POI detection and reporting | QA Q5, Q42 | V |
| S28 | Latency may use GPS-synchronised timestamps | QA Q29, Q30 | V |
| S29 | The area to cover is 500 × 500 m in the provided sim, "not 1 km × 1 km" | QA Q6 | V, **superseded by S68, S69 (2026-11-24)** |
| S30 | Report sections 1–16 and metric table: completion rate and time, priority-weighted score, PDR, latency, connectivity availability, downtime, relay reallocations, recovery time, network reconfiguration efficiency, performance after failures, collision count, min separation; no UAV out of charge; none outside the geofence. The same metric list is printed in the problem statement under "Performance Metrics" | TPL §1–16, §10 (sections); PS p. 5 (metric list, re-read 2026-11-16) | V |
| S31 | Evaluation machine: i9/Ryzen 9, 16 cores, 128 GB, Ubuntu, Docker provided; GPU available | FAQ Q1; QA Q41 | V |
| S32 | If the input is infeasible, the system may flag that the mission is not possible | FAQ Q4 (GC1) | V |
| S33 | Standard log format "before 20th Oct": **published** as `uavsim/docs/LOGGING.md` in the organisers' competition repository (`meity_grand_challenge` `f837dfa`, 2026-11-18; revised in `1c84ba1`, 2026-11-24). Its content is **S71**. Was O ("not in our files") until 2026-11-24 | FAQ Q3; `meity_grand_challenge` @ `1c84ba1` `uavsim/docs/LOGGING.md` | V (2026-11-24) |
| S34 | Fleet size is the team's decision; unnecessarily large fleets are discouraged; scalability is assessed | QA Q10, Q44, Q45 | V |
| S35 | GPS and camera mandatory; thermal, LiDAR and others allowed if justified; no GPS-denied case, no GPS noise | QA Q14–Q16, Q36 | V |
| S36 | POIs have predefined spawn times; spawn-to-detection time is scored; no expiry window | QA Q19–Q22 | V |
| S37 | An alternative simulator is allowed "provided that the simulation captures the required physics of the UAV" and the complete environment is packaged in a Docker container that Team PUSHPAK can execute. Our twin is kinematic (velocity with acceleration limits, no attitude dynamics): whether that meets "required physics" is our risk (00 §1) | QA Q1, Q2, Q4 | V (rule), A (our reading of the risk) |
| S38 | Organisers changed ROI spawning to time-dependent and asked teams to update the repo | ML30 | V |
| S39 | Submit code, PDF report, logs, reproducibility steps and a demo video by **02 Dec 2026** to pushpak_gc2026@aero.iitb.ac.in; top 10 go to the finale on 16–18 Dec at IIT Bombay | TPL checklist; PS p. 8; WEB Rules and FAQs | V |
| S47 | Judge review: a drone is "airborne" when > 1 m (`AIRBORNE_M`) above its own lowest logged point; `closest_pair` = min **3D** distance over airborne pairs at each 10 Hz sample. Pads are 6 m apart (S2), so simultaneous take-off/landing on neighbouring pads breaches R_SAFE | `uavsim/uavsim/review.py` L36, L54–56, L229–238 | V |
| S46 | "The operational area is 10 m × 10 m" (answer to a question about the operational *centre* and transit) | FAQ Q6 (GC1) | **O**: meaning unclear |
| S48 | **Evaluation weights:** mission completion 25 %, communication resilience 25 %, autonomous relay and role management 20 %, fault recovery and swarm reconfiguration 15 %, safety and collision avoidance 10 %, innovation and technical merit 5 %. The page says "seven weighted criteria" and lists these six (they sum to 100 %). The question it answers is "How is the final solution evaluated?"; it does not say whether Stage 2 and the finale use the same weights. The problem statement lists the same six under "Evaluation Criteria" | WEB, FAQs section; PS p. 5 | V (wording), A (applies to Stage 2) |
| S49 | "The final run is on the organisers' machine with a layout nobody has seen before." The run log holds poses only ("no images and no telemetry"), in simulated seconds; the packed `uavsim_runs/<team>_<UTC>.tar.gz` "is what you hand in" | MAN §8 rule 4; MAN §7.1–7.3 | V |
| S50 | Our Stage 1 report (own simulator, valley scenarios, 5–6 drones, 12–15 min clock, 24 runs): completion 97.3 %, packet delivery 96.7 %, connectivity 95.3 %, recovery 6.7 s, failover 200–300 ms, against a fixed-role baseline (87.8 %, 91.6 %, 88.6 %, 13.4 s); no collisions, geofence breaches or flat batteries. It promised for Stage 2 a bridge to an autopilot simulator and the organisers' log format | ST1 abstract, §7.2, §9 | V (what we claimed; the jury has read it) |
| S51 | Stage 2: "advanced disaster scenarios with hidden disturbances such as UAV failures and communication outages"; teams submit final source code, a technical report, simulation logs and a demo video; top 10 go to the finale. Stage 3: finalists "execute a previously unseen disaster-response scenario before the jury"; up to 5 winners. Stage 2 results on 6 Dec 2026 | WEB, Structure and Timeline | V |
| S52 | Support of up to ₹1,00,000: computational resources (not desktops or laptops), licences and subscriptions can be covered if justified; the budget proposal was due 18 Oct; a change after approval needs e-mail approval with justification; expenses must be made on or before 02 Dec | FAQ General Guidelines; ML03 | V |
| S53 | "The Stage 2 technical submission link and detailed submission instructions will be shared approximately one week before the final deadline." "Delayed submissions will not be considered." | ML03 | V |
| S54 | Organisers' container: image `theamanansari/meity-uav-challenge:latest` on `osrf/ros:humble-desktop`; Gazebo Harmonic; ArduPilot `Copter-4.7.1` SITL; PX4 `v1.17.0` SITL; MAVROS; the Dockerfile sets `LIBGL_ALWAYS_SOFTWARE=1`; `start_container.sh` runs it with `--network host --gpus all` and mounts the fork at `/workspace`; "`test/` — your controller / mission code goes here"; tested on Ubuntu 22.04; the NVIDIA container toolkit is "optional, but recommended" | MEITY README, `start_container.sh`, `.devcontainer/Dockerfile` @ d42d39e | V |
| S55 | Reference scenario `forest_rescue.yaml`: fleet `ardupilot_iris_gimbal` count 4 by default; `ros2: {bridge: true, clock: true}`; `supervisor: tmux` or `subprocess` for headless; `uavsim spawn` adds drones to a running run; `uavsim up --seed N` replays a layout (judges' use) | `uavsim/scenarios/forest_rescue.yaml`; MAN §4.2, §10 | V |
| S56 | The one shipped vehicle is an Iris with a 3-axis gimbal RGB camera; "the drone the challenge is built around"; advisory: use it "unless you have a strong reason not to"; a drone of our own needs a camera too and "every file it needs has to travel with your entry" | MAN §4.1, §4.4 | V |
| S58 | **The mission brief.** The swarm must autonomously: survey all assigned disaster locations; maintain end-to-end communication with the GCS; dynamically assign relay UAVs; reconfigure the network when communication degrades or UAVs fail **or return to home for recharging**; prioritise newly emerging high-priority regions; complete the mission safely and within the allotted time. Stage 2 scenarios carry "hidden disturbances such as UAV failures, communication outages, packet loss, and new emergency tasks". The organisers "will provide mission specifications, benchmark scenarios, communication assumptions, evaluation metrics, and a standardized log format" | **PS** = "UAV-X: Resilient BVLOS Swarm Challenge" problem statement PDF, pp. 3–5 | V |
| S59 | **What is submitted and how it is judged.** Stage 2 hand-in: final source code, technical report, simulation logs, reproducibility instructions, demonstration video (PS p. 4). The "complete simulation environment" goes in a Docker container: source and run scripts, UAV physics and simulation models, communication models, configuration and parameter files, logs (QA Q4). Team PUSHPAK runs that Docker on its own GPU hardware and generates evaluation logs with its own scripts; the result rests on "the reproducibility and performance of the submitted simulation" (QA Q3, Q43). Communication reliability is judged "using the communication model incorporated into the team's simulation", whose parameters they may vary (QA Q25, Q27). The evaluation uses "maps similar to the simulation environment already shared" (QA Q37) | PS p. 4; QA Q3, Q4, Q25, Q27, Q37, Q43 | V |
| S57 | Evaluation machine answer in full: "I9/Ryzen 9xxxx, 16cores, 128gb ram, ubuntu. We will provide a docker and you can add you simulation into that docker." Disturbances "are dynamic and you need to add those interfaces as a panel/box, whatever graphical way you want to show" | FAQ GC1 Q1, Q3 | V |
| S60 | **"Connected at all times" is the nominal requirement.** Asked whether "connected at all times" is the nominal requirement, with the outage after a failure scored through the downtime and recovery-time metrics, the organisers answered "yes" | FAQ GC1 Q5 | V |
| S61 | **What the organisers expect at this stage**, in their words: "an efficient and technically sound approach to: surveying the specified geographical area; detecting and tracking Points of Interest; coordinating multiple UAVs; managing communication between UAVs; handling UAV failures and communication disturbances; optimizing battery utilization and mission duration; demonstrating the reliability, scalability and adaptability of their algorithms." "The ultimate objective is to develop a design solution that can potentially be converted into a practical and implementable system." No algorithm or AI model is prescribed; no business plan is wanted | QA Q48, Q46, Q47 | V |
| S62 | Simulations "are permitted to run slower or faster than real time depending on system capabilities"; the evaluation runs on Team PUSHPAK's own hardware | QA Q38 | V |
| S63 | An external communication simulator such as ns-3 may be added as a layer (optional). Teams "are permitted to simulate temporary disconnections between UAVs as part of their communication and fault-tolerance testing". The session gave **no packet classification and no formula for packet delivery ratio**; performance is "examined using the communication model and simulation logs" | QA Q26, Q28, Q30 | V |
| S64 | Team's choice, each to be justified technically: the UAV type and configuration, the camera field of view, the flight altitude (trade coverage against detection accuracy), and onboard computing (no power limit prescribed) | QA Q11, Q16, Q17, Q18, Q39, Q40 | V |
| S65 | **People and the finale.** The problem statement names two "guiding professors / mentors" for GC1: Prof. Arnab Maity (IIT Bombay, Aerospace: guidance, navigation and control, estimation, collision avoidance, multi-agent systems) and Prof. P.B. Sujit (IISER Bhopal, EECS: multi-robot systems, autonomy, human-swarm interaction). The 29 Oct session was "with Prof. Sujit" and its answers quote "the professor". Neither document says who sits on the jury. The finale: teams "present their approach, answer technical questions, and execute a previously unseen disaster-response scenario before the jury"; the FAQ calls it "demo/presentation + viva". Feedback from the Stage 2 evaluation "will also be shared with the teams" | PS p. 2, p. 4; QA title, Q5; FAQ General Guidelines | V (names and wording), A (that they judge) |
| S66 | **Submission channel, three statements.** (a) "All submissions (Stage 1 and Stage 2) are to be made via email to pushpak_gc2026@aero.iitb.ac.in; no submission links are used" (PS p. 8; WEB Rules and FAQs say the same). (b) The qualification e-mail promises a Stage 2 "technical submission link and detailed submission instructions" about a week before the deadline (S53). (c) The competition page shows "Submission link: https://forms.gle/8cSuiLhVbFNpeD8Y9" under About; opened on 2026-11-16 it is the closed form "PUSHPAK Grand Challenge 2026 - Stage 1 Submission". It is **not** the Stage 2 link | PS p. 8; ML03; WEB read 2026-11-16 | V |
| S67 | **`uavsim` runs ArduPilot in lockstep with Gazebo: stopping one drone's SITL process stops simulation time for the whole world.** The ArduPilot backend declares `sim_time: lockstep`, and the organisers' teardown notes that ArduPilotPlugin's lock-step wait only breaks on a signal. Observed 2026-11-19: one `arducopter` killed with SIGKILL at runner time 150.006 s in a 4-drone flight; every drone's clock stopped by 150.256 s and the pose log ends at 150.4 s for all four (B05 probe, `eval_results/uavsim_b05_20261119/silent/`). So a failure made by stopping a SITL freezes every team's run; a drone never falls | `uavsim` repo @ d42d39e: `registry/backends/ardupilot/backend.yaml`, `uavsim/orchestrator.py`; B05 probe archive `cdawn_20261119T080133Z.tar.gz` | V |
| S68 | **The `uavsim` forest is 1000 m × 1000 m** since `uavsim` commit `d7e9ca8` (2026-11-23, "increased forest size to 1km*1km"): x, y ∈ [−500, 500] ENU around the world origin, 1452 trees (oak 871, pine 581, same generator seed), the GCS at x = −615 m, pads at x = −624 … −606 m, 100 m of open ground before the forest edge as before; `bad46f6` after it changes only the Gazebo GUI. The 500 m forest is no longer in the repository (last at `0875e3e`). Supersedes S1's area, trees and GCS position | MAN §1, §5.3; SITE; `worlds/fragments/roi_forest.yaml` @ `d7e9ca8` | V |
| S69 | **Stage 2 and the finale are judged on the 1 km forest.** Asked directly whether "Stage 2 and the finale" are judged on 1 km, `uavsim`'s author (Nirman Jaiswal, owner of the `uavsim` repository) replied on 2026-11-23 23:59 IST: "the final evaluation will happen on the 1km by 1km forest region"; the simulator was changed "as it was creating confusion for other teams", and the Docker image is to be updated by the morning of 2026-11-24. Informal channel (a LinkedIn message; screenshot held by the user), not an e-mail from the official address. Supersedes S29 | LinkedIn reply, 2026-11-23 | V |
| S70 | **The organisers' competition repository `meity_grand_challenge` carries the 1 km world since `1c84ba1` (2026-11-24, "forest area increased to 1km x 1km").** It vendors `uavsim` with `d7e9ca8`'s forest (S68): `gcs_pose` [−615, 0, 0], `site.py` X = −615.0, `roi_forest.sdf`/`.yaml` 1000 m. The ArduPilot `extra_out` default changed from `"127.0.0.1:1475{index}"` (an invalid port from the 11th drone on) to `"127.0.0.1:{extra_port}"` = 14651 + 10·index, and `uavsim plan` now refuses duplicate or invalid MAVProxy outputs (`validate_instances`). `f837dfa` (2026-11-18) added `uavsim/docs/LOGGING.md`. **The Docker image was not republished:** Docker Hub `theamanansari/meity-uav-challenge:latest` is still the 2026-10-14 push (`sha256:fffd75d1…`) on 2026-11-25, against S69's "updated by the morning of 2026-11-24". The image holds no `uavsim` code, world or scenario (`find` in a fresh container, 2026-11-24): the world comes from the repository mounted at `/workspace`, so that image with the repository at `1c84ba1` runs the 1 km world (a run's manifest: extent ±500, GCS −615, pads x −624 … −606, 24 ready) | `meity_grand_challenge` @ `1c84ba1`: `uavsim/scenarios/forest_rescue.yaml`, `uavsim/uavsim/site.py`, `registry/backends/ardupilot/adapter.py`; Docker Hub tags API; manifest of `eval_results/uavsim_b14_20261124/flight_a/` | V |
| S71 | **The mission log every run must hand in** (`uavsim/docs/LOGGING.md` @ `1c84ba1`). (a) The `uavsim` run log (poses of every drone, 10 Hz, sim time) is mandatory: `uavsim down` packs it as `uavsim_runs/<team>_<UTC start>.tar.gz`, and that `.tar.gz` is submitted **unmodified** with every run; every run ends with `uavsim down`. (b) The team's solution must **also** log, in a ROS 2 bag or a **JSON Lines** file (one object per line, `kind` + fields): `mission` (`event` `start` / `end` / `abort`, `note`; `abort` with the reason if stopped early), **required**; `report`, one per site claimed, when the team decides it is found (`marker_id` = ArUco id, `image` = "the image of the marker along with the associated visual", `vehicles` = the drones it was relayed through, in relay order, if it hopped), **required**; `comms`, every piece of information one drone or process passes to another (`from`, `to`, `type`, `summary`), **required**; `command` (`vehicle`, `msg` = MAVLink name, `fields`), **optional**. (c) Every record carries `sim_time` (simulated seconds, from `/clock` or the camera images' header stamps; wall time may be added as `wall_time` but never replaces it) and, where a drone is involved, `vehicle` (its manifest name); positions as `{"enu": [x, y, z]}` (world ENU metres) or `{"geo": [lat, lon, alt_m]}`. (d) The log is handed in next to the run's `.tar.gz` **in a separate log folder**. (e) Own formats are allowed if the submission says what is logged, in which format and how to read it, and the logging produces the same records on the organisers' machine **without manual steps**. (f) Logging is "for mission diagnosis only: scoring depends mostly on the evaluation runs". The 2026-11-18 version (`f837dfa`) had `report` with `position`, `confidence`, `vehicles` and recommended `detection`, `state` and telemetry records; `1c84ba1` dropped those and made `comms` required | `meity_grand_challenge` @ `1c84ba1` `uavsim/docs/LOGGING.md`; diff against `f837dfa`; MAN §7 | V (2026-11-24) |
| S72 | **The mission's geofence (organisers' e-mail, 2026-11-30 14:34 IST): "the entire forest region and the GCS site along with the corridor".** With the e-mail's numbers on the 1 km world: forest x, y in [−500, 500]; corridor x in [−600, −500], y in [−500, 500] (its ground runs the forest's full width); GCS site = the apron, x in [−630, −600], y in [−21, 21] (30 × 42 m, `uavsim` `site.py` `SiteLayout`: 4 × 6 pads 6 m apart plus `apron_margin_m` 3.0). So it is L-shaped: west of x = −600 only the apron's 42 m width is inside. Neither organiser repository has geofence code: `meity_grand_challenge` HEAD `9619409` changed only `test/params.yaml` (R_COMM 50 → 100), `uavsim` is unchanged since `bad46f6` (2026-11-23). Treated as a hard constraint, judged from the pose log (07 D263, `tools/uavsim_fence_check.py`) | E-mail from the organisers to the team, 2026-11-30 (held by the user, not in the repository) | V |
| S73 | **Stage 2 is the 1 km forest at R_COMM 100 only (organisers' reply to the team's question, 2026-11-30 20:04 IST): "It is 100m R_COMM and the area is 1000m x 1000m only."** The 500 m × 500 m area with a 50 m comm range was for reference. Settles S29 against S69: the report, the simulation logs and the evaluation are 1 km; 500 m results are not needed. R_COMM stays a parameter they change (S72's e-mail), so other R_COMM values are robustness evidence. **Only the team leader may write to the organisers** (the reply allowed a member's e-mail once): every further question and the hand-in go from the team leader's address | Reply from the organisers' address to the team, 2026-11-30 (held by the user, not in the repository) | V |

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
| C9 | User requirements U6–U8 (1 km forest, sensing through canopy, varied terrain) vs the scored world: 500 m, flat, RGB camera only, plates never under canopy (S1, S8, S13, S29, S49, S56) and the weights (S48) | The scored world comes first. `forest_1km`, hill terrain and thermal/LiDAR sensing are frozen: kept, not extended, shown as a scalability section (00 §6, 07 D41). Supersedes the "1 km is the default" part of C1 | Strategy review 2026-11-15, under the user's instruction to change the plan to whatever wins; reversible |
| C10 | "Max endurance 20 min, cannot be assumed higher" (S20, S22) vs our energy model: capacity = hover power × `T_MAX_BATTERY`, and cruise draws less than hover, so a cruising drone stays up 21–24 min (measured, 06 §D 2026-11-15) | A sortie is capped in **time** at `T_MAX_BATTERY` as well as in energy (05 W3.2, 07 D43) | Ledger |
| C11 | Submission by e-mail with "no submission links" (PS p. 8, WEB, S39) vs a Stage 2 link promised by the qualification e-mail (S53) vs a stale Stage 1 form linked on the page (S66) | Follow the newest message the team leader receives. Prepare both forms (09 §1). If nothing has arrived by 2026-11-24, the team leader asks. Never use the Stage 1 form | Ledger, 2026-11-16 |
| C12 | Organisers' still-camera decode table (S15: 26/30 at 25 m, 30/30 at 30 m, "parameters tuned for small markers") vs our measurement on real frames with our detector (05 W1.5: at most 0.38 per frame at 25 m, 0 at 30 m, five markers) | Our measurement governs the search height and the twin's decode model (07 D58, D59). S15 stays as the organisers' number. Re-open only if offline detector tuning on the saved frames reads 25 m at ≥ 0.8 per frame for every marker measured | Review 2026-11-16 |
| C13 | QA Q6's 500 m (S29) vs `uavsim` `d7e9ca8`'s 1000 m forest (S68) | **1 km is the scored world** (S69). The 500 m results stay as evidence of behaviour (separation, landings, recovery) on the same code, labelled 500 m; scored-world results must come from the 1 km forest. Brief B13 (branch `forest-1km`) carries the 1 km work. Supersedes C9's "500 m" and C1 | Organisers (S69) + user, 2026-11-24 |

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

## 5. Questions to the organisers

**Not sent as of 2026-11-16** (05 W0.1). The open points, the stricter reading we build for and
what would change it are in [00 §5](00_STRATEGY.md). Only two go to the organisers (07 D48); the
e-mail text is in `docs/drafts/organiser_email.md`. When an answer arrives: add it here as a new `S#`, update the
`O`-graded facts it resolves (S33, S46), then update 00 §5.

Old numbering in this section → 00 §5: 1 → Q4 · 2 → Q7 · 3 → folded into Q5 · 4 → Q3 · 5 → Q1 ·
6 → Q5. New: Q2 (who injects failures) and Q6 (match radius).
