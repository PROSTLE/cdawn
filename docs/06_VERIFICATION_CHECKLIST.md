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

### Gate 4 — console
| # | Check | Expected |
|---|---|---|
| B4.1 | Fail UAV from panel | drone stops in sim within 1 tick; `disturbance` event logged; peers reassign; recovery time shown |
| B4.2 | BER slider | PDR panel responds; log shows new BER |
| B4.3 | R_COMM slider | links redraw; cannot exceed ceiling |
| B4.4 | Endurance change | return triggers recompute (logged) |
| B4.5 | Truth leakage | with judge view OFF, no undetected site is sent to the browser (inspect WS payload) |
| B4.6 | Performance | ≥ 30 fps at 1080p with 1 km forest on a laptop GPU (record actual) |

### Gate 5 — evaluation
| # | Check | Expected |
|---|---|---|
| B5.1 | Self-compare | config vs itself → NOT DISTINGUISHABLE |
| B5.2 | Metrics regenerate | `python -m cdawn.eval.batch …` reproduces the §10 table from logs |
| B5.3 | Tuning honesty | θ evaluated on held-out seeds; train/test seed lists in the output file |

### Gate 6 — uavsim (Ubuntu/Docker only)
| # | Check | Expected |
|---|---|---|
| B6.1 | One drone end-to-end | arm, climb, nadir gimbal, square, land on own pad |
| B6.2 | Portability | changed ports / fleet size / params.yaml → zero edits |

## C. Anti-hallucination spot checks (do weekly and before submission)

- Pick 5 random numbers from code/config → find their `S#` in 03 or grade-A note. Any orphan = FAIL.
- Pick 5 random numbers from the report draft → find the run id that produced each. Any orphan = FAIL.
- Re-run `tools/check_upstream.py`; if organisers changed something, update 03 → code → this file.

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
