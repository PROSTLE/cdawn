# B02 Part 1, second session: dead time, landing check, calibration table, baseline batch (2026-11-16)

Brief: `docs/briefs/B02_calibrated_twin_and_conveyor_line.md` ("Result, second session"). Windows 11
x86-64, `.venv` (Python 3.13). The first session's attempts are in `../w33cal_20261117/` (dated a day
ahead; their commits are from 2026-11-16).

| File | What it is | Made by |
|---|---|---|
| `calibration_fit.json` | Every fit the tool makes: 1a decode rows and cap, 1b one-record fit of dead time, lag and limit (with the profile over fixed dead times and the best fit without one), the per-leg 90 % statistic, 1c hand-off times | `python tools/twin_calibration.py --json eval_results/w33cal_20261116/calibration_fit.json` |
| `calibration.md` | **The calibration table** (brief B02 1d): decode, airframe response, landing and hover, twin against `uavsim`, with what is not calibrated | written from the two files above |
| `conveyor_estimate_45_19.txt` | The analyser with B03's measured apron values (B02 step B) | `python tools/conveyor_estimate.py --fleet 24 --needs uavsim_forest_500` |
| `runs.jsonl`, `summary.md`, `batch.log` | **The 1d baseline batch** on the calibrated twin, today's (frontier) planner, code `1ff73b7`: 500 m world, seeds 1–5, profiles baseline, fail1, fail3, ber_1e-4, combined, `R_COMM` 50 and 100 (50 runs) | `python -m cdawn.eval.batch --scenario uavsim_forest_500 --seeds 1-5 --profiles baseline,fail1,fail3,ber_1e-4,combined --rcomm 50,100 --out eval_results/w33cal_20261116` |
| `compare_w31_metrics.md` | That batch against `../w31_20261116` (the twin before B02), per range and profile | `python tools/compare_metrics.py w33cal=… w31=…` (with `PYTHONIOENCODING=utf-8` on Windows) |
| `compare_w31.md` | `tools/compare_batches.py … --by-world`: prints an empty table for these two batches (not investigated; the metrics table above has the numbers) | |
| `landing_check.json` | The amended 1c gate (07 D78): a lone lander in the calibrated twin (dead time 0.55 s, lag 0.065 s, 2.25 m/s², the measured hand-off on), six seeds, flown by the W2.1 agent configuration (rebuilt from git by its provenance hash) and by today's agent | `python tools/twin_calibration.py --landing eval_results/w33cal_20261116/landing_check.json` |

## 1c result

| Lander | Twin, seeds 1–6 | `uavsim` (W2.1, drone 0) | Gate |
|---|---|---|---|
| W2.1 agent configuration | 47.0 s on every seed | 57.2, 60.7 s | 55–65 s: **fail**, 8–14 s short |
| Today's agent (07 D79 approach) | 31.6 s on every seed | not flown | reported only |

How steep the landing time is in the dead time (`delay_sensitivity` in the same file: seed 1, the
fitted lag and limit, only the dead time changed; not a fit):

| Dead time (s) | 0 | 0.40 | 0.50 | **0.55** | 0.60 | 0.70 | 0.80 |
|---|---|---|---|---|---|---|---|
| W2.1 agent (s) | 31.8 | 34.2 | 43.2 | **47.0** | 47.6 | 55.0 | 74.0 |
| Today's agent (s) | 32.0 | 31.6 | 31.6 | **31.6** | 31.6 | 32.0 | 32.2 |

The one-record fit puts the optimum at 0.55 s with a flat minimum from 0.50 to 0.60 s (sum of
squares 16.13, 15.95, 16.17; 18.36 at 0.70 s; `calibration_fit.json`, `velocity.profile`). The data do not choose 0.7 s, so it was not adopted (one
attempt, 07 D78). Today's agent no longer depends on the dead time: its approach is the inverse of
the same stopping model (07 D79), so it does not limit-cycle over the pad.

## 1d baseline batch: the calibrated twin against the twin before B02

Hard constraints, all 25 runs per range pooled (computed from the two `runs.jsonl` files):

| `R_COMM` | Batch | Closest pair, worst run | Separation violations (runs with any) | Collisions | Flat batteries | Geofence exits | Sorties over `T_MAX_BATTERY` | Longest sortie |
|---|---|---|---|---|---|---|---|---|
| 100 | w31 (before) | 13.71 m | 1 (1 of 25) | 0 | 0 | 0 | 0 | 1155.0 s |
| 100 | **w33cal (calibrated)** | **4.71 m** | **575 (21 of 25)** | 0 | 0 | 0 | 0 | 1147.2 s |
| 50 | w31 (before) | 15.86 m | 5 (5 of 25) | 0 | 0 | 0 | 0 | 1131.8 s |
| 50 | **w33cal (calibrated)** | **10.86 m** | **38 (13 of 25)** | 0 | 0 | 0 | 0 | 1108.8 s |

The brief expected this ("more separation violations ... than w31: that is the twin now agreeing
with the organisers' simulator", where two drones of W2.1 came within 9.3 m). The old planner is not tuned to hide it;
the conveyor's structural separation (Part 2) is the fix. Separation is worst at `R_COMM` 100, where
the cruise cap is `v_max` (10 m/s) and the avoidance acts 0.55 s late. Finds, connectivity, reports
within 10 s and appearance → detection per profile: `compare_w31_metrics.md` (for example, baseline
at `R_COMM` 100: 9.0 ± 1.2 finds against 10.0 ± 0.0, connectivity 43.4 ± 9.7 % against 44.7 ± 5.2 %).

