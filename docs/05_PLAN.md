# 05 · The plan — work packages, gates, calendar

Status: **v3 · 2026-11-16** (re-ordered by review R01, 07 D66; v2 2026-11-15) (replaces `05_BUILD_PHASES.md` and the "what is left" list of the old
roadmap; mapping in §5). Why this order: [00](00_STRATEGY.md). Report due **2026-12-02** `[S39]`.

How to use this file:
- `docs/STATUS.md` says which package is "Now". Do its steps in order.
- A step is done only when its **gate** passes and the result is logged in [06](06_VERIFICATION_CHECKLIST.md) §D.
- Status marks: ☐ not started · ◐ in progress · ☑ done (gate passed, evidence path written here) ·
  ⊘ dropped (reason in 07).
- Each package says which **machine** it needs: `any` (twin, tests, console) or `ubuntu`
  (Ubuntu 22.04 x86-64 with Docker, for the organisers' simulator).
- If a gate fails twice, stop and ideate (CLAUDE.md §4). If a kill criterion is met, drop the step,
  log it in 07 and move on.

---

## 1. Package overview

| # | Package | Score it serves `[S48]` | Machine | Needs | Size | Status |
|---|---|---|---|---|---|---|
| W0 | Unblock: Ubuntu machine, two organiser questions, repo hygiene | all | any | — | 1 h | ◐ machine done; e-mail not sent; report template missing |
| W1 | `uavsim`: one drone end to end | all (tier A) | ubuntu | W0 | 2–3 days | ☑ 2026-11-16 |
| W2 | `uavsim`: fleet backend, comms overlay, Docker | all (tier A/B) | ubuntu | W1 | 3–4 days | ◐ |
| W3 | Twin: Docker image, scored-world fidelity, sortie cap, connected sweep line | completion 25 %, comms 25 %, relay 20 % | any | — | 4 days | ◐ |
| W4 | Communication that degrades gracefully | comms 25 %, recovery 15 % | any | W3.3 | 2–3 days | ◐ |
| W5 | Safety to zero and the fleet-size curve | safety 10 %, relay 20 % | any | W3.3 | 2 days | ☐ |
| W6 | Evidence: baseline, full profile set, 20 seeds | all | any | W3–W5 | 2 days (mostly compute) | ☐ |
| W7 | Demo console essentials | comms, recovery (shown live) | any | W3.3 | 1–2 days | ◐ W7.1 gate passed from the Docker image (B06, 07 D165); U13+U14 (11 §5 item 9) twin gate passed, `uavsim` proof flight booked (07 D167); W7.2 gate passed, twin and Docker image (07 D168); W7.3 gate passed in the twin (07 D169); U15+U16 built, frame-time gate owed (07 D170); panel redesigned to 11 §2, W7.4 scorecard built, W7.5 bit-error controls built (07 D173) |
| W8 | Report, video, hand-in package | all | any | W6 | 3–4 days | ☐ |
| W9 | Rehearsal and portability drill | all | ubuntu | W2 | 1–2 days | ☐ |

Two tracks run in parallel: **ubuntu** (W1 → W2 → W9) and **any** (W3 → W4 → W5 → W6 → W8, with W7
when a person is free). Tier A in 00 §7 is protected: on the Ubuntu machine nothing else starts
before W1's gate passes.

## 2. Order of work, calendar and checkpoints (re-ordered 2026-11-16, 07 D66)

**Work is done brief by brief** (`docs/briefs/`). Each brief names its plan steps, its machine, the
files it owns, its gates and the decisions already taken. Two tracks run at the same time: the
development Mac ("any") and the simulator machine ("ubuntu": campus network only; plan long runs detached inside the container).

| Brief | What | Plan steps | Machine | Starts when | Target end |
|---|---|---|---|---|---|
| [B02](briefs/B02_calibrated_twin_and_conveyor_line.md) | Calibrate the twin to the organisers' simulator; build the conveyor line with structural separation and the apron rule | W3.2b, W3.3, W3.4, W5.1, W5.2, W5.4 | any | now | Part 1: Tue 17 Nov · Part 2: Fri 20 Nov (kill criterion) |
| [B03](briefs/B03_apron_and_fleet_scaling_in_uavsim.md) | Real-time factor against fleet size; the apron procedure measured; dependency install script; twin image on x86-64 | W2.2, W2.5 (half), W5.2, W3.0 follow-up | ubuntu | reviewed 2026-11-17, accepted with follow-ups (07 D107) | Thu 19 Nov |
| [B04](briefs/B04_communication_under_disturbance.md) | The conveyor under every disturbance: losses, bit errors, no GCS, endurance drop, emergency, end of mission | W4.1–W4.7 | any | B02 accepted 2026-11-18 (07 D138); rewritten the same day; **reviewed 2026-11-19: accepted with follow-ups** (07 D159; steps 0-5 and 7; step 6 cut, 07 D158; files pass to B05, D160) | Mon 23 Nov |
| [B05](briefs/B05_conveyor_on_the_real_fleet.md) | The conveyor on the organisers' fleet, control from outside, one-command packaging, hand-in archives, clean rehearsal | W2.3–W2.6, W9 | ubuntu | in progress (07 D150): steps 0 and 1 done 2026-11-19 (07 D156); undisturbed flight on B04's S7 gate passed H1–H5; switch-off flight flown and checked; step 3 restated (07 D161); bridge recall and land-out spots fixed (07 D175); combined flight checked (H5's tripwire broken once by the spare's 70 m landing; the drop stalls the runner 4.6 s); the runner stall after a loss fixed (07 D178), shown by the switch-off re-flight in `uavsim`; **reviewed 2026-11-20, accepted with follow-ups F1–F3** (07 D179: H5 for bridge landings, no stall at a live drop by Tue 24 Nov, a line after the drop by Sun 22 Nov or Known Limitations) | Fri 27 Nov (tier decision), archives by Sun 29 Nov |
| [B06](briefs/B06_evidence_and_control_panel.md) | Control panel on both simulators (W7.1–W7.5, U13–U16), W4.7 inputs, fixed-role baseline, fleet curve, final batch, report assets by script | W7.1–W7.5, W4.7, W6.2, W5.3, W6.3, W6.4 | any (one `uavsim` proof flight with B05) | **in progress** (worker session 1 from 2026-11-19; 07 D162, D165): step 1 done; runs in parallel with B05; proof flight Mon–Tue 23–24 Nov | console from the Docker image and final batch started Wed 25 Nov |
| [B07](briefs/B07_report_video_handin.md) | Report on the template, video, package, hand-in checklist | W8.1–W8.5 | any | Thu 26 Nov (outline earlier) | Tue 01 Dec |
| [B08](briefs/B08_first_conveyor_flight_in_uavsim.md) | The conveyor's first flight in the organisers' simulator: 8 drones, `R_COMM` 100, 10 min battery; measured against the same flight in the twin (07 D102; step 1 of B05 brought forward) | W2.7 ☑ | ubuntu | flown and reviewed 2026-11-17 (07 D105) | done |
| [B09](briefs/B09_second_conveyor_flight_in_uavsim.md) | The conveyor's second flight in the organisers' simulator: B08's case again after B02's take-off change, then 16 drones at `R_COMM` 100 with a 20 min battery (07 D105) | W2.8 ☑ | ubuntu | scouting flight (16 drones, today's code): now (07 D108); flights 1 and 2: B02's take-off change is on `main` | reviewed 2026-11-18, accepted with follow-ups (07 D137) |
| [B10](briefs/B10_split_chain_flight_in_uavsim.md) | The split chain's first flight in the organisers' simulator: `R_COMM` 50, 19 drones, flight 3's layout; the safety layer's interventions logged (07 D137) | W2.9 ☑ | ubuntu | flown 2026-11-18 (`68cbef1`, 07 D147); reviewed 2026-11-19, accepted with follow-ups (07 D148) | Sat 21 Nov (one flight, about 6 wall hours) |

**B05 to B07 are sketches** (07 D91; B04 was rewritten by B02's seventh review, 07 D138): they were written before the conveyor had flown and assume
it works. The reviewer who accepts the brief before each one rewrites it against what was
actually delivered; a decision taken in between (the kill criterion, a redesign) changes them.
Brief B02 holds only its current task; its first three sessions are in
[B02 history](briefs/B02_history_20261116_17.md).

**After each brief** a second session with a fresh context reviews it (`cdawn-review`, CLAUDE.md
§8): re-runs the gates, writes `## Review` in the brief, and only then sets ☑ here. **Not between
the steps of a brief** (07 D102): the worker ideates, decides and goes on, and flies the brief's
check set after every step. The worker
never marks its own brief done. Review of one brief may overlap the start of the next on the other
machine.

| Date | Checkpoint | If it is missed |
|---|---|---|
| Tue 17 Nov | B02 Part 1: calibrated twin, calibration table, new baseline batch. B03 step 1: real-time-factor table | Calibration slips at most one day; the conveyor does not start on an uncalibrated twin |
| Thu 19 Nov | B03 done: `apron.landing_budget_s` and `apron.takeoff_cycle_s` measured and handed to B02 | B02 keeps the conservative starting values (115 s, 25 s); B03 finishes behind B02 |
| Fri 20 Nov | B02 Part 2 gate (00 §4) at `R_COMM` 100 on the calibrated twin, or the **kill criterion** applied | Fallback (a) of 00 §4; do not spend a fourth day |
| Mon 23 Nov | B04 done: all profiles, bit-error curve, zero hard-constraint events. B05 step 1 and 2 flown (4 then 8 drones, conveyor, breach-free archives) | Cut W4.2 block coding and W4.7; B05 stays on 4–8 drones |
| Tue 24 Nov | Report template and submission instructions in hand? | Ask the user to have the team leader e-mail the organisers (00 §8 rows 11, 12) |
| ~~Wed 25 Nov~~ | **Lifted 2026-11-24 (07 D221).** ~~Autonomy freeze.~~ B06 final batch started on the frozen commit. Console essentials W7.1–W7.3 working from the Docker image | Freeze anyway; console keeps what works; batch starts with fewer seeds (10) |
| ~~Fri 27 Nov~~ | **Lifted 2026-11-24 (07 D221).** ~~Code freeze everywhere.~~ B05: full-fleet mission in `uavsim` without a breach, or the tier decision (00 §8 row 1). Report drafting under way (B07) | Hand in tier A for the `uavsim` path; say so in Known Limitations |
| Sun 29 Nov | *Hand-in step, not a freeze (07 D221):* Clean-container rehearsal passed (W9.1). Three hand-in archives. Every table and figure generated by script. Video recorded | Submit what is breach-free; state the gap |
| Mon 30 Nov | Fresh-session `cdawn-review` of the PDF and the package; fixes | — |
| Tue 01 Dec | **Submit** (one day of margin). Sending is the team leader's action | — |
| Wed 02 Dec | Deadline `[S39]` | — |

---

## W0 · Unblock  ☐  (any · 1 h · do today)

| Step | What | Gate |
|---|---|---|
| W0.1 | Send the two-question e-mail (log format, time on the pad). Draft: `docs/drafts/organiser_email.md`. Only the team leader's registered address is answered `[S39]`. Every other open point is designed around (00 §5); no package waits for the reply | Date sent written in 07 §2 and STATUS |
| W0.2 | Name the Ubuntu 22.04 x86-64 machine with Docker (NVIDIA GPU strongly preferred: camera rendering). A cloud GPU instance is an eligible kind of expense, but only inside an approved budget: if it was not in the approved proposal, the team leader must get the change approved by e-mail **before** paying, or the team bears the cost `[S52]` | Machine written in STATUS "Now"; if rented, the approval (or the decision to self-fund) noted in 07 |
| W0.3 | Decide whether the repository stays public. It currently is, and it holds the strategy and the measured weaknesses | Decision in 07 |
| W0.4 | Put the organiser documents where every teammate and session can read them (not in the public repo): the problem statement, the 29 Oct Q&A PDF, the **Stage 2 report template**, the FAQ, the e-mails. The template is the one a session has not seen since 2026-11-08 and W8 cannot start without it | Location written in 03 "Source documents" |

## W1 · `uavsim`: one drone end to end  ☑  (ubuntu · done 2026-11-16)

Spec: [10](10_UAVSIM_BACKEND.md). This package is plumbing on purpose: no swarm logic. It proves
the environment and gives real frames to measure with.

| Step | What | Gate |
|---|---|---|
| W1.1 ☑ accepted 2026-11-16 ([R01](briefs/R01_review_20261116.md)); was: ◐ run 2026-11-16 headless, versions in 10 §2; teammate repeat outstanding (`eval_results/uavsim_w11_20261116/`) | Environment from the organisers' README: container up, `uavsim up`, fly one drone by hand from MAVProxy, `uavsim down`, `uavsim review` | A teammate repeats it from `docs/10` §2 alone; library versions written into 10 §2 |
| W1.2 ☑ accepted 2026-11-16 ([R01](briefs/R01_review_20261116.md)); was: ◐ gate passed 2026-11-16, awaiting review (`eval_results/uavsim_w12_20261116/`: landed 0.25 m from spawn, pad radius 1.6 m) | `cdawn/backends/uavsim/link.py`: one MAVLink link per drone from the manifest; GUIDED, arm, take-off, velocity setpoints, gimbal to nadir, land on own pad. **No RTL anywhere** `[S6]` | `tools/uavsim_one_drone.py` (written in this step): arm, climb, nadir, fly a square, return to **own pad**, land. `uavsim review` shows the track; landing within the pad radius |
| W1.3 ☑ accepted 2026-11-16 ([R01](briefs/R01_review_20261116.md)); was: ◐ gate passed 2026-11-16, awaiting review (`eval_results/uavsim_w14_20261116/`: 6162 frames received, 100 dropped, counted) | `camera.py`: subscribe to the manifest camera topic; pair each frame with the pose at its capture time, in **simulation time** | Frames saved with pose; frames processed and dropped are counted in the log |
| W1.4 ☑ accepted 2026-11-16 ([R01](briefs/R01_review_20261116.md)); was: ◐ gate passed 2026-11-16, awaiting review (same folder: hover estimate 0.06–0.07 m from truth for 3 markers, 0 wrong ids) | `detect.py`: ArUco decode from the manifest's dictionary, with a shim for whichever OpenCV ArUco API the container has; ground position from pose and camera model | Hovering at 20 m over a plate: id decoded; position error against `ground_truth.json` (read **after** the run) written to 06 §D |
| W1.5 ☑ accepted 2026-11-16 ([R01](briefs/R01_review_20261116.md)); was: ◐ three runs, five markers, 2026-11-16, awaiting review (`eval_results/uavsim_w15_20261116/`): 15–20 m reliable (20 m: 0.86–0.99 per frame for 4 of 5 markers, 0.59–0.68 for one; seen on every pass); 25 m 0.00–0.38, 30 m 0; speed does not matter; full footprint width usable at 18–20 m. Twin decode model not re-fitted (reviewer's call: it changes the B01 baseline) | Measure decode rate against height (15–35 m) and ground speed (0, 3, 6, 10 m/s) on real frames. Re-fit `sensors.rgb.decode_calibration` | Table in `eval_results/uavsim_decode_<date>/`; the search height and speed for W3.3 are chosen from it (08 P4) |

Kill or fallback: if the container cannot render cameras on the machine (no GPU), get a GPU
machine before anything else; software rendering makes every later step several times slower.

## W2 · `uavsim`: fleet backend, comms overlay, Docker  ◐  (ubuntu · 3–4 days · needs W1)

| Step | What | Gate |
|---|---|---|
| W2.1 ☑ gate accepted 2026-11-16 (R01); its two hard-constraint findings are B02 and B03; was: ◐ gate met 2026-11-16 in run 2, awaiting review, **with two hard-constraint findings open** (separation 9.3 m, one sortie over the limit; `eval_results/uavsim_w21_20261116/`) | `runner.py`: the loop that `cdawn/twin/sim.py::Simulation.step` runs, fed by real telemetry and frames (10 §3). Agents, `GCSBrain`, `SafetyLayer`, `Network` and the recorder are reused unchanged | 4 drones: take off in sequence, search, decode, report to the GCS process, land on their own pads. **Tier A reached** |
| W2.2 ☑ accepted 2026-11-17 (B03 review, check re-run); was: ◐ check run 2026-11-16 (B03 step 3: both W2.1 reports waited for a route, `eval_results/uavsim_w22_check_20261116/`) | Comms overlay: `cdawn/comms` decides which packets pass, from real positions and the live `R_COMM` and bit-error rate. Energy overlay: our battery model plus the sortie cap (W3.2) | A report from a drone outside `R_COMM` of every neighbour is not delivered until it is back in range (log shows it) |
| W2.3 ◐ `inject.py` built 2026-11-19 (B05 step 1, 07 D156; 14 fake-fleet tests); flown in `uavsim`: switch off (step 2, checked; the runner stalled after the loss; fixed by 07 D178 and flown again on `8815fa2`: largest gap 1.37 s, H1–H5 pass) and the combined flight (checked: H1–H4 pass, H5's tripwire broken once by the spare's 70 m landing), 07 D175; **reviewed 2026-11-20 (07 D179): stays ◐**: `R_COMM` and `R_SAFE` controls not flown in `uavsim`; the `T_MAX_BATTERY` control stalls the runner and leaves no line (B05 F2, F3); H5 restated per landing window (07 D180), so the spare's 41.86 s passes | Control panel on the real fleet: fail a drone (we command our own aircraft; never touch the world `[S17]`), radio off, bit-error slider, `R_COMM`, `T_MAX_BATTERY` | Each control changes behaviour within one planning cycle and is logged as a `disturbance` event |
| W2.4 | Silent failure: stop one drone's SITL process from outside our code | The swarm notices from silence alone and reassigns; recovery time logged |
| W2.5 ◐ first half done 2026-11-17 and accepted (B03 review: re-run in a fresh container, 34 tests pass): our dependencies install in a fresh organisers' container with one command and the `uavsim` tests pass there (B03 step 3, `eval_results/w25_packaging_20261117/`); start script and runbook: B05 | Packaging: `requirements.txt` pinned, a script that installs and starts everything inside the organisers' container, a one-page runbook | From a fresh clone of the organisers' repo plus ours: one command starts the mission. B6.2 portability: changed ports, fleet size and `params.yaml` need zero edits |
| W2.6 | Full fleet (size from W5) flying the mode chosen in W3.3 for a complete 40-minute mission; `uavsim down`; keep the `.tar.gz` | Run archive plus our JSONL in `eval_results/uavsim_full_<date>/`; `uavsim review` min separation ≥ `R_SAFE` |
| W2.7 ☑ flown and reviewed 2026-11-17 (07 D105; `eval_results/uavsim_conveyor_20261117/`, `eval_results/b08_review_20261117/`) | **The conveyor's first flight here** (brief B08, 07 D102): 8 drones, `R_COMM` 100, `T_MAX_BATTERY` 10 min, about 25 simulated minutes; the twin's flight of the same case is the reference (`eval_results/b02_review4_20261117/small_fleet/`) | No pass mark: closest pair, sortie times, distance and lag from the scheduled point, landing times, connectivity from poses, each beside the twin's value; archive kept with its SHA-256 whatever it shows. Evidence `eval_results/uavsim_conveyor_<date>/` |
| W2.8 ☑ accepted 2026-11-18 (B09 review, 07 D137: flight 3 recomputed from the raw pose log with the reviewer's own decoder, every hard-constraint figure reproduces; `eval_results/b09_review_20261118/`); was ◐ done 2026-11-18 (brief B09: scouting flight and flights 1–3 flown, no hard-constraint event in any; flight 3: 20 drones at `R_COMM` 50, `eval_results/uavsim_conveyor2_20261118/`) | **The conveyor's second flight here** (brief B09, 07 D105): B08's case again once brief B02's take-off change is on `main`; then, if that flight breaks nothing, 16 drones, `R_COMM` 100, `T_MAX_BATTERY` 20 min (analyser: 13 slots, 96.2 % covered) | No pass mark: per take-off the speed 5 m before the waiting point and the distance past it, the closest pair at the gate, hops over `R_COMM` in the chain, each beside B08's and the twin's value; archives kept with their SHA-256. Evidence `eval_results/uavsim_conveyor2_<date>/` |
| W2.9 ☑ accepted 2026-11-19 (B10 review, 07 D148: H1–H5 recomputed from the raw pose log; `eval_results/b10_review_20261119/`); was ◐ flown 2026-11-18 (brief B10, 07 D137, D147: `68cbef1`, no hard-constraint event in the worker's checks, 9 of 10 sites, two → B02 triggers; `eval_results/uavsim_split_20261118/`) | **The split chain's first flight here** (07 D133, D135): `R_COMM` 50, the analyser's fleet (19), `T_MAX_BATTERY` 20 min, `R_SAFE` 20, flight 3's site layout, on `7cf2bf5` (B02's seventh review, 07 D138; code `9a769af`); the runner logs the safety layer's interventions first (B09 follow-up a) | Hard gates from the pose log: closest airborne pair ≥ 20.0 m, every sortie ≤ 1200.0 s, every pose inside the analyser's fence (x −399…250, y −250…250 m), 19 of 19 within 1.0 m of their pads, no landing over 34.5 s from scheduled descent start to disarm; scored figures beside the twin and flight 3 (brief B10, "Gates"). Evidence `eval_results/uavsim_split_<date>/` |

Kill or fallback: if W2.6 is not reached by 25 Nov, hand in tier A (W2.1 archive) and say so in
Known Limitations.

## W3 · Twin: fidelity, sortie cap, calibration, conveyor line  ◐  (any · 3–4 days)

| Step | What | Where | Gate |
|---|---|---|---|
| W3.0 ☑ accepted 2026-11-16 ([R01](briefs/R01_review_20261116.md)); was: ◐ gate run 2026-11-16, awaiting review (B01; `eval_results/w30_20261116/`) | **Docker image for the twin, console and batch runner.** The organisers run a Docker container and nothing else `[S59]`; this is the fallback submission and costs half a day. Pinned `requirements.txt`, a `Dockerfile` on a slim Python base, no network at run time | new `Dockerfile`, `requirements.txt`, `scripts/run.sh` | `docker build` on a clean machine; `docker run` opens the console on the published port; `docker run … python -m pytest -q` passes; one command runs a batch and leaves logs in a mounted folder |
| W3.1 ☑ accepted 2026-11-16 ([R01](briefs/R01_review_20261116.md)); was: ◐ gate run 2026-11-16, awaiting review (B01; `eval_results/w31_20261116/`) | **RGB-only scored-world mirror.** Sensor list per vehicle comes from the scenario (`fleet.sensors`); `uavsim_forest_500` lists the RGB camera only. Drones with no LiDAR use the scenario's canopy prior for height | `cdawn/twin/sim.py` (manifest block), `cdawn/twin/sensors.py`, `scenarios/*.yaml`, `cdawn/autonomy/sensing.py` | Test: the 500 m manifest has one sensor per vehicle. Batch (5 seeds × 5 profiles × 2 ranges) into `eval_results/w31_<date>/`; this becomes the **RGB-only baseline** every later step is compared with |
| W3.2 ☑ accepted 2026-11-16 ([R01](briefs/R01_review_20261116.md)); was: ◐ gate run 2026-11-16, awaiting review (B01; `eval_results/w32_20261116/`) | **Sortie cap.** A drone must be on its pad within `T_MAX_BATTERY` of leaving it, whatever the energy model says: the return trigger takes the smaller of energy left and time left; the twin's judge log raises `sortie_overtime` | `cdawn/autonomy/agent.py`, `cdawn/autonomy/energy.py`, `cdawn/autonomy/gcs.py` (`_usable_s`), `cdawn/twin/sim.py` (truth check), `cdawn/eval/metrics.py` | New test fails on today's code. `python tools/sortie_duration.py <log dir>`: longest sortie ≤ `T_MAX_BATTERY` in a 10-run batch; 0 flat batteries |
| W3.2b ☑ closed 2026-11-16 with gate 1c **missed** (07 D84; B02 "Review, second session"): 1a, 1b, 1d accepted. History: Reviewed 2026-11-16: 1a accepted (07 D73); 1b accepted, a command dead time to be added (07 D74, D78); 1c gate amended, one more attempt (B02 Review). Second attempt 2026-11-16: dead time 0.55 s in the twin and the agents (07 D78–D80); 1c **missed** (W2.1 agent 47.0 s against 55–65 s, `eval_results/w33cal_20261116/`), residual recorded; 1d done 2026-11-16 (calibration table and baseline batch, `eval_results/w33cal_20261116/`), awaiting review | **Calibrate the twin to the organisers' simulator** (07 D58, brief B02 Part 1): decode curve from the W1.5 frames, velocity response from W1.2, landing time and hover wander from W2.1; a twin-against-`uavsim` table; a new baseline batch that replaces w31 as the reference | `scenarios/uavsim_forest_500.yaml`, `cdawn/twin/sim.py`, new `tools/twin_calibration.py` | B02 Part 1 gate. Evidence `eval_results/w33cal_<date>/` |
| W3.3 ☑ accepted 2026-11-18 (B02 sixth review, 07 D131: the 00 §4 gate met in the twin and reproduced, the kill criterion not met, the conveyor stays; separation, take-off and landing are still shown only by `uavsim` flights: B09 flight 3, W2.6; follow-ups F6, F8–F11 in the brief); was: ◐ started 2026-11-16. **2026-11-18: fifth session reviewed, accepted with follow-ups, step 4's fill rejected as it stands (07 D123); the gate batch on F1's commit by 2026-11-19 decides the kill criterion (D126); sixth session in the brief.** 2026-11-18 (B02 sixth session, awaiting review): F1 (07 D127), the analyser's apron rule (D128), landing budget 36.5 s (D129), F2 (D130); **the gate batch passes gate item 4 as D126 reads it**: 180 twin runs on `8d8df0a`, 0 hard-constraint events, 98.0 % and 10 of 10 at `R_COMM` 100 (`eval_results/w33_20261118/`). 2026-11-17 (B02 fifth session; its Result is now in `docs/briefs/B02_history_20261117_18.md`): live changes, the end rule, the mast link at `R_COMM` 50, a fast fill, repair by hand-over of launch turns (07 D118), the sweep's turns and the safety layer (D119, D120), the owed GCS and metric items (D121), one holder per confirm (D122); 0 hard-constraint events in every check-set flight (twin). 2026-11-17 (B02 fourth session, awaiting review): **clock slots** (`cdawn/autonomy/conveyor.py`, 07 D92) replace the D81 log; gate item 2 in metres passes 384 of 384 (`eval_results/b02_worker4_20261117/`); the agent flies them in the twin (`policy.mode: conveyor`): two runs at `R_COMM` 100, seed 1, 0 hard-constraint events, connectivity 96–98 %, 10 of 10 inside 10 s; detection 383 s (the fill), interventions not zero, no unwinding at the end, no repair (07 D97). **Reviewed 2026-11-17: accepted with follow-ups** (07 D98–D100): twelve review flights (`eval_results/b02_review4_20261117/flights.md`) add a `R_SAFE` breach under `endurance_drop` (19.74 m), 73.1 % connectivity and 6 of 10 at `R_COMM` 50, 77.0 % under `fail3`; fifth session's task in the brief. Kill criterion 2026-11-19, on the gate as restated in D100. Fifth session (2026-11-17): the take-off counts ArduCopter's arm-to-air time and entrants can stop at the waiting point (07 D109); the analyser's step-time floor (07 D110) | **Conveyor line** (00 §4, 07 D60–D63, brief B02 Part 2; replaces the "connected sweep line" wording of v2). One ordered chain of link and search slots from the GCS across the forest; every slot position a function of slot number, clock and live parameters; rotation and repair by the same one-slot step; two layers, one-way return, vertical moves only over the last slot and the own pad; apron mutex. Selected by the feasibility analyser when the fleet affords it; the current mode remains otherwise | new `cdawn/autonomy/formation.py`; `cdawn/autonomy/gcs.py`, `market.py`, `relay.py` (`feasibility`), `tasks.py`, `agent.py` (a `SLOT` task kind) | 00 §4 gate, against the W3.1 baseline on the same seeds. Evidence `eval_results/w33_<date>/` |
| W3.4 ◐ 2026-11-17 (B02 fifth session step 2, 07 D114: the line unwinds only after `sites.timing.window_s[1]` plus one pass; reviewed 2026-11-18, accepted in the twin (07 D123); ☑ once a checked `uavsim` flight flies it: B09 flight 2) | **The 30-minute site** (08 P6): the rotation is scheduled so the line is at full strength at `sites.timing.window_s[1]` | `cdawn/autonomy/gcs.py` | Detection delay of the last site ≤ the mean pass time, in ≥ 18 of 20 seeds |

Kill criterion for W3.3: 00 §4. Order inside W3 is fixed: 3.0 first (half a day, protects tier A),
then 3.1 and 3.2, because they change the baseline that 3.3 is judged against.

## W4 · Communication that degrades gracefully  ◐ (W4.1–W4.6 reviewed in the twin 2026-11-19, 07 D159; W4.7 open; `uavsim` in B05)  (any · 2–3 days · after W3.3)

| Step | What | Gate |
|---|---|---|
| W4.1 ☑ accepted 2026-11-19 (B04 review, 07 D159; twin only, `uavsim` in B05): 100 % of text reports at 1e-3 (`eval_results/w4_ber_20261119/`) | **Report first, image after.** The detection report (id, position, time: tens of bytes) is its own packet with priority; the image follows in chunks. The 10 s rule needs the image too `[S24]`, so log both times | At bit-error rate 1e-3, ≥ 95 % of text reports arrive; the report states image delivery separately |
| W4.2 ☑ accepted 2026-11-19 (B04 review, 07 D159; twin only, `uavsim` in B05): curve 1e-5…1e-1, images inside 10 s to 1e-3, reports to 3e-2, nothing at 1e-1 | **Packet size and redundancy that follow the measured link.** Chunk size chosen from the delivery ratio the link reports; repetition or block coding for the report packet when the ratio drops | Delivery curve for bit-error rate 1e-5 … 1e-1 in `eval_results/w4_ber_<date>/`: reports, images, latency. Above some rate nothing passes: state that rate |
| W4.3 ☑ accepted 2026-11-19 (B04 review, 07 D159; twin only, `uavsim` in B05) (`eval_results/b04_worker1_20261118/step4_rest/`) | **No GCS.** During a GCS outage and for drones out of contact, slots and sweeps continue from the last plan; reports queue; on reconnect the backlog drains in priority order | `gcs_outage` profile: finds during the outage are delivered after it; no drone idles; no hard-constraint event |
| W4.4 ☑ closed 2026-11-19 with the recovery targets **missed** (B04 review, 07 D159: D121 single losses 222–903 s or never, multiple never; `eval_results/w4_20261119/`) | **Relay and link loss.** Lose a link relay and a line drone (profiles `relay_loss`, `fail1`, `fail3`); cut one link | Recovery time ≤ 30 s at `R_COMM` 50 and ≤ 15 s at 100 (00 §2); every reassignment logged with its reason. **07 D138:** recovery is D121's `conveyor_recovery_s`; the two targets are reported, not asserted, in brief B04 (today 695–1320 s or never at 50: a hole rides out of the chain, and a spare does not shorten it) |
| W4.5 ☑ accepted 2026-11-19 (B04 review, 07 D159; twin only, `uavsim` in B05): 0 flat, 0 overtime in both profiles (`eval_results/w4_20261119/`) | **Interference zone and endurance drop** (`interference`, `endurance_drop`): route round the zone; re-plan every return when `T_MAX_BATTERY` changes `[S20]` | Both profiles: 0 flat batteries, 0 overtime sorties; connectivity drop and recovery reported |
| W4.6 ☑ closed 2026-11-19 with the 60 s target **missed** (B04 review, 07 D159: 69.6 / 82.8 s, one region per range; follow-up F4 to B05/B06) | **New emergency region and the end of the allotted time** `[S58]`. An emergency marked on the panel is searched first: the line turns toward it, or the nearest UAVs leave the line with a relay if that is faster; the response time is a logged metric. At `mission.duration_s` minus the time each UAV needs to get home, every UAV returns and lands on its own pad | `emergency` profile: marked → first UAV over the region ≤ 60 s (00 §2); new metric `emergency_response_s`; every run ends with all UAVs on their pads and the log says when |
| W4.7 ☐ cut from B04 (07 D158), to B06 | **Packet loss and link cuts as inputs**: a packet-loss fraction on every link and a per-link cut, as scenario commands (the panel exposes them in W7) | New profiles `loss_20`, `link_cut` run in the batch; delivery and latency reported |

Kill or fallback: block coding (W4.2) is optional; repetition plus small packets is enough for the
curve. Do not build a MAC or contention model.

## W5 · Safety to zero and the fleet-size curve  ☐  (any · 2 days · after W3.3)

| Step | What | Gate |
|---|---|---|
| W5.1 | Trace every remaining separation violation with `--keep-logs` and fix the cause (formation flight removes crossing paths; the apron and hand-overs remain) | 0 violations in 100 runs (2 ranges × 5 profiles × 10 seeds), worst separation ≥ `R_SAFE` |
| W5.2 ◐ `uavsim` side: the apron procedure (07 D62) measured 2026-11-16, accepted 2026-11-17 (B03 review; B03 step 2, `eval_results/uavsim_apron_20261116/`); agents and form-up time: B02, B05 | Launch and recovery under the judges' rule `[S47]`: airborne pairs in 3D, pads 6 m apart. Time to form the line from a cold start is measured | Form-up time in 06 §D; no violation during any take-off or landing in W5.1's batch |
| W5.3 | **Fleet-size sweep.** Score, connectivity, in-deadline reports and appearance → detection against fleet size, at `R_COMM` 50, 75, 100 | Curve in `eval_results/w5_fleet_<date>/`; `fleet.count` set from it with the reason in 07 `[S34]` |
| W5.4 ☑ accepted 2026-11-18 in the twin (B02 seventh review, 07 D138: the analyser's covered share, fleet and reason are in every run's log and the console's situation report, `R_COMM` 50 with the split chain's fleet 19) | Feasibility flag: for a fleet and range that cannot hold the area, the console and the log say what fraction is covered connected and why `[S32]` | Shown for `R_COMM` 50 with the chosen fleet |

## W6 · Evidence  ☐  (any · 2 days, mostly compute · after W3–W5)

| Step | What | Gate |
|---|---|---|
| W6.1 ☑ accepted 2026-11-16 ([R01](briefs/R01_review_20261116.md)); was: ◐ built 2026-11-16, awaiting review (B01; `tests/test_eval.py`) | Fix the log-folder collision: the folder name carries profile and parameters | Two jobs with the same seed and different `R_COMM` write two folders (test) |
| W6.2 | **Fixed-role baseline**: lawnmower lanes split between searchers, a fixed relay chain, no reassignment, no hot-swap. A scenario switch, not a fork of the code | `--profiles` batch runs with `policy.mode: baseline_fixed` |
| W6.3 | **Final batch on the frozen code**: 20 seeds × 11 profiles × `R_COMM` 50 and 100, ours and the baseline, same seeds | `eval_results/final_<date>/`; `tools/compare_batches.py` table; a difference inside the run-to-run spread is written as "not distinguishable" |
| W6.4 | Regenerate every table and figure in the report from `eval_results/` by script (`tools/make_report_assets.py`, written in this step) | The script rebuilds them from a clean checkout |
| W6.5 | Optional: CEM tuning of the final mode with a hard penalty for any hard-constraint event; held-out seeds | Only if W6.3 is finished by 25 Nov |

## W7 · Demo console essentials  ☐  (any · 1–2 days)

The organisers asked for a centralised control panel `[S25][S57]`; the full specification, what
exists and what to add is [11](11_CONTROL_PANEL.md). Build in the order of 11 §5 and stop when time
is up; each step is useful alone.

| Step | What (11 §5) | Gate |
|---|---|---|
| W7.1 | Default world is the organisers'; neutral feasibility wording; a Switch off button on every swarm row | Fresh start shows `uavsim_forest_500`; one click switches off any UAV |
| W7.2 | Event banner and recovery timer (08 U7) | Switch a UAV off: banner, then "recovered in N s" taken from the log |
| W7.3 | Compliance lights: hops ≤ `R_COMM`, separation ≥ `R_SAFE`, sortie ≤ `T_MAX_BATTERY`, geofence, last report inside 10 s | Each light turns red in a run built to break it |
| W7.4 | Scorecard grouped by the five measurable criteria with the organisers' metric names | Every field of 11 §4.1 shows a logged value |
| W7.5 | Bit-error number box, presets, loss read-out; packet-loss slider; cut a link | Each is logged as a `disturbance` and changes delivery within one planning cycle |
| W7.6 | Reports panel with image and latency | A report card shows the image and both times |
| W7.7 | Load disturbance script; download logs; End mission; Recall | A profile from `scenarios/eval_profiles.yaml` replays from the panel |
| W7.8 | 2D network graph; timeline with replay (08 U2); record button (08 U4) | Scrub to a logged failure and watch the recovery |

## W8 · Report, video, hand-in  ☐  (any · 3–4 days · needs W6)

Outline, claim → evidence map, video shot list and the hand-in checklist: [09](09_REPORT_AND_HANDIN.md).

| Step | What | Gate |
|---|---|---|
| W8.1 | Fill 09 §2 with the template's exact section titles (needs the template PDF, W0.4) | 09 §2 has no "title from template" placeholder left |
| W8.2 | Draft every section from the docs; every number carries its run path | 06 §C spot check: 5 random numbers traced to runs |
| W8.3 | Known Limitations written from STATUS "What does not" | Every unmet target of 00 §2 appears |
| W8.4 | Demo video: nominal sweep, a failure and recovery, bit-error slider, `R_COMM` change, a `uavsim` run | Under the organisers' length limit if one is given |
| W8.5 | Package and submit by e-mail `[S39]`; keep the sent archive and its SHA-256 | Archive listed in 09 §5; submission date in 07 |

## W9 · Rehearsal and portability drill  ☐  (ubuntu · 1–2 days · needs W2)

| Step | What | Gate |
|---|---|---|
| W9.1 | Clean machine, runbook only: fresh clone, organisers' container, our install script, one command | A person who did not write it gets a full run |
| W9.2 | Changed inputs with zero edits: other ports, other fleet sizes (4, chosen, 24), `R_COMM` 50 / 75 / 100, `R_SAFE` 15 / 25, `T_MAX_BATTERY` 15 | Mission runs or flags infeasible with numbers; never crashes, never stalls |
| W9.3 | Failure drills in `uavsim`: one drone, two drones at once, a drone whose camera is silent from the start, a late joiner (`uavsim spawn`) | Each result written in 06 §D whether or not it was graceful |
| W9.4 | Three consecutive clean full runs on fresh layouts | Three archives kept |

---

## 3. Rules for changing this plan

- A new package or step needs: the criterion it serves, a gate that is a command with an expected
  result, a kill criterion, a size, and a `D#` in 07.
- Promote an idea from [08](08_BACKLOG.md) only by writing it here. Demote a step by marking it ⊘
  with the reason.
- Do not reorder W0 → W1 on the Ubuntu track or W3.1 → W3.2 → W3.3 on the twin track.

## 4. What is already built (history)

Detail and evidence: 06 §D and 07. Kept short on purpose.

| Area | Built | Evidence |
|---|---|---|
| Config layer, scenarios, strict loader | ☑ | `tests/test_config.py` |
| Twin world: terrain, forest, sites per `[S12][S14]` | ☑ | `tests/test_world.py`, `tests/test_terrain_hold.py` |
| Physics models: decode fit, canopy transmittance, link, energy | ☑ | `tests/test_models.py`, `tests/test_comms.py` |
| Autonomy: belief with births, market tasking, relay spine, hot-swap, feasibility analyser, safety layer, health, agent FSM, mules, apron sequencing | ☑ (works end to end; weaknesses in STATUS) | `tests/test_mission.py`, `test_safety.py`, `test_delivery.py`, batches in `eval_results/` |
| Traffic avoidance (sampled reciprocal velocity obstacles), landing right of way | ☑ | 07 D36–D40, `eval_results/d40_20261114/` |
| Console: server, 3D scene, control panel, panels, follow camera | ☑ | `tests/test_server.py`, 06 §D 2026-11-12 and 2026-11-15 |
| Evaluation: log-only metrics, batch runner, compare tool, replay determinism | ☑ | `tests/test_eval.py`, `tests/test_truth_checks.py` |
| CEM tuner | ◐ implemented, never run to completion | `cdawn/eval/tune.py` |
| `uavsim` backend, Docker, report | ☐ | — |

## 5. Where the old lists went

| Old item | Now |
|---|---|
| 05 Phase 3.7 residuals (separation, relay churn, 1 km weak) | W5.1, W3.3; 1 km frozen (00 §6) |
| 05 Phase 5.3 CEM, fleet sweep | W6.5, W5.3 |
| 05 Phase 6 `uavsim` backend | W1, W2 |
| 05 Phase 7 report | W8 |
| Roadmap L2 | W1, W2 · L3 → W6.3 · L4 → W5.1 · L5 → W3.3, W4.1 · L6 → W8 · L7 → done 2026-11-15 (06 §D) |
| Roadmap L8 → W6.5 · L9 → W5.3 · L10 → W6.3 · L11 → W0.1 · L13 → superseded by W3.3 · L14 → 08 P1 (not promoted) |
