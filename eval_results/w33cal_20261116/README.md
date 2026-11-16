# B02 Part 1, second session: dead time, landing check, calibration table, baseline batch (2026-11-16)

Brief: `docs/briefs/B02_calibrated_twin_and_conveyor_line.md` ("Result, second session"). Windows 11
x86-64, `.venv` (Python 3.13). The first session's attempts are in `../w33cal_20261117/` (dated a day
ahead; their commits are from 2026-11-16).

| File | What it is | Made by |
|---|---|---|
| `calibration_fit.json` | Every fit the tool makes: 1a decode rows and cap, 1b one-record fit of dead time, lag and limit (with the profile over fixed dead times and the best fit without one), the per-leg 90 % statistic, 1c hand-off times | `python tools/twin_calibration.py --json eval_results/w33cal_20261116/calibration_fit.json` |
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
