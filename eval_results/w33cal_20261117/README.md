# W3.2b / brief B02 step 1c — landing models tried in the twin (2026-11-17)

`landing_attempts.json`, written by
`python tools/twin_calibration.py --landing-attempts eval_results/w33cal_20261117/landing_attempts.json`
(Windows 11 x86-64, `.venv`, Python 3.13.5, `OPENBLAS_NUM_THREADS=1`).

Target (brief B02 1c): a lone lander in the twin takes 55–65 s from LANDING to on the ground; the
two measured in the organisers' simulator took 57.2 and 60.7 s (`../uavsim_w21_20261116/`).

| Model | Lone landing in the twin (6 seeds) | Verdict |
|---|---|---|
| Calibrated airframe (1b) plus the measured hand-off (centre 4.2 s, LAND 5.65 s) | 32.4 s every seed | too short |
| + random hover wander fitted to the hover statistics (σ 1.5 m/s, τ 8 s) | 36.4–71.2 s, mean 55.0 | scatters; stall 23.3 s against 33.4 s measured |
| Hand-off, the W2.1 agent's own configuration (scenario from commit `3eceaf9`, matched by provenance hash) | 33.4 s every seed | the planning mismatch alone does not cause the measured oscillation |

None is adopted; no scenario enables `vehicle.landing` or `vehicle.hover_wander`. Analysis and
next steps: `docs/briefs/B02_calibrated_twin_and_conveyor_line.md`, Result §4–§5. The calibration
table and the baseline batch of step 1d are not in this folder yet.
