# STATUS — where the project stands

Last updated: **2026-11-17** · code at the commit that carries this file · **15 days to
the 02 Dec 2026 deadline** · next checkpoint: **Tue 2026-11-17** (05 §2) · from 2026-11-17 13:00
IST every session is the same model: read CLAUDE.md §8 before anything else.

## Now

| | |
|---|---|
| **Development machine** | **Brief B02** (`docs/briefs/B02_calibrated_twin_and_conveyor_line.md`): **fourth session reviewed 2026-11-17, accepted with follow-ups (07 D98–D101); the fifth worker session is next**, task in the brief; it runs without a review between steps and flies a check set after each (07 D102). Built and reviewed: clock slots (`cdawn/autonomy/conveyor.py`, 07 D92), gate item 2 in metres passes, the agent flies the conveyor in the twin (`policy.mode: conveyor`). Twelve review flights (`eval_results/b02_review4_20261117/flights.md`): at `R_COMM` 100 connectivity 98.2 %, 10 of 10 inside 10 s, closest pair 25.0 m; **but** a live `T_MAX_BATTERY` drop breaks `R_SAFE` (19.74 m), `R_COMM` 50 holds 73.1 % and 6 of 10, `fail3` 77.0 %. **Kill criterion 2026-11-19** (00 §4): what is still at stake is zero separation violations in every profile. Fifth session, in order: leaving the schedule and live changes safely; the end rule; the mast link at 50; a faster fill; repair by a hand-over of launch turns (07 D99); then the owed items. **Added by the B08 review, before step 3:** the take-off (reach the waiting point able to stop; account for ArduCopter's 7–9 s from arming to velocity control); the list is in the brief |
| **Simulator machine** | **Brief B03: reviewed 2026-11-17, accepted with follow-ups** (07 D107; `## Review` in `docs/briefs/B03_apron_and_fleet_scaling_in_uavsim.md`, evidence `eval_results/b03_review_20261117/`). All 14 archives, the real-time-factor table, the landing times and the packaging gate reproduce. Its follow-ups are in brief B02's task: the take-off figures, the braking reference and the landing budget. Nothing more to fly for B03; the machine is free for B09 |
| **Simulator machine, in parallel** | **Brief B08: reviewed 2026-11-17, accepted with follow-ups** (07 D105, D106; `## Review` in the brief). The conveyor's first flight in the organisers' simulator, 8 drones, `R_COMM` 100, 10 min battery: no hard-constraint event, closest pair 23.56 m at the gate (26 m planned), longest sortie 553.1 s from poses, every drone home; recomputed from the raw pose log (`eval_results/b08_review_20261117/`). **Next there: Brief B09** (`docs/briefs/B09_second_conveyor_flight_in_uavsim.md`, W2.8): the same case again, then 16 drones. **It waits for B02's take-off change on `main`** |
| **Then** | B04 (disturbances) → B05 (real fleet, packaging) → B06 (evidence, console) → B07 (report, hand-in). These four are **sketches**, rewritten by the reviewer when reached (07 D91). Order, dates and checkpoints: 05 §2 |
| **Needs the user** | (1) The **Stage 2 report template**: not in `../organiser_docs/`, no session has seen it since 2026-11-08; B07 cannot follow it without it. (2) The two-question e-mail (`docs/drafts/organiser_email.md`) from the team leader's address: **not sent**. Its relaunch question now matters more: the organisers' own table prints total airborne time per drone (B08 review). (3) Submission instructions when the organisers send them `[S53]`. (4) Whether the repository stays public (05 W0.3). (5) Being on the campus network to start simulator-machine sessions |

## What works (built, with evidence)

- `python tools/verify_all.py`: **202 tests pass, 1 skipped**, hardcode and fair-play audits pass, every
  cited `S#` is in the ledger, no upstream drift (2026-11-17, macOS arm64, `.venv`, at the B08 review).
- **Conveyor line on clock slots** (`cdawn/autonomy/formation.py`, `conveyor.py`, 07 D68–D70, D92): 45
  property tests; gate item 2 in metres passes; flown in the twin at `R_COMM` 50, 75 and 100. With fixed
  parameters no pair closer than 24.99 m in eleven flights, and both of the worker's flights reproduce
  exactly on a second machine (`eval_results/b02_review4_20261117/`). **First flight in `uavsim` (B08, reviewed)**: 8 drones,
  `R_COMM` 100, 13 sorties, none over 600 s, no pair below `R_SAFE`, all home within 0.02 m, landings 27.4–27.9 s from descent start.
- Reviewed and accepted on 2026-11-16 ([R01](briefs/R01_review_20261116.md)): the sortie cap, the
  RGB-only 500 m mirror, the Docker image of the twin (B01); the `uavsim` link, camera, decoder
  and fleet runner (W1.1–W1.5, W2.1).
- **Our unchanged agents and GCS fly four drones in the organisers' simulator**: sequenced
  take-offs, search, a report over our radio model, all four back on their pads within 0.07 m
  (`eval_results/uavsim_w21_20261116/`, run 2). One drone locates markers to 0.06–0.07 m.
- **Decode rate on real frames**: reliable at 15–20 m (20 m: 86–99 % per frame for 4 of 5 markers,
  every marker seen on every pass), nearly blind at 25 m and above; speed does not matter
  (`eval_results/uavsim_w15_20261116/`).
- **Calibrated twin, today's planner, 50 runs** (`eval_results/w33cal_20261116/`, calibration table
  `calibration.md`): the old planner breaks `R_SAFE` in 21 of 25 runs at `R_COMM` 100 (worst 4.71 m) and
  13 of 25 at 50 (10.86 m), as `uavsim` did (9.3 m); no collision, flat battery, fence exit or overtime
  sortie. The twin before B02 (w31) showed 1 and 5 such runs: it was optimistic.
- `tools/uavsim_bag_check.py` checks any run archive on any machine with no ROS 2: airborne time,
  closest airborne pair, landing offsets. It reproduced every pose-level number of the W2.1 report.
- The six organiser documents are in `../organiser_docs/`; the ledger was re-checked against them
  on 2026-11-16 (03 v3: S60–S66, C11, C12 added).

## What does not (measured)

| Problem | Evidence | Fixed by |
|---|---|---|
| **In the organisers' simulator: closest airborne pair 9.3 m (`R_SAFE` 20)**: a head-on crossing during two layer changes; a 50 m radio range gives 2.5 s of warning and ArduCopter needs 2–3 s | `eval_results/uavsim_w21_20261116/`, run 2 | B02 (structural separation, 07 D61), flown in B05 |
| **In the organisers' simulator: last drone airborne 381–384 s on a 360 s limit**: landings took 55–114 s against 22–25 s budgeted. With the D62 procedure, scripted: 34.25–37.0 s (`eval_results/uavsim_apron_20261116/`); the agents do not fly it yet | same | B02 (agents use the procedure and the 45 s budget), flown in B05 |
| **Old planner on the calibrated twin: `R_SAFE` broken in 21 of 25 runs at `R_COMM` 100** (worst 4.71 m), 13 of 25 at 50. Most of it is one livelock: two drones sent to the same confirm point close to 13.1 m every 10.4 s (547 of 575 breaches in seeds 4 and 1; mechanism checked in one run). The pairwise avoidance does not know the dead time | `eval_results/w33cal_20261116/`, `b02_review2_20261116/breach_pairs.txt` | B02 Part 2: one holder per confirm task before frontier searchers or fallback (b) fly (07 D86) |
| **Conveyor in the twin** (one flight per case): **`endurance_drop` at `R_COMM` 100 breaks `R_SAFE` twice, 19.74 m, and finds nothing** (the schedule is built once; 33 early exits with nothing ordering them). **`R_COMM` 50: connectivity 73.1 %, 6 of 10 inside 10 s** (no route to the mast for about 25 s of every 65.6 s step). `fail3` at 100: 77.0 %, 7 of 10 (no repair). Appearance → detection 271–383 s at 100 (the chain is whole only at 986 s). Safety layer changes a command 2713–5317 times per flight. No run ends with the drones home | `eval_results/b02_review4_20261117/flights.md`, `mast_link_gap.txt` | B02 fifth session, steps 1–6 (07 D98–D100) |
| Connectivity 15 % at `R_COMM` 50, 43 % at 100; reports inside 10 s: 0.0 and 2.8 of 10; appearance → detection 326 s and 266 s; recovery 199–252 s at 50 | `eval_results/w31_20261116` | B02 Part 2 (conveyor line, 00 §4) |
| **At `R_COMM` 50 the conveyor line is 75.5 % of the width, and the step time holds it there, not the landing budget** (B03 review). With 45 s landing + 19 s take-off (the scenario values): full width at 75 and 100 (fleets 20 and 18); 16 slots, fleet 20 at 50. Every landing budget below 45 s gives a wider line at 50 that fails the analyser's timing check (a step needs 59.5 s: 28.0 s of it the slide, 20.0 s the take-off). Take-off 27 s: 59.5 % at 50 | `eval_results/b03_review_20261117/budget_timing.txt` (analyser output, estimate) | B02 step 1 and its take-off item |
| **Real-time factor (B03 step 1, measured):** all airborne 0.957 / 0.670 / 0.450 / 0.317 / 0.199 for 4 / 8 / 12 / 16 / 23 drones; 0.138 at the conveyor's mix (18 airborne, 5 on pads). 00 §8 row 6 does not trigger: a 2400 s mission ≈ 4–5 wall h (estimate), so the hand-in run is sized for `R_COMM` 50. Command response median 0.75 s at 4 and 23 drones: `vehicle.response_delay_s` need not rise (B02 review follow-up 4 answered) | `eval_results/uavsim_scale_20261116/` | B03 step 1, done; follow-up 5 done |
| **Conveyor in `uavsim` (B08, one flight, reviewed): 23.56 m at the gate** against 26 m planned. ArduCopter takes 7–9 s from arming to velocity control and the schedule allows none; the four take-offs that reached the waiting point at 6.6–8.5 m/s went 3.1–7.5 m past it, the other nine at most 1.5 m. Off the schedule up to 24.8 m at sweep turns. After the launch cut-off the route to the mast falls to 69 % (no end rule). The analyser returns lines its own timing check rejects (10 min battery with 12–18 drones; landing 34 s with take-off 19 s at `R_COMM` 50). The organisers' review table shows 1031–1104 s airborne in total for drones that flew twice (limit 600 s per sortie) | `eval_results/uavsim_conveyor_20261117/`, `eval_results/b08_review_20261117/` | B02 (list in its brief); flown again in B09; relaunch question: the unsent e-mail |
| 8–12 false "drone lost" alarms per `uavsim` run | `uavsim_w21_…` | B04 step 2 |
| Bit-error rate tested only to 1e-4; 5 of 11 disturbance profiles never batch-tested (`gcs_outage` could not run at all until 2026-11-17: its `on` key was read as a boolean); no packet-loss or link-cut input; emergency response and end-of-mission not measured | `scenarios/eval_profiles.yaml` | B04 |
| No failure injection or control panel on the real fleet | — | B05 |
| Twin image on x86-64: builds and runs; **4 of B02's calibration tests fail in the image** (they read `eval_results/`, which the image excludes); provenance path (R01) | `eval_results/w30_x86_20261117/` | B02 (skip or copy the evidence), B06 step 4 |
| Report, demo video, reproducibility steps not started | — | B07 |

## Open points about the rules

Nine open points are in 00 §5 with the stricter reading we build for; the decisions already taken
and what would change each are in **00 §8**. Still owed by the organisers to every team: the
standard log format `[S33]`, and the Stage 2 submission instructions `[S53]` (the link on the
competition page is the closed Stage 1 form, `[S66]`, 03 C11).

## Handoff notes

- 2026-11-16 evening (reviewer): the conveyor head start was repaired and tested (07 D68–D70).
  **Still unreviewed line by line** after two B02 reviews: the Part 2 review owes it.
- **B03 → B02, measured 2026-11-16, reviewed 2026-11-17: `apron.landing_budget_s` = 45, `apron.takeoff_cycle_s` = 19.**
  45 is arrival over the pad → disarm (34.25–37.0 s, worst + 20 %); from the start of the descent, which is what the
  schedule counts, it is 29.5–36.25 s. 19 is take-off command → clear of the next climb; a take-off needs 6.95–7.30 s
  before velocity control (76 take-offs), the first of a run 17.5–20.25 s. Braking at 3 m/s² overshot 8.4–10.6 m, at
  1 m/s² under 1 m. The 3 m/s descent (36 s) does **not** give a fleet of 23 at 50. `eval_results/b03_review_20261117/`.
- **Build on the existing code; do not restart.** The frontier mode, the radio model, the console,
  the batch harness and the audits stay; the conveyor is a new mode beside them.
