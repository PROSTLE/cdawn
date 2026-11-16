# STATUS — where the project stands

Last updated: **2026-11-17** · code at the commit that carries this file · **16 days to
the 02 Dec 2026 deadline** · next checkpoint: **Tue 2026-11-17** (05 §2) · from 2026-11-17 13:00
IST every session is the same model: read CLAUDE.md §8 before anything else.

## Now

| | |
|---|---|
| **Development Mac** | **Brief B02** (`docs/briefs/B02_calibrated_twin_and_conveyor_line.md`) Part 1: **1a decode curve and 1b velocity response done** (07 D68, D69); **stopped at 1c** (lone landing 32–33 s in the twin against 57–61 s measured; two models failed, B02 Result §4–§5); 1d (calibration table, baseline batch) and Part 2 not started. Next: a reviewer reads the Result and decides 1c |
| **Simulator machine** | **Brief B03** (`docs/briefs/B03_apron_and_fleet_scaling_in_uavsim.md`): real-time factor against fleet size, the apron procedure measured, install script. **Open, not started.** Campus network only; not available 00:00–06:00. Runs in parallel with B02; the two briefs own different files |
| **Then** | B04 (disturbances) → B05 (real fleet, packaging) → B06 (evidence, console) → B07 (report, hand-in). Order, dates and checkpoints: 05 §2 |
| **Needs the user** | (1) The **Stage 2 report template**: not in `../organiser_docs/`, no session has seen it since 2026-11-08; B07 cannot follow it without it. (2) The two-question e-mail (`docs/drafts/organiser_email.md`) from the team leader's address: **not sent**. (3) Submission instructions when the organisers send them `[S53]`. (4) Whether the repository stays public (05 W0.3). (5) Being on the campus network to start simulator-machine sessions |

## What works (built, with evidence)

- `python tools/verify_all.py`: **144 tests pass** (148 with the four of B03's uncommitted test file), hardcode and fair-play audits pass, every cited
  `S#` is in the ledger, no upstream drift (2026-11-16 evening, macOS arm64, `.venv`).
- **Conveyor geometry and sizing** (`cdawn/autonomy/formation.py`, 07 D68–D70): slots, the step,
  the apron schedule; 25 property tests (B02 Part 2 gate item 1). Geometry only: nothing flies it.
- `python tools/verify_all.py`: **126 tests pass**, hardcode and fair-play audits pass, every cited
  `S#` is in the ledger, no upstream drift (2026-11-17, Windows 11 x86-64, `.venv`; the `uavsim`-only
  `pymavlink` and `opencv-contrib-python` must be installed too, see B02 Result §6).
- Twin calibrated, awaiting review (B02 1a, 1b): decode curve from our own frames, capped above
  25 m, plates sized by height (07 D68); ArduCopter's velocity lag, and the agents plan their stops
  with it, so the cruise at `R_COMM` 50 is 7.35 m/s, not 9.49 (07 D69). `tools/twin_calibration.py`.
- Reviewed and accepted on 2026-11-16 ([R01](briefs/R01_review_20261116.md)): the sortie cap, the
  RGB-only 500 m mirror, the Docker image of the twin (B01); the `uavsim` link, camera, decoder
  and fleet runner (W1.1–W1.5, W2.1).
- **Our unchanged agents and GCS fly four drones in the organisers' simulator**: sequenced
  take-offs, search, a report over our radio model, all four back on their pads within 0.07 m
  (`eval_results/uavsim_w21_20261116/`, run 2). One drone locates markers to 0.06–0.07 m.
- **Decode rate on real frames**: reliable at 15–20 m (20 m: 86–99 % per frame for 4 of 5 markers,
  every marker seen on every pass), nearly blind at 25 m and above; speed does not matter
  (`eval_results/uavsim_w15_20261116/`).
- Twin, RGB only, sortie cap, 8 drones, 50 runs (`eval_results/w31_20261116`): 9.9 / 9.8 finds of
  ≈ 10.2 at `R_COMM` 50 / 100; 0 collisions, flat batteries, geofence exits, overtime sorties.
  **This twin is not yet calibrated** (below), so treat these as optimistic.
- `tools/uavsim_bag_check.py` checks any run archive on any machine with no ROS 2: airborne time,
  closest airborne pair, landing offsets. It reproduced every pose-level number of the W2.1 report.
- The six organiser documents are in `../organiser_docs/`; the ledger was re-checked against them
  on 2026-11-16 (03 v3: S60–S66, C11, C12 added).

## What does not (measured)

| Problem | Evidence | Fixed by |
|---|---|---|
| **In the organisers' simulator: closest airborne pair 9.3 m (`R_SAFE` 20)**: a head-on crossing during two layer changes; a 50 m radio range gives 2.5 s of warning and ArduCopter needs 2–3 s | `eval_results/uavsim_w21_20261116/`, run 2 | B02 (structural separation, 07 D61), flown in B05 |
| **In the organisers' simulator: last drone airborne 381–384 s on a 360 s limit**: landings take 55–114 s against 22–25 s budgeted; the apron handles one drone at a time | same | B02 Part 1, B03 step 2 (07 D62) |
| **The twin still lands faster than the organisers' simulator**: 32–33 s against 57–61 s for a lone landing. Decode and velocity response now match (07 D68, D69) | `eval_results/w33cal_20261117/`, `uavsim_w21_…` | B02 1c (stopped; reviewer decides) |
| Connectivity 15 % at `R_COMM` 50, 43 % at 100; reports inside 10 s: 0.0 and 2.8 of 10; appearance → detection 326 s and 266 s; recovery 199–252 s at 50 | `eval_results/w31_20261116` | B02 Part 2 (conveyor line, 00 §4) |
| **The apron decides how wide the conveyor line is.** Analyser, provisional 60 s landing + 25 s take-off: 11 slots, 36 % / 65 % / 75 % of the width at `R_COMM` 50 / 75 / 100. Full width needs a landing ≤ 49 s at 100, ≤ 41 s at 75; at 50, 35 + 20 s gives 92 %. Overlap on far-apart pads does not help (8 of 24 pads) | 00 §4 table; `python tools/conveyor_estimate.py --fleet 24 --needs` (estimate) | **B03 step 2** (measured landing and take-off; try a faster descent); 00 §8 row 15 |
| Real-time factor with more than four drones is unknown (0.33× and 0.62× both on record for four) | R01 | B03 step 1; rule in 00 §8 row 6 |
| 8–12 false "drone lost" alarms per `uavsim` run | `uavsim_w21_…` | B04 step 2 |
| Bit-error rate tested only to 1e-4; 5 of 11 disturbance profiles never batch-tested; no packet-loss or link-cut input; emergency response and end-of-mission not measured | `scenarios/eval_profiles.yaml` | B04 |
| No failure injection or control panel on the real fleet; our scipy fix is not in an install script | — | B03 step 3, B05 |
| Twin image not built on real x86-64; provenance holds an absolute path | R01 | B03 step 3, B06 step 4 |
| Report, demo video, reproducibility steps not started | — | B07 |

## Open points about the rules

Nine open points are in 00 §5 with the stricter reading we build for; the decisions already taken
and what would change each are in **00 §8**. Still owed by the organisers to every team: the
standard log format `[S33]`, and the Stage 2 submission instructions `[S53]` (the link on the
competition page is the closed Stage 1 form, `[S66]`, 03 C11).

## Handoff notes

- 2026-11-17 (worker, B02 Part 1): 1a and 1b done and committed; 1c stopped after two failed
  landing models; the twin's hand-off and wander code exists but no scenario enables it. The
  likeliest missing effect is command or pose latency in the `uavsim` loop (B02 Result §5). The
  w31 batch is still the only baseline: the 1d batch on the calibrated twin has not been run.

- 2026-11-16 (reviewer, last session of the earlier reviewing model): review R01; decisions
  D58–D67; the search mode is now the **conveyor line** (00 §4); briefs B02–B07 written; plan and
  calendar re-ordered (05 §2); CLAUDE.md §8 rewritten for same-model worker and reviewer sessions.
  No existing autonomy code was changed. Nothing flown since W1.5 run 3.
- 2026-11-16 evening (reviewer, user request): the head start on the conveyor was repaired and
  tested (07 D68–D70; B02 "Head start" says what the worker still owes: entry at the gate, the
  shared apron, slots on board). Written by the reviewing model, so it is **unreviewed**: the
  session that reviews B02 reviews it too. B03 was in progress in this checkout at the time
  (untracked `uavsim` apron and scale-test files, one apron run): not reviewed, not touched.
- B03 hands two measured numbers to B02 through this section: `apron.landing_budget_s` and
  `apron.takeoff_cycle_s`. Until then B02 uses 115 s and 25 s. **Write them here when measured.**
- The simulator machine: long runs detached inside the container; archives to `../uavsim_runs/`
  on the Mac, never into this repository.
- **Build on the existing code; do not restart.** The frontier mode, the radio model, the console,
  the batch harness and the audits stay; the conveyor is a new mode beside them.
- Estimates in 00 §4 (fleet sizes, pass times) are **geometry, not results**. B02 measures them.
