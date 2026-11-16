# The twin against the organisers' simulator: calibration table (brief B02 1d)

The scored world, `uavsim_forest_500`, at code `1ff73b7` (2026-11-16). Every twin value is printed by
`tools/twin_calibration.py` (`calibration_fit.json`, `landing_check.json` in this folder). Every
`uavsim` value is a logged flight: W1.5 (decode), W1.2 (velocity), W2.1 (landing, hover). "Twin
before" is the twin before brief B02 (B02 Result §3, first session). The table supports the claim
that the twin captures the physics we are scored on `[S37]`. Where the twin still differs, the
difference is written down and not tuned away.

## Camera: decode rate per frame, plate wholly in view

Our detector on the organisers' frames, pooled over every marker, speed and offset at each height
(`eval_results/uavsim_w15_20261116/run1-3`; 03 C12, 07 D73).

| Height (m) | Plate (px) | `uavsim`: decoded / frames | pooled | per-row range | twin before | **twin now** |
|---|---|---|---|---|---|---|
| 15 | 41.1 | 902 / 970 | 0.930 | 0.547–1.000 | 0.967 | **0.938** |
| 18 | 34.2 | 523 / 568 | 0.921 | 0.898–0.950 | 0.967 | **0.921** |
| 20 | 30.8 | 1272 / 1528 | 0.832 | 0.588–0.992 | 0.967 | **0.813** |
| 25 | 24.7 | 101 / 1174 | 0.086 | 0.000–0.381 | 0.967 | **0** (cap) |
| 30 | 20.5 | 0 / 687 | 0 | 0 | 0.967 | **0** (cap) |
| 35 | 17.6 | 24 / 492 | 0.049 | 0.040–0.061 | 0.400 | **0** (cap) |

- **The twin reads nothing at 25 m and above** (Review finding 5). The real camera read 8.6 % of
  frames at 25 m and 4.9 % at 35 m. The fitted logistic would read 11.8 % at 25 m, more than was
  measured, so it is capped at the 25 m plate size (`sensors.rgb.decode_min_px` 24.7). Conservative:
  the twin never finds a plate the real camera would miss, and misses some it would find.
- Off-centre: in the organisers' frames marker 1 decodes 0.93 per frame 28 m off-centre at 20 m
  (W1.5 run 2). The twin sizes the plate by height, so off-centre equals centre (test
  `test_decode_depends_on_height_not_offset`). Before B02 it used slant range and read about 0 there.

## Airframe: response to a velocity command (ArduCopter GUIDED)

W1.2 (`eval_results/uavsim_w12_20261116/link.jsonl`, 172 ticks at 0.25 s), fitted as one record
(07 D78).

| Quantity | `uavsim` (measured) | twin before | **twin now** |
|---|---|---|---|
| Command dead time | the response starts 0.5–0.75 s after a new command in every leg (`eval_results/b02_review_20261116/deadtime_fit.txt`) | 0 | **0.55 s** (fit; flat from 0.50 to 0.60 s) |
| Lag and per-axis acceleration limit | — | none, 3.0 m/s² | **τ 0.065 s, 2.25 m/s²** |
| Sum of squares over the record (m²/s²) | — | — | **15.9** (best without a dead time: 37.5) |
| 0 → 5 m/s, time to 90 % | 2.25, 3.0, 3.0, 3.0 s (four legs) | under 1 s | **2.60 s** |
| Overshoot | 0.7–1.1 % | 0 | 0 (first order) |
| Cruise the agents allow at `R_COMM` 50, `R_SAFE` 20 (`horizon_speed`) | — | 9.49 m/s | **7.07 m/s** |

- **The vertical acceleration limit is not calibrated** (Review finding 4). It is `2 × a_max`:
  6.0 m/s² before B02, 3.76 m/s² after 07 D74, 4.5 m/s² now. Nothing has measured it. W1.2 flew
  level legs only.
- The dead time applies to all three axes in the twin (the command path is the same). Only the
  horizontal axes were measured.
- The agents plan their stop with the same model: `stopping_distance = v × delay + v²/2a + aτ²/2`.
  The twin's own integrator never stops later than that (test `test_agents_stop_where_the_twin_stops`).
  Head-on at the allowed cruise, both braking at `R_COMM`, they stop at least `R_SAFE` apart
  (test `test_head_on_at_horizon_speed_keeps_r_safe`). Twin-side checks only: separation is proven only
  in `uavsim` (CLAUDE.md §3.1).

## Landing: a lone lander from its hold point to the ground

W2.1, drone 0, both runs (`eval_results/uavsim_w21_20261116/`). The twin flies the measured hand-off
at the bottom (`vehicle.landing`: within 3.0 m of the pad and 1.5 m above it, centring 4.2 s, then
ArduCopter LAND 5.65 s; run 2 medians of 3.5–4.8 s and 5.2–6.2 s).

| Quantity | `uavsim` (measured) | twin before | **twin now, W2.1 agent** | twin now, today's agent |
|---|---|---|---|---|
| LANDING → on the ground | **57.2, 60.7 s** | 22–25 s | **47.0 s** (seeds 1–6) | 31.6 s |
| Hover over the pad before the hand-off: mean distance | 1.60, 1.55 m | — | **1.50 m** | 0.57 m |
| … rms distance | 1.80, 1.77 m | — | **1.66 m** | 0.87 m |
| … share of samples within the 1 m descent radius | 24 %, 31 % | — | **24 %** | 83 % |
| … time from first arrival to the hand-off (the stall) | 33.8, 33.0 s | — | **20.0 s** | 5.0 s |

- **Residual, not fixed (07 D78: one attempt).** The W2.1 agent's hover over the pad now has the
  measured shape: an oscillation of about the measured size (mean 1.50 against 1.55–1.60 m; 24 %
  inside 1 m against 24–31 %). But the twin's stall is 20 s against 33 s, so the landing is 47.0 s
  against 57.2–60.7 s: **10–14 s short**. The 1c gate (55–65 s) is missed. The time is steep in the
  dead time: 0.70 s would give 55.0 s (`landing_check.json`, `delay_sensitivity`), but the W1.2 fit
  does not support 0.70 s (sum of squares 18.36 against 15.95).
- **Today's agent no longer limit-cycles** (07 D79). Its approach is the inverse of the same stopping
  model, so it lands in 31.6–32.2 s at every dead time from 0 to 0.8 s. Not yet flown in `uavsim`.
- The apron procedure the conveyor will fly (07 D62) was measured by B03 in `uavsim`: 34.25–37.0 s
  from over the pad to disarm, a take-off every 17.5–18.5 s (`eval_results/uavsim_apron_20261116/`).
  Those, not the twin, set `apron.landing_budget_s` 45 and `apron.takeoff_cycle_s` 19.

## Not calibrated

- Vertical acceleration (above). Climb and descent rate limits (3.0 and 2.0 m/s, A).
- The real-time factor of `uavsim` with more than four drones (B03 step 1).
- Wind, position noise and the autopilot's estimator: W1.2 and W2.1 flew without wind, so the twin's wind
  disturbance is not calibrated, and nothing here compares position noise.
