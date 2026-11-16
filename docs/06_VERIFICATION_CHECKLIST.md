# 06 · Verification checklist — "is everything actually working?"

How to use: run the command, compare with *Expected*, write the date and result. A box is ticked
only with evidence (command output or log path). If a check is skipped, write **SKIPPED + reason**,
never a tick.

One-shot runner: `python tools/verify_all.py` runs every automated check below and prints a
PASS/FAIL table (exit code ≠ 0 on any FAIL).

## A. Always-on audits (every change)

| # | Check | Command | Expected | Last result |
|---|---|---|---|---|
| A1 | Unit tests | `python -m pytest -q` | all pass | |
| A2 | Hardcode audit | `python -m pytest -q tests/test_no_hardcode.py` | 0 violations; no stale exemptions | |
| A3 | Fair-play audit | `python -m pytest -q tests/test_fairplay.py` | autonomy never imports twin; no RTL; no truth strings | |
| A4 | Upstream drift | `python tools/check_upstream.py` | "no drift" vs ledger (03 header) or a list of changed facts | |
| A5 | Ledger citations | `python tools/verify_all.py --ledger` | every `S#` cited in code exists in 03 | |

## B. Phase gates

### Gate 1 — config and world
| # | Check | Expected |
|---|---|---|
| B1.1 | Corrupt scenario (delete a key) | `ConfigError` naming the key and file |
| B1.2 | Intrinsics check value | fx ≈ 205.5 px (640 px, 2.0 rad) within 1 % |
| B1.3 | Footprint check value | width ≈ 3.115·h within 1 % (S15 table: 20 m → 62 m) |
| B1.4 | Same seed twice | identical world hash |
| B1.5 | Site rules | 10 sites; types id%5; ≥ 15 m separation; ≥ 5 m edge; 1–3 at t=0; last = window end |
| B1.6 | Tree heights | per-species std > 0; global min/max within configured bounds; no two adjacent canopies forced equal |
| B1.8 | Hill terrain (`forest_1km`) | relief in the search area > 75 % of `relief_m`; mean slope 8–25 %; bad `ridge_weight` → `ConfigError`; apron level at pad height (`tests/test_terrain_hold.py`) |
| B1.7 | uavsim preset fidelity | area ±250, GCS −365, 24 pads at 6 m, under-canopy fraction 0, flat terrain |

### Gate 2 — physics models
| # | Check | Expected |
|---|---|---|
| B2.1 | Decode curve vs S15 | (a) px50 lies between the 30 m and 35 m plate sizes (20.5 / 17.6 px); (b) mean absolute error over the 5 points ≤ 0.06; (c) deviance logged. *Revised 2026-11-08 from "±0.15 per point": the source table is non-monotone, so no pixel-only model can meet it — see 07 §3 D7.* |
| B2.2 | Transmittance | τ = 1 with no crown on the ray; τ strictly decreasing with chord length; τ ∈ [0,1] |
| B2.3 | AOS integration | integrated detection prob. non-decreasing with number of distinct views |
| B2.4 | PER(BER) | BER 0 → PER 0 (link term aside); BER 1 → PER 1; monotone |
| B2.5 | Range | no link beyond R_COMM; slider change takes effect next tick |
| B2.6 | Energy | hover endurance = T_MAX_BATTERY ± 1 %; P(V) has an interior minimum (max-endurance speed) |

### Gate 3 — autonomy (headless batch, ≥ 5 seeds per preset)
| # | Check | Expected |
|---|---|---|
| B3.1 | Hard constraints | collisions 0; min separation ≥ R_SAFE; geofence 0; out-of-charge 0 |
| B3.2 | No RTL | fair-play audit + no `RTL` in command log |
| B3.3 | Return to own pad | every landed drone within pad radius of its own spawn pose |
| B3.4 | Rotation | at least one planned hot-swap in any run longer than T_MAX_BATTERY; relay slot never vacant during a planned swap |
| B3.5 | Birth term | a cell searched before a spawn regains belief; revisit happens |
| B3.6 | Late site | the site that appears at window end is found in ≥ N/M seeds (report the ratio) |
| B3.7 | Feasibility analyser | with R_COMM tiny or fleet tiny it prints "infeasible" with numbers instead of failing silently |
| B3.8 | Hold ring in radio range | every inner-ring hold point, at its hold height, is within R_COMM of the GCS mast and not below the safety floor, in both presets (`tests/test_terrain_hold.py`) |
| B3.9 | Final descent and climb-first | a vehicle on final over its pad is not lifted by traffic; below the obstacle top there is no ground speed (`tests/test_safety.py`) |
| B3.10 | Truth checks see every airborne drone | a drone below the ground off its pad is a `uav-ground` collision; two drones low in a valley below pad height raise a separation violation; settling on the own pad is not a collision (`tests/test_truth_checks.py`, 07 D35) |

### Gate 4 — console
| # | Check | Expected |
|---|---|---|
| B4.1 | Fail UAV from panel | drone stops in sim within 1 tick; `disturbance` event logged; peers reassign; recovery time shown |
| B4.2 | BER slider | PDR panel responds; log shows new BER |
| B4.3 | R_COMM slider | links redraw; cannot exceed ceiling |
| B4.4 | Endurance change | return triggers recompute (logged) |
| B4.5 | Truth leakage | with judge view OFF, no undetected site is sent to the browser (inspect WS payload) |
| B4.6 | Performance | ≥ 30 fps at 1080p with 1 km forest on a laptop GPU (record actual: the console shows measured fps and frame time, bottom right) |
| B4.7 | No world value in `web/` | slider bounds, button magnitudes, deadline, fleet limit, antenna height come from `init`; change `console.wind_gust_mps` in the scenario → the button label and the gust change with no edit under `web/` |

### Gate 5 — evaluation
| # | Check | Expected |
|---|---|---|
| B5.1 | Self-compare | config vs itself → NOT DISTINGUISHABLE |
| B5.2 | Metrics regenerate | `python -m cdawn.eval.batch …` reproduces the §10 table from logs |
| B5.3 | Tuning honesty | θ evaluated on held-out seeds; train/test seed lists in the output file |
| B5.4 | Replay determinism | same scenario, seed, parameters in two fresh processes with different `PYTHONHASHSEED` → identical vehicle state and logs (`tests/test_truth_checks.py::test_replay_is_deterministic`, 180 sim s) |

### Gate 6 — uavsim (Ubuntu x86-64 with Docker only; spec in [10](10_UAVSIM_BACKEND.md))
| # | Check | Expected | Package |
|---|---|---|---|
| B6.1 | One drone end-to-end | arm, climb, nadir gimbal, square, land on own pad; never RTL | W1.2 |
| B6.2 | Portability | changed ports / fleet size / params.yaml → zero edits | W2.5, W9.2 |
| B6.3 | Marker decode and position on real frames | id decoded at 20 m; position error against `ground_truth.json` read after the run is logged | W1.4 |
| B6.4 | Decode rate against height and speed | table for 15–35 m and 0–10 m/s from real frames | W1.5 |
| B6.5 | Four drones, full loop | sequenced take-off, search, decode, report, land on own pads; run archive kept | W2.1 |
| B6.6 | Comms and failures on the real fleet | out-of-range report is delayed until back in range; a drone whose SITL is stopped from outside is detected from silence | W2.2–W2.4 |
| B6.7 | Judges' view | `uavsim review`: closest two airborne vehicles ≥ `R_SAFE`; every drone lands on its own pad | W2.6 |

### Gate 7 — the plan's new gates (twin)
| # | Check | Expected | Package |
|---|---|---|---|
| B7.0 | Docker image | builds on a clean machine; console opens; tests pass inside | W3.0 |
| B7.1 | RGB-only mirror | every vehicle in the `uavsim_forest_500` manifest has exactly one sensor, the RGB camera | W3.1 |
| B7.2 | Sortie cap | `python tools/sortie_duration.py <logs>` exits 0 on a 10-run batch; 0 flat batteries | W3.2 |
| B7.3 | Sweep line against the RGB-only baseline, same seeds | at `R_COMM` 100: connectivity ≥ 90 %, reports inside 10 s ≥ 9 of 10, mean appearance → detection ≤ 80 s, no hard-constraint regression | W3.3 |
| B7.4 | Report delivery against bit-error rate | curve 1e-5 … 1e-1; ≥ 95 % of text reports at 1e-3 | W4.1, W4.2 |
| B7.5 | All 11 disturbance profiles plus `loss_20`, `link_cut` | each runs; recovery time per type; 0 hard-constraint events | W4, W6.3 |
| B7.6 | Emergency response and end of mission | marked → first drone over the region ≤ 60 s; all drones on their pads at the end | W4.6 |
| B7.7 | Separation | 0 violations in 100 runs | W5.1 |
| B7.8 | Fleet curve | score, connectivity, in-deadline reports against fleet size at `R_COMM` 50, 75, 100 | W5.3 |
| B7.9 | Final batch | 20 seeds × profiles × 2 ranges, ours and the fixed-role baseline, same seeds | W6.3 |

## C. Anti-hallucination spot checks (do weekly and before submission)

- Pick 5 random numbers from code/config → find their `S#` in 03 or grade-A note. Any orphan = FAIL.
- Pick 5 random numbers from the report draft → find the run id that produced each. Any orphan = FAIL.
- Re-run `tools/check_upstream.py`; if organisers changed something, update 03 → code → this file.
- Check the pose log the way the organisers will `[S27][S59]`: hop lengths against `R_COMM`,
  separation against `R_SAFE`, longest sortie against `T_MAX_BATTERY`, positions against the
  geofence. A rule that holds only in our own metrics does not hold.

## D. Results log

| Date | Check(s) | Result | Evidence |
|---|---|---|---|
| 2026-11-08 | Gate 0 | PASS | docs 01–07 written; ledger verified at uavsim@a09359a, meity@d42d39e |
| 2026-11-09 | A1–A3, A5 | PASS | 52 tests incl. audits + server WebSocket test; ledger: 30 S# cited, all in 03 |
| 2026-11-09 | B4.5 truth gate | PASS | tests/test_server.py; live WS run: no `truth` field until judge view on |
| 2026-11-09 | B4 console | FAIL→fixed | refactor removed `b64()` → every WS init crashed (user saw RECONNECTING); restored + test_server.py added |
| 2026-11-09 | B3.1 hard constraints (batch, 500 m, 4 seeds × 5 profiles × R_COMM 50/100 = 40 runs) | **FAIL** | eval_results/b500_v1: collisions 0, geofence 0, but **3 out-of-charge** and **15 separation violations** in 40 runs; worst min separation 12.4 m (baseline, R_COMM 100) |
| 2026-11-09 | G1 finds (same batch) | measured | mean found 9.0–9.8 of 10 except fail3 @ R_COMM 50: 6.8/10 |
| 2026-11-09 | G2 deadline (same batch) | **not met** | in-10 s reports: ~0 at R_COMM 50 (tethered infeasible, flagged); 3.0–4.2 per run at 100 m |
| 2026-11-12 | A1–A3 | PASS | `python -m pytest -q`: 61 passed (52 + terrain/hold-ring/window/final-descent/climb-first tests) |
| 2026-11-12 | A4 upstream drift, A5 ledger | PASS | `tools/check_upstream.py`: no drift (uavsim@a09359a, meity@d42d39e); `tools/verify_all.py --skip-upstream`: 30 S# cited, all in 03 |
| 2026-11-12 | B1.8 hill terrain | PASS | tests/test_terrain_hold.py; seeds 3/7/11: relief 80 m, mean slope ≈ 15 %, p95 ≈ 29 %, max ≈ 40 % (07 D20) |
| 2026-11-12 | 1 km world before the fixes (seeds 1–3, R_COMM 50, new terrain) | **FAIL** | found 0/10 on all three; out of charge on 2 of 3 seeds; connectivity 3–6 %. Cause: hold point outside radio range and hill return energy (07 D21, D23). eval_results/verify_20261112/before_fixes_1km.jsonl (rows `new80`; rows `old40` are the same seeds on the old 40 m terrain: found 5, 0, 0) |
| 2026-11-12 | B3.8, B3.9 | PASS | tests/test_terrain_hold.py, tests/test_safety.py |
| 2026-11-12 | B3.1 hard constraints after 07 D21–D25 (10 runs: 1 km seeds 1–3 at R_COMM 50 and 100; 500 m seeds 1–2 at 50 and 100; baseline profile) | **FAIL (1 item)** | eval_results/verify_20261112: collisions 0, out of charge 0, geofence 0; **1 separation violation** (17.95 m, 500 m world, R_COMM 100, seed 1). Small N; the disturbance profiles of b500_v1 were not re-run |
| 2026-11-12 | G1 finds (same 10 runs) | measured | 500 m: 10, 9 (R_COMM 50) and 9, 9 (100). 1 km: 5, 0, 4 (R_COMM 50) and 5, 5, 6 (100) |
| 2026-11-12 | G2 deadline (same 10 runs) | **not met** | in-10 s reports: 0 at R_COMM 50 in both worlds; 500 m at 100: 3, 2; 1 km at 100: 0, 0, 2 |
| 2026-11-12 | B4 console, visual | PASS | rebuilt console (07 D26) driven in a browser on the final code: new-run form (seed, R_COMM), launch, speed, selection + frame, top-down, judge view, layers, live mission with relay links; no script errors |
| 2026-11-12 | B4.6 performance | **SKIPPED** | sustained fps not measurable in the embedded browser pane (it throttles animation). One frame of the 1 km overview, 1.8 M triangles in 68 draw calls, rendered and finished in 2.6 ms on an RTX 3050 Laptop GPU at 1228×774; measure in a normal browser tab (fps is shown on screen) |
| 2026-11-12 | 1 km finds, cause trace (seed 2, R_COMM 50: 0/10) | diagnosed, **not fixed** | eval_results/verify_20261112/diag_1km_seed2_rcomm50.txt: search at 51–68 m AGL (above the S15 decode cliff); 3 detections, 0 delivered (second hold ring 73.5 m from the mast); 16 % canopy measured, 6 of 10 sites never overflown. See 05 §3.7 (the old build-phases file, in git history at `a73c4c6`; the three causes are in 07 D21, D27–D29) |
| 2026-11-14 | A1–A5 | PASS | `python -m pytest -q`: 82 passed; `tools/verify_all.py`: 30 S# cited, all in 03; upstream: no drift (uavsim@a09359a, meity@d42d39e) |
| 2026-11-14 | B3.10 truth checks see every airborne drone, B5.4 replay determinism | PASS | `tests/test_truth_checks.py` (fails on the old twin, passes on the new); full 2400 s 1 km mission bit-identical under PYTHONHASHSEED 1 and 2 (7734 events each) |
| 2026-11-14 | B5.4 across processes in a batch | **FAIL→fixed** | same job, 74d98df: batch 13.77 m + 1 flat battery, replay 13.65 m + none. Cause multi-threaded OpenBLAS; with one thread fresh and reused processes agree. Fixed by 07 D39; single runs of `l3_20261114` and `d36_20261114` are not replayable |
| 2026-11-14 | B3.1 hard constraints, disturbance profiles (L3), **before**: 74d98df, 100 runs (2 worlds × 5 profiles × seeds 1–5 × R_COMM 50/100) | **FAIL** | `eval_results/l3_20261114/`: **2 collisions** (1 km fail1/fail3 seed 5: a failed mule fell onto one stacked below it, 07 D37), 1 out of charge, 65 separation violations in 47 runs, worst 0.6 m |
| 2026-11-14 | same 100 jobs on a3cb069 (D35, D36) | **FAIL** (rejected) | `eval_results/d36_20261114/`: 56 collisions (17 in 500 m, 39 in 1 km; the traced ones were landing drones dodging into the ground, 07 D38), 2 out of charge, 14 separation violations |
| 2026-11-14 | same 100 jobs on 46dc3c2 (D37, D38) | **FAIL** (rejected) | `eval_results/d38_20261114/`: 0 collisions but **40 out of charge** (landers deadlocked, 07 D40), 17 separation violations |
| 2026-11-14 | B3.1 same 100 jobs, **now**: 291ac00 (D35–D40) | **FAIL (1 item)** | `eval_results/d40_20261114/`: collisions **0**, out of charge **0**, geofence **0**; **14 separation violations in 11 of 100 runs**, worst 15.5 m (R_SAFE 20). Untraced. Table in 08 §1 |
| 2026-11-14 | G1 finds, G2 deadline (same batch, now) | measured / **not met** | finds per run: 500 m 9.6 (R_COMM 50), 9.8 (100); 1 km 6.4, 6.9 (of ≈10.2 incl. the `combined` emergency site). In-10 s reports: **0.0 at R_COMM 50 in both worlds**; 3.0 (500 m) and 0.1 (1 km) at 100. No change from before beyond run-to-run spread |
| 2026-11-15 | A1–A3 on macOS arm64, Python 3.13.4, numpy 2.5.4 | PASS | `python -m pytest -q`: 82 passed in 42 s, on `a73c4c6` |
| 2026-11-15 | A4 upstream drift (by hand: fresh clones of both organiser repos) | PASS | heads still `uavsim@a09359a` and `meity_grand_challenge@d42d39e`, both dated 2026-11-05 |
| 2026-11-15 | B4 console live, B4.6 performance | PASS (partly) | console started with `python -m cdawn.server`, mission launched at ×20 in the built-in browser pane: **52 fps, 19.2 ms**, 28 000 trees, no script errors. Viewport about 800 × 600, Apple-silicon laptop; **not measured at 1080p**, so B4.6's stated condition is still open |
| 2026-11-15 | Sortie length against `T_MAX_BATTERY` 20 min (new check, 03 C10) | **FAIL** | `eval_results/audit_20261115/sortie_duration.txt`: 500 m world, baseline, fleet 8, seed 1 at `R_COMM` 50 and seed 2 at 100: longest sortie 20.8–23.8 min; **15 of 16 drones over the limit**. Cause: battery capacity is hover power × `T_MAX`, cruise draws less (104 W hover, 69 W at 10 m/s). Fix: 05 W3.2 |
| 2026-11-15 | Scored-world fidelity of `uavsim_forest_500` | **FAIL** | `cdawn/twin/sim.py` builds every vehicle's manifest entry with RGB, thermal and LiDAR in both presets; the organisers' drone has RGB only `[S8][S56]`. How many of the 500 m finds depend on the extra sensors was not measured. Fix: 05 W3.1 |
| 2026-11-15 | Batch logging | **FAIL** | `--keep-logs` with `--rcomm 50,100` and one seed wrote both runs into one folder (`<scenario>_s<seed>_<second>`, opened in append mode): the log is two runs interleaved. Fix: 05 W6.1. Batches without `--keep-logs` are unaffected |
| 2026-11-15 | Disturbance coverage of the d40 batch | measured | 5 of the 11 profiles in `scenarios/eval_profiles.yaml` were run (`baseline`, `fail1`, `fail3`, `ber_1e-4`, `combined`); never run in a batch: `fail2`, `relay_loss`, `gcs_outage`, `interference`, `emergency`, `endurance_drop`. Highest bit-error rate tested: 1e-4 |
| 2026-11-15 | d40 batch re-aggregated per profile (500 m, per-run means over 5 seeds) | measured | connectivity 13–17 % (`R_COMM` 50), 41–47 % (100); detect → GCS median 42–44 s (50), 21–26 s (100); recovery `fail1` 245 s, `fail3` 399 s (50), 10 s, 91 s (100); relay reassignments 14 with 0 planned (50), 119–263 (100). Source `eval_results/d40_20261114/b500/runs.jsonl` |
| 2026-11-16 | A1–A3 after W3.2 (B01 Part 1) | PASS | `python -m pytest -q`: **89 passed** (82 + `tests/test_sortie_cap.py` 5 + 2 in `tests/test_eval.py`), macOS arm64, Python 3.13.4, code `df9d10e` |
| 2026-11-16 | B7.2 new test fails on the old code | PASS | `tests/test_sortie_cap.py` against the code of `e4ff719` (same autonomy as `8f9cb4a`): 4 of 5 fail (cruise at `v_max` lasts 1812 s on a 1200 s battery; a drop to 4 min leaves a 274 s sortie). The 5th (seed 2) passes on both |
| 2026-11-16 | B7.2 sortie cap, batch (500 m, seeds 1–5 × `baseline,fail1,endurance_drop` × `R_COMM` 50, 100 = 30 runs, logs kept) | **PASS** | `eval_results/w32_20261116/`: `tools/sortie_duration.py` exit 0, longest sortie **18.96 min**, 0 over `T_MAX_BATTERY` (15 min after the `endurance_drop` at 300 s), 0 tolerated; judge-side `sortie_overtime` 0; flat batteries 0, collisions 0, geofence exits 0 |
| 2026-11-16 | Separation (same batch) | measured | 1 violation in 30 runs: `endurance_drop` seed 4 `R_COMM` 50, `uav_2`/`uav_7` at the apron, min 15.86 m: `uav_7` began a `land_critical_energy` landing 1.8 s after `uav_2` was cleared to land (t = 1097–1116 s). Shared profiles against d40: 2 → 0 violations. Not fixed here (05 W5.1) |
| 2026-11-16 | W6.1 log folders | PASS | 30 runs wrote 30 folders `<scenario>_<profile>_R_COMM<r>_s<seed>_<stamp>` (`eval_results/w32_20261116/logs`, not committed); test `test_batch_log_folders_carry_profile_and_parameters` |
| 2026-11-16 | W3.2 against d40 (shared profiles `baseline`, `fail1`) | measured | `eval_results/w32_20261116/compare_d40.md`, `compare_d40_metrics.md`: finds 9.4–10.0 of 10 (d40 9.6–9.8); appearance → detection rose at `R_COMM` 100 baseline 200 → 312 s; connectivity and in-10 s reports within run-to-run spread |
| 2026-11-16 | B7.1 RGB-only mirror (B01 Part 2) | PASS | `tests/test_rgb_mirror.py` (5 tests): every `uavsim_forest_500` vehicle has exactly one sensor, `camera.rgb`; a 600 s 500 m mission emits no thermal, LiDAR or canopy observation; a 1200 s `forest_1km` mission still emits all kinds; `forest_1km` 900 s seed 4 fleet 6 event and judge hashes identical before and after the change |
| 2026-11-16 | A1–A5 after W3.1 | PASS | `python -m pytest -q`: **94 passed**; `python tools/verify_all.py --skip-upstream`: A1, A2, A3, A5 PASS, A4 skipped as asked |
| 2026-11-16 | W3.1 RGB-only baseline batch (500 m, seeds 1–5 × 5 profiles × `R_COMM` 50, 100 = 50 runs, code `5e20fee`) | measured | `eval_results/w31_20261116/`: finds 9.9 (50) and 9.8 (100) per run of ≈ 10.2, d40 9.6 and 9.8; in-10 s 0.0 and 2.8 (d40 0.0, 3.0); connectivity 15.3 % and 42.9 % (d40 15.0, 44.3); collisions 0, out of charge 0, geofence 0, sortie overtime 0 (longest 19.25 min). New reference for W3.3 (08 §1b) |
| 2026-11-16 | Separation (same batch) | **FAIL** (target 0) | 6 violations in 6 of 50 runs (d40: 9 in 7 of 50); worst 13.71 m (`combined`, `R_COMM` 100; d40 worst 15.5 m). Not traced in this brief (05 W5.1) |
| 2026-11-16 | B7.0 Docker image (B01 Part 3) | PASS | `eval_results/w30_20261116/README.md`: native arm64 and `buildx --platform linux/amd64` builds exit 0; console HTTP 200 on the published port; `scripts/run.sh tests` 94 passed in the container; one-seed batch wrote `runs.jsonl` and logs to the mounted folder; mounted `params.yaml` with `R_COMM: 100` appears in provenance. amd64 image: 29-test subset passed under emulation, full suite not run there; not yet built on a clean x86-64 machine |
| 2026-11-16 | W1.1 organisers' environment on the simulator machine (one drone by hand, headless) | run, gate **partial** | `eval_results/uavsim_w11_20261116/README.md`: image digest `sha256:fffd75d1…e0b22b`; plugins built; `uavsim up` → GUIDED, arm, take-off to 20.0 m, LAND on its own pad (same latitude and longitude, no RTL) → `uavsim down` → `uavsim review` (airborne 98 s, max 20.0 m); archive sha256 `344d0582…08e3f9` (not committed, 07 D53). Library versions in 10 §2. Not done: a teammate repeating it from 10 §2 alone |
| 2026-11-16 | Real-time factor and camera rate, 1 drone, organisers' defaults (software rendering) | measured | same folder: RTF 1.00; camera ≈ 9.8 Hz. 4, 12, 24 drones not measured |
| 2026-11-16 | B6.1 one drone end to end, our code (W1.2) | **PASS** | `eval_results/uavsim_w12_20261116/README.md`: `tools/uavsim_one_drone.py` exit 0 (GUIDED, arm, 20 m, gimbal −89.96°, 40 m square on velocity setpoints, NAV_LAND over the spawn point, no RTL); judges' pose log via `tools/uavsim_pad_check.py`: ended 0.25 m from its start, pad radius 1.6 m, ON PAD; `uavsim review` airborne 90 s, flown 211 m |
| 2026-11-16 | Autopilot position against judges' truth; velocity tracking (W1.2 run) | measured | same folder: `tools/uavsim_ekf_vs_truth.py` horizontal mean 0.16 m, max 0.22 m, clock offset −0.2 s; 90 % of 5 m/s in 2.25–3.0 s, peak 5.05 m/s |
| 2026-11-16 | A1–A5 after the link | PASS | `python tools/verify_all.py --skip-upstream`: 104 passed (10 new in `tests/test_uavsim_link.py`, which also pass inside the organisers' container under Python 3.10); hardcode audit gains one reviewed exemption (`MS_PER_S` in `link.py`) |
| 2026-11-16 | B6.3 marker decode and position on real frames (W1.3, W1.4) | **PASS** | `eval_results/uavsim_w14_20261116/README.md`: `tools/uavsim_marker_test.py` searched lanes with no site knowledge, hovered over its own estimate of each new id; after `uavsim down`, `tools/uavsim_marker_error.py`: hover mean estimate 0.058 / 0.066 / 0.069 m from the true plate (ids 4, 5, 8); 738 decodes median 0.20 m, p95 1.44 m, max 1.91 m; 0 wrong ids; frames received 6162, processed 5674, dropped 100 (counted); landed 0.15 m from its start, pad radius 1.6 m |
| 2026-11-16 | Camera rate and clock under load (same run) | measured | 8.4 frames per simulated second on ROS 2 (nominal 10); image stamp 0.07–0.17 s ahead of autopilot time |
| 2026-11-16 | A1–A5 after camera and decoder | PASS | `python tools/verify_all.py --skip-upstream`: 118 passed (13 in `tests/test_uavsim_detect.py`, 11 in `tests/test_uavsim_link.py`) |
| 2026-11-16 | B6.5 four drones, full loop (W2.1), run 1 | **FAIL** (landing) | `eval_results/uavsim_w21_20261116/README.md`: our agents and GCS on the real fleet (`R_SAFE` 20, `R_COMM` 50, `T_MAX_BATTERY` 6 min): sequenced take-offs, search, 1 report at the GCS over our radio model; only 1 of 4 drones on its own pad by the judges' log (offsets 1.41–2.54 m, pad radius 1.6 m) |
| 2026-11-16 | B6.5 four drones, full loop (W2.1), run 2 after the centring fix | **PASS** (gate items) | same folder: take-offs at 28.5 / 53.0 / 77.5 / 103.5 s; 45 decodes; marker 7 reported, 0.95 m from the true plate, received 28 s after detection; **4 of 4 on their own pads** (0.03–0.07 m) |
| 2026-11-16 | Separation in the organisers' simulator (`uavsim review`, run 2) | **FAIL** | closest two airborne drones 9.3 m < `R_SAFE` 20 m: head-on crossing at about 41 m, ENROUTE (outbound) against MULE (inbound), closing about 20 m/s, beacons heard only inside `R_COMM` 50 m. Run 1: 21.0 m |
| 2026-11-16 | Sortie length in the organisers' simulator (`uavsim review`) | **FAIL** | the last drone launched was airborne 384 s (run 1) and 381 s (run 2) against a 360 s `T_MAX_BATTERY` |
| 2026-11-16 | Real-time factor, 4 drones | measured | 0.33–0.36 with the organisers' software rendering; GPU rendering in a separate container 0.25–0.38: no gain |
| 2026-11-16 | Landing time in the organisers' simulator against the agents' budget | measured | `eval_results/uavsim_w21_20261116/landing_times.json`: LANDING → disarm 55–114 s, budget 22–25 s (+ 20 s reserve); centring 3.5–4.8 s, ArduCopter LAND from 1.5 m 4.8–6.2 s; the rest is waiting for neighbouring landings and a slow final descent |
| 2026-11-16 | B6.4 decode rate against height and speed, run 1 (W1.5) | measured | `eval_results/uavsim_w15_20261116/README.md`: our detector (OpenCV 5.0 defaults) on real frames, per in-view frame: 15 m 0.92–0.99, 20 m 0.59–0.68, 25 m 0.02–0.08, 30 m 0.00, 35 m 0.04–0.06, at 0–10 m/s alike; the twin's model gives 0.967 up to 30 m. Estimate used 0.139 m from the true plate |
| 2026-11-16 | B6.4 across-track decode rate, run 2 (W1.5) | measured | `eval_results/uavsim_w15_20261116/README.md`: marker 1, estimate 0.066 m from truth; per frame at 6 m/s, offsets 0–28 m: 15 m 0.99–0.96, 0.55 at 21 m (image edge); 18 m 0.90–0.93; 20 m 0.93–0.99. Marker 0 (run 1) gave 0.59–0.68 at 20 m: per-marker variation large. (The Mac's sleep dropped the SSH session only after the run had finished; nothing lost; an earlier row called it interrupted) |
| 2026-11-16 | B6.4 decode rate over more markers at 20 and 25 m, run 3 (W1.5) | measured | `eval_results/uavsim_w15_20261116/README.md`: markers 4, 5, 8 (estimates 0.11–0.15 m from truth): 20 m 0.86–0.99 per frame, 25 m 0.00–0.38. With runs 1–2: 20 m reliable for 4 of 5 markers, seen on every pass; 25 m not |
| 2026-11-16 | Battery limit on the W1.5 run 3 test flight | **FAIL** (test harness) | airborne 1225 s against 1200 s (`uavsim review`): the tool's fixed 1080 s cut-off ignored the distance home. Tool fixed to head home when flight time + return time + landing margin reaches the limit; not yet re-flown |
| 2026-11-16 | A1–A5 (`python tools/verify_all.py`, `.venv`, macOS arm64) at review R01 | PASS | 119 passed; hardcode and fair-play audits pass; ledger citations present; no upstream drift (`uavsim@a09359a`, `meity@d42d39e`) |
| 2026-11-16 | Review R01: B01 gates re-run (`tools/sortie_duration.py` on `eval_results/w32_20261116/logs`; both batch tables recomputed from `runs.jsonl` by an independent script) | PASS | 30 runs, longest sortie 18.96 min, 0 over the limit; w31: 9.92 / 9.80 finds, 15.3 % / 42.9 % connectivity, 0.00 / 2.76 reports inside 10 s, separation violations in 5 and 1 of 25 runs (worst 13.7 m), 0 collisions, flat batteries, geofence exits, overtime. `docs/briefs/R01_review_20261116.md` |
| 2026-11-16 | Review R01: W2.1 archives re-checked from the pose bag with `tools/uavsim_bag_check.py` (no organiser code) | confirms the worker's report: **two hard-constraint breaches** | run 2 (`cdawn_20261116T084542Z`): closest airborne pair 9.34 m (drones 2 / 3, t = 184.8 s), airborne 198.0 / 339.5 / 354.1 / 380.8 s on a 360 s limit, final offsets 0.06 / 0.06 / 0.07 / 0.03 m. Run 1 (`…T074133Z`): 194.2 / 337.8 / 354.6 / 384.1 s, closest 21.05 m, offsets 2.18 / 1.84 / 1.41 / 2.54 m. Archives in `../uavsim_runs/` (not committed, 07 D53) |
| 2026-11-16 | Ledger against the source documents: PS, QA, FAQ and the e-mails of 3, 14 and 30 Oct re-read page by page; competition page re-read in a browser | no wrong entry; five facts missing, now S60–S66; the page's "Submission link" is the closed Stage 1 form | `docs/03` v3; documents in `../organiser_docs/` |
| 2026-11-16 | A1–A5 (`python tools/verify_all.py`, `.venv`, macOS arm64) after the conveyor geometry change (07 D68–D70) | PASS | 148 passed; hardcode and fair-play audits pass; 33 cited `S#` in the ledger; no upstream drift |
| 2026-11-16 | B02 Part 2 gate item 1, property tests on `cdawn/autonomy/formation.py` (`python -m pytest tests/test_formation.py -q`): 120 random evaluator settings (`R_COMM` 30–100, `R_SAFE` 10–25, `T_MAX_BATTERY` 8–25 min, fleet 4–24, landing 25–115 s, take-off 15–30 s) on the organisers' world turned and mirrored, 61 of them with a line; 40 random times and step fractions each | PASS, 25 tests. **Geometry only: nothing flies this yet** | Hops ≤ `relay_spacing_fraction × R_COMM`; every pair ≥ `R_SAFE + buffer` (to 0.5 m, a tenth of the buffer) at rest and during a step, also while the line sweeps; every slot inside the geofence and `R_SAFE + buffer` from every pad; footprints cover the width or the stated share; planned sortie ≤ `T_MAX_BATTERY − policy.landing_reserve_s`; no two apron movements at once unless their pads allow it. Five deliberate breakages of the module: four made tests fail, the fifth (design's own pair check switched off) changed no output |
| 2026-11-16 | Analyser output for the organisers' world, fleet 24, `T_MAX_BATTERY` 20 min (`python tools/conveyor_estimate.py --fleet 24 --needs`, and with `--landing 45`, `--landing 35 --takeoff 20`). **Estimate, not a result** | the apron limits the line at every range with the provisional 60 s landing | Landing 60 s, take-off 25 s: 11 slots, period 91 s, fleet 14; width covered 35.5 % / 64.5 % / 75.1 % at `R_COMM` 50 / 75 / 100. Landing 45 s: 14 slots, 59.5 % at 50, full width from `R_COMM` 80. Landing 35 s, take-off 20 s: 18 slots and 91.5 % at 50 (fleet 23), full width at 75 and 100 (fleet 19, 17). Slowest landing that holds the full width with a 25 s take-off: 9 s at 50, 41 s at 75, 49 s at 100. Overlap on far-apart pads: 8 of 24 pads qualify, never used |
| 2026-11-16 | Correction to the A1–A5 row above ("148 passed"): that count included four tests of `tests/test_uavsim_fleettest.py`, an uncommitted file of the B03 session working in the same checkout. `python -m pytest -q --ignore tests/test_uavsim_fleettest.py` on the committed tree | PASS | 144 passed (119 before + 25 in `tests/test_formation.py`); with the uncommitted file 148 passed; audits, ledger and upstream drift as in that row |
| 2026-11-16 | B03 step 2: the apron procedure of 07 D62 in the organisers' simulator, 4 drones on neighbouring pads, 4 runs (`tools/uavsim_apron_test.py`; judged with `tools/uavsim_bag_check.py --r-safe 20 --t-max-s 1200` and `tools/uavsim_pad_check.py` from each archive) | PASS: arrival over the pad → disarm **34.25–37.0 s** over 12 landings (target ≤ 40 s met; 37.25–38.0 s with the agents' 1 m rule); shortest safe take-off interval 17.5–18.5 s; closest airborne pair 25.72–25.73 m; 16 of 16 landings on the own pad (≤ 0.02 m); longest airborne 172.2 s. `apron.landing_budget_s` 45, `apron.takeoff_cycle_s` 19 handed to B02 | `eval_results/uavsim_apron_20261116/` (archives in `../uavsim_runs/`, SHA-256 in the README) |
| 2026-11-17 | B02 1a: twin decode against W1.5 (`tests/test_twin_calibration.py`; `python tools/twin_calibration.py`); A1–A5 (`tools/verify_all.py`, `.venv`, Windows 11 x86-64) | PASS | Pooled per height: 15 m 902/970, 18 m 523/568, 20 m 1272/1528, 25 m 101/1174, 30 m 0/687, 35 m 24/492. Twin per frame 0.938 / 0.921 / 0.813 at 15 / 18 / 20 m (inside the measured row ranges 0.547–1.0, 0.898–0.95, 0.588–0.992); 0 at 25, 30, 35 m (cap 24.7 px; the uncapped logistic gave 0.118 at 25 m against 0.086 measured). 123 tests pass |
| 2026-11-17 | B02 1b: twin velocity response against W1.2 (`tests/test_twin_calibration.py`: step, stop, head-on at the horizon speed, all on `Simulation._integrate`); `pytest -q` (`.venv`, Windows 11 x86-64) | PASS | Fit over 172 ticks: τ 0.826 s, a 1.88 m/s², rms 0.445 m/s. 0 → 5 m/s: 90 % after 2.80 s in the twin, 2.25–3.0 s measured (overshoot 0.7–1.1 % measured, 0 modelled). Twin stopping distance ≤ the planned one at 0.5–10 m/s; head-on at the horizon speed stops ≥ `R_SAFE` apart for (R_COMM, R_SAFE) = (50, 20), (40, 20), (30, 25), (100, 20). 126 tests pass |
| 2026-11-17 | B02 1c: lone landing in the twin against W2.1 (target 55–65 s; measured 57.2, 60.7 s), two models (`tools/twin_calibration.py --landing-attempts`) | **FAIL twice; step stopped** | Measured hand-off only: 32.4 s. + Ornstein–Uhlenbeck hover wander fitted to the hover statistics (σ 1.5 m/s, τ 8 s): 36.4–71.2 s over 6 seeds, stall 23.3 s against 33.4 s. W2.1 agent configuration (commit `3eceaf9`, matched by provenance hash) on the calibrated airframe: 33.4 s. None adopted. `eval_results/w33cal_20261117/landing_attempts.json`; analysis in B02 Result |
| 2026-11-17 | A1–A5 (`tools/verify_all.py`, `.venv`, Windows 11 x86-64) with the 1c mechanics present and switched off | PASS | 126 passed; audits, ledger citations, upstream drift pass |
| 2026-11-17 | A1–A5 (`tools/verify_all.py`, `.venv`, Windows 11 x86-64) after rebasing B02 Part 1 onto the reviewer's conveyor commits (`0623288`–`39da16e`); this session's decisions renumbered D68, D69 → **D73, D74** (D68–D72 were published meanwhile) | PASS | 151 passed (126 + 25 in `tests/test_formation.py`); audits, ledger citations, upstream drift pass |
| 2026-11-16 | Review of B02 Part 1: A1–A5 (`tools/verify_all.py`, `.venv`, macOS arm64) on `main` after pulling B02 Part 1 and replaying B03 step 2, with the B03 session's uncommitted files present. The five B02 rows above are dated 2026-11-17; their commits are from 2026-11-16 | PASS | 156 passed; audits, ledger citations, upstream drift pass |
| 2026-11-16 | Review of B02 1a: pooled decode rows recomputed from the raw `frames.jsonl` of W1.5 runs 1–3 (5 419 frames) | PASS | Identical to `uavsim_forest_500.yaml`: 902/970, 523/568, 1272/1528, 101/1174, 0/687, 24/492. Off-centre at 20 m, run 2: 0.985 at 21 m, 0.932 at 28 m |
| 2026-11-16 | Review of B02 1b: W1.2 velocity log fitted as one record with a command dead time (`python eval_results/b02_review_20261116/deadtime_fit.py`) | **FINDING** | Sum of squares 19.7 with a 0.50 s dead time, 37.5 at best with none, 47.8 for the adopted values; every leg shows the response 0.5–0.75 s late. Leg by leg (the tool's way) the dead time looks no better (67–76 against 68.1) |
| 2026-11-16 | Review of B02 1c: lone landing in the twin with the setpoints 0.6 s late, measured hand-off on (`eval_results/b02_review_20261116/deadtime_landing.py`; a patch from outside, not a scenario value) | mechanism found | W2.1 agent configuration 56.0 s on 3 seeds (measured 57.2, 60.7 s); today's agent 41.6 s; 0.4 s late 38.0 s, 0.8 s late 78.6 s |
| 2026-11-16 | B02 1b second attempt: W1.2 fitted as one record with a dead time (`python tools/twin_calibration.py --json eval_results/w33cal_20261116/calibration_fit.json`) | PASS | Dead time 0.55 s, τ 0.065 s, 2.25 m/s²: sum of squares 15.9 (none: 37.5); flat 0.50–0.60 s (16.13–16.17). Model at the twin's 0.2 s tick: 90 % of 5 m/s after 2.60 s (measured 2.25–3.0 s) |
| 2026-11-16 | B02 1b tests extended (`tests/test_twin_calibration.py`): step reaches 90 % in 2.25–3.0 s and nothing moves inside the dead time; twin stop ≤ planned stop with the dead time and ≥ it minus one tick; head-on at the horizon speed keeps `R_SAFE`; scenario values equal the tool's fit | PASS | 8 passed |
| 2026-11-16 | B02 1c amended gate: W2.1 agent configuration, lone landing on the calibrated twin, seeds 1–6 (`python tools/twin_calibration.py --landing eval_results/w33cal_20261116/landing_check.json`) | **FAIL** | 47.0 s on every seed against 55–65 s (measured 57.2, 60.7 s). Today's agent: 31.6 s. Dead time 0.7 s would give 55.0 s; not adopted (07 D78: one attempt) |
| 2026-11-16 | A1–A5 (`tools/verify_all.py`, `.venv`, Windows 11 x86-64) after B02 1b/1c second attempt (07 D78–D80) | PASS | 156 passed; every `forest_1km` test passes on the new airframe values; audits, ledger citations, upstream drift pass. Before D80, three `tests/test_sortie_cap.py` tests failed (a drone flat 1.3 m over its pad; a landing 122.8 s after a drop, bound 120 s) |
| 2026-11-16 | B02 step B: analyser with B03's measured apron values, now the scenario's (`python tools/conveyor_estimate.py --fleet 24 --needs uavsim_forest_500` → `eval_results/w33cal_20261116/conveyor_estimate_45_19.txt`) | estimate | 45 s + 19 s: `R_COMM` 100: 4 + 10 slots, 100 %, fleet 18; 75: 5 + 10, 100 %, fleet 19; 50: 7 + 9, **75.5 %**, fleet 20, limited by the apron. Full width at 50 needs a landing ≤ 15 s |
| 2026-11-16 | B02 1d calibration table, twin against `uavsim` (`eval_results/w33cal_20261116/calibration.md`) | written | Decode at 15/18/20 m: 0.938/0.921/0.813 against pooled 0.930/0.921/0.832; 0 at 25 m and above (measured 0.086, 0, 0.049; capped). 90 % step 2.60 s (2.25–3.0). W2.1 agent's hover: mean 1.50 m, rms 1.66 m, 24 % within 1 m (measured 1.55–1.60, 1.77–1.80, 24–31 %); stall 20.0 s (33.0–33.8); landing 47.0 s (57.2, 60.7). Vertical acceleration not calibrated |
| 2026-11-16 | B02 1d baseline batch on the calibrated twin, frontier planner, 50 runs (`eval_results/w33cal_20261116/`) against w31 | **as expected: worse** | Separation violations: `R_COMM` 100: 575 in 21 of 25 runs, worst 4.71 m (w31: 1 in 1, 13.71 m); 50: 38 in 13 of 25, worst 10.86 m (w31: 5 in 5, 15.86 m). 0 collisions, 0 flat batteries, 0 geofence exits, 0 overtime sorties, longest sortie 1147.2 s. Baseline at 100: 9.0 ± 1.2 finds (10.0), connectivity 43.4 ± 9.7 % (44.7). `tools/compare_batches.py --by-world` printed an empty table for these two batches |
| 2026-11-16 | B02 Part 2 gate item 2, protocol only (`tests/test_conveyor_protocol.py`, harness of on-board books, beacons within `1/relay_spacing_fraction` slots, step clock, no GCS; `R_COMM` 50 chain: 16 slots, period 65.6 s) | PASS (protocol), flight not tested | 30 tests pass. Outside the suite: 20 of 20 seeds at 30 % loss with one loss, 10 of 10 seeds over 300 s with two losses. Before D81's two rules: 7 of 20 seeds failed at 30 % loss (identity bug), and every loss test failed (cascade) |
| 2026-11-16 | A1–A5 (`tools/verify_all.py`, `.venv`, Windows 11 x86-64) with B02 1d and the slot protocol | PASS | 186 passed; audits, ledger citations, upstream drift pass |
| 2026-11-16 | B03 step 2 addendum (07 D83): the apron procedure with a 3 m/s descent, 4 drones, 1 run (`tools/uavsim_apron_test.py --descent 3.0`; judged with `tools/uavsim_bag_check.py` and `tools/uavsim_pad_check.py`) | PASS: arrival → disarm 27.25–29.5 s over 4 landings (2 m/s: 34.25–37.0 s); take-off interval 17.5–18.5 s; closest airborne pair 25.73 m; 4 of 4 on the own pad (≤ 0.03 m). Budget 36 s if the scenario's descent becomes 3 m/s (4 landings only) | `eval_results/uavsim_apron_20261116/run5_descent3/`, README addendum |
| 2026-11-16 | Review of B02 second session: A1–A5 (`tools/verify_all.py`, `.venv`, macOS arm64) on B02's five commits with B03's two rebased on top | PASS | 187 passed; audits, ledger citations, upstream drift pass |
| 2026-11-16 | Review: 1d table recomputed from `eval_results/w33cal_20261116/runs.jsonl`; `tools/twin_calibration.py --landing` re-run | PASS | Identical: 575 breaches in 21 runs, worst 4.71 m (`R_COMM` 100); 38 in 13, 10.86 m (50); W2.1 agent 47.0 s on six seeds, today's agent 31.6 s. 1c stays **missed** (07 D84) |
| 2026-11-16 | Review: seed 4, baseline, `R_COMM` 100 re-flown with logs (`eval_results/b02_review2_20261116/breach_pairs.py`) | **FINDING** | Same row as the batch (97 breaches, 10.27 m). 97 of 97 are two drones in CONFIRM on the same task, closing to 13.1 m every 10.4 s; one drone 804 s in CONFIRM. Seeds 4 and 1 hold 547 of the 575 (07 D86) |
| 2026-11-16 | Review: slot protocol checked at every tick, one loss at the middle slot, 20 seeds per loss rate (`eval_results/b02_review2_20261116/protocol_every_tick.py`) | **FINDING** | No loss: 0 s with two drones in one slot. 30 %: 20 of 20 seeds, 2–11 s per run, up to 5 s in a row; end check passes 20 of 20. 50 %: end check fails 6 of 20. Gate item 2 not passed (07 D85) |
| 2026-11-16 | Review: lone landing, agents planning with a 0.55 s dead time, the twin's airframe given more (`eval_results/b02_review2_20261116/approach_margin.py`) | margin measured | 31.6 s at 0.55 s; 32.8, 32.4, 33.6, 35.8, 40.6 s at 0.7, 0.8, 0.9, 1.0, 1.2 s; never lands at 1.5 s (600 s limit). Twin only |
| 2026-11-16 | B02 Part 2 gate item 2 with the every-tick assertion of D85 (no two drones in one slot at any tick, 30 % loss), three protocol designs (`eval_results/b02_worker3_20261116/README.md`) | **FAIL** | Caterpillar: losses at slots 1, 7, 8 fail (partition; a pair at 22.42 m). Derived `flood_s` 48 s: 29 of 30 cases pass, 30 % seed 24 fails. Derived `flood_s` + gap windows: 24 of 30. Committed protocol (D81) unchanged; its suite (30 cases, checked half a period after a step) still passes |
| 2026-11-16 | A1–A5 (`tools/verify_all.py`, `.venv`, Windows 11 x86-64) at `49e2077` plus this session's documents and evidence (no code change) | **A1 FAIL on Windows only** | pytest cannot collect `tools/uavsim_scale_test.py` (B03, `ee8c1fa`): `os.sysconf` does not exist on Windows. Without that file: 187 passed. A2–A5 pass. For B03 (its file) |
| 2026-11-16 | B03 step 1: real-time factor against fleet size in the organisers' simulator, fleets of 4, 8, 12, 16 (`tools/uavsim_scale_test.py`, 180 s all airborne with every camera decoded; each archive judged with `tools/uavsim_bag_check.py --r-safe 20 --t-max-s 1200`) | PASS (gate: 4–16 measured, every archive passes): factor 0.957 / 0.670 / 0.450 / 0.317; 0 frames dropped; every drone on its own pad; closest airborne pair 28.72 / **20.06** / 25.00 / 25.01 m (8 drones: an overshoot at a hold point, no breach; tool changed, 07 D82); longest airborne 764.7 s. 00 §8 row 6 does not trigger: a 2400 s mission at the `R_COMM` 50 fleet ≈ 3.7–4.4 wall h (estimate) | `eval_results/uavsim_scale_20261116/` (archives in `../uavsim_runs/`, SHA-256 in the README) |
| 2026-11-17 | B02 third review, re-runs on a clean export of `c864b92` (macOS arm64, `.venv`): the worker's attempt 2b by its README; `eval_results/b02_review2_20261116/protocol_every_tick.py`; `tests/test_conveyor_protocol.py` and `tests/test_formation.py` as committed | **reproduced** | Attempt 2b: 6 failed, 24 passed, the six cases the worker named. Every-tick count: identical to the committed output. Committed suites: 55 passed. Attempts 1 and 2a not re-run. `eval_results/b02_review3_20261117/` |
| 2026-11-16 | B03 step 3, W2.2 check: were the W2.1 reports delivered only once our radio model gave a route? (`tools/uavsim_report_route.py` on `eval_results/uavsim_w21_20261116/run{1,2}/events.jsonl`) | PASS: run 2 (the 28 s report) no route in 26 state rows before delivery at 201.73 s, one hop at 201.98 s (53.3 → 47.9 m to the mast, `R_COMM` 50); run 1 no route in 24 rows, one hop at 262.69 s. The log has 1 s state rows only, so the route's moment is known to 1 s | `eval_results/uavsim_w22_check_20261116/` |
