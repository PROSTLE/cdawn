# T3: evaluator settings sweep on 747332d (twin, 1 km, fleet 24, conveyor, baseline, 3500 s)

Twin only (our simulator on the Mac, not `uavsim`). Code `747332d`, the hand-in with the climb-out and bridge fixes (07 D265, D266) (each record's `provenance.code_version`). 1 km, baseline profile, seeds 1-3, one evaluator value changed at a time from R_COMM 50 / R_SAFE 20 m / T_MAX_BATTERY 20 min, plus R_SAFE 15, 25 and T_MAX 10 at R_COMM 100, T_MAX 8 at R_COMM 50, and R_COMM 40 with R_SAFE 35 (the refusal case). Refused = the twin logged `mission_not_possible` at the start (07 D238). Mean ± std over the seeds unless a cell says min, max or a count. The default-setting rows (R_SAFE 20, T_MAX 20 at R_COMM 50 and 100) are 747332d's own final batch (`../climbout_fix_20261201/gate34_747332d/rec_1km/`).

| R_COMM (m) | R_SAFE (m) | T_MAX (min) | flights | refused at start | sites found | inside 10 s | route to the mast | closest pair min (m) | min − R_SAFE (m) | longest sortie max (s) / T_MAX (s) | hard-constraint events | drones outside the geofence (sum) | records |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 40 | 20 | 20 | 3 | 0 | 3.33 ± 1.15 | 2.00 ± 0.00 | 0.588 ± 0.002 | 25.00 | +5.00 | 1174.6 / 1200 | 0 | 0 | `rec_t3/conveyor_baseline_r40_s1_t3.json`, `rec_t3/conveyor_baseline_r40_s2_t3.json`, `rec_t3/conveyor_baseline_r40_s3_t3.json` |
| 40 | 35 | 20 | 3 | 3 (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: slot spacing would be below R_SAFE + buffer (radio range or footprint too small)) | 0.00 ± 0.00 | 0.00 ± 0.00 | — | — (none airborne together) | — | 0.0 / 1200 | 0 | 0 (fence verdicts 0 of 3) | `rec_t3/conveyor_baseline_r40_s1_t3_rs35.json`, `rec_t3/conveyor_baseline_r40_s2_t3_rs35.json`, `rec_t3/conveyor_baseline_r40_s3_t3_rs35.json` |
| 50 | 15 | 20 | 3 | 0 | 10.00 ± 0.00 | 4.67 ± 0.58 | 0.801 ± 0.000 | 19.18 | +4.18 | 1172.2 / 1200 | 0 | 0 | `rec_t3/conveyor_baseline_r50_s1_t3_rs15.json`, `rec_t3/conveyor_baseline_r50_s2_t3_rs15.json`, `rec_t3/conveyor_baseline_r50_s3_t3_rs15.json` |
| 50 | 20 | 8 | 3 | 0 | 1.67 ± 1.15 | 0.67 ± 0.58 | 0.814 ± 0.000 | 25.04 | +5.04 | 454.4 / 480 | 0 | 0 | `rec_t3/conveyor_baseline_r50_s1_t3_tm8.json`, `rec_t3/conveyor_baseline_r50_s2_t3_tm8.json`, `rec_t3/conveyor_baseline_r50_s3_t3_tm8.json` |
| 50 | 20 | 10 | 3 | 0 | 5.33 ± 1.15 | 1.00 ± 0.00 | 0.735 ± 0.000 | 25.00 | +5.00 | 574.4 / 600 | 0 | 0 | `rec_t3/conveyor_baseline_r50_s1_t3_tm10.json`, `rec_t3/conveyor_baseline_r50_s2_t3_tm10.json`, `rec_t3/conveyor_baseline_r50_s3_t3_tm10.json` |
| 50 | 20 | 20 | 3 | 0 | 10.00 ± 0.00 | 4.67 ± 0.58 | 0.830 ± 0.000 | 24.01 | +4.01 | 1174.8 / 1200 | 0 | 0 | `../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_baseline_r50_s1.json`, `../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_baseline_r50_s2.json`, `../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_baseline_r50_s3.json` |
| 50 | 25 | 20 | 3 | 0 | 5.00 ± 1.73 | 5.00 ± 1.73 | 0.895 ± 0.001 | 30.00 | +5.00 | 1177.0 / 1200 | 0 | 0 | `rec_t3/conveyor_baseline_r50_s1_t3_rs25.json`, `rec_t3/conveyor_baseline_r50_s2_t3_rs25.json`, `rec_t3/conveyor_baseline_r50_s3_t3_rs25.json` |
| 75 | 20 | 20 | 3 | 0 | 8.67 ± 1.15 | 7.67 ± 2.52 | 0.930 ± 0.000 | 24.21 | +4.21 | 1174.4 / 1200 | 0 | 0 | `rec_t3/conveyor_baseline_r75_s1_t3.json`, `rec_t3/conveyor_baseline_r75_s2_t3.json`, `rec_t3/conveyor_baseline_r75_s3_t3.json` |
| 100 | 15 | 20 | 3 | 0 | 10.00 ± 0.00 | 6.00 ± 1.00 | 0.778 ± 0.000 | 20.02 | +5.02 | 1172.0 / 1200 | 0 | 0 | `rec_t3/conveyor_baseline_r100_s1_t3_rs15.json`, `rec_t3/conveyor_baseline_r100_s2_t3_rs15.json`, `rec_t3/conveyor_baseline_r100_s3_t3_rs15.json` |
| 100 | 20 | 10 | 3 | 0 | 7.67 ± 0.58 | 3.33 ± 1.15 | 0.701 ± 0.000 | 25.24 | +5.24 | 574.6 / 600 | 0 | 0 | `rec_t3/conveyor_baseline_r100_s1_t3_tm10.json`, `rec_t3/conveyor_baseline_r100_s2_t3_tm10.json`, `rec_t3/conveyor_baseline_r100_s3_t3_tm10.json` |
| 100 | 20 | 20 | 3 | 0 | 10.00 ± 0.00 | 6.67 ± 0.58 | 0.784 ± 0.000 | 25.00 | +5.00 | 1174.4 / 1200 | 0 | 0 | `../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_baseline_r100_s1.json`, `../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_baseline_r100_s2.json`, `../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_baseline_r100_s3.json` |
| 100 | 25 | 20 | 3 | 0 | 10.00 ± 0.00 | 7.00 ± 1.73 | 0.800 ± 0.001 | 29.98 | +4.98 | 1177.2 / 1200 | 0 | 0 | `rec_t3/conveyor_baseline_r100_s1_t3_rs25.json`, `rec_t3/conveyor_baseline_r100_s2_t3_rs25.json`, `rec_t3/conveyor_baseline_r100_s3_t3_rs25.json` |

## Organisers' geofence, every pose (twin)

`fence_watch.py` (`eval_results/geofence_20261130/`) judged every drone's pose at every step against the organisers' geofence (03 S72: forest x, y in [-500, 500]; corridor x in [-600, -500] full width; apron x in [-630, -600], y in [-21, 21]), tolerance 0 m. One `fence_<tag>.json` per flight beside its record.

| R_COMM (m) | R_SAFE (m) | T_MAX (min) | flights | drones outside (sum) | drone-s outside (sum) | deepest (m) | closest pair min (m) |
|---|---|---|---|---|---|---|---|
| 40 | 20 | 20 | 3 | 0 | 0.0 | 0.00 | 25.00 |
| 50 | 15 | 20 | 3 | 0 | 0.0 | 0.00 | 19.18 |
| 50 | 20 | 8 | 3 | 0 | 0.0 | 0.00 | 25.04 |
| 50 | 20 | 10 | 3 | 0 | 0.0 | 0.00 | 25.00 |
| 50 | 20 | 20 | 3 | 0 | 0.0 | 0.00 | 24.01 |
| 50 | 25 | 20 | 3 | 0 | 0.0 | 0.00 | 30.00 |
| 75 | 20 | 20 | 3 | 0 | 0.0 | 0.00 | 24.21 |
| 100 | 15 | 20 | 3 | 0 | 0.0 | 0.00 | 20.02 |
| 100 | 20 | 10 | 3 | 0 | 0.0 | 0.00 | 25.24 |
| 100 | 20 | 20 | 3 | 0 | 0.0 | 0.00 | 25.00 |
| 100 | 25 | 20 | 3 | 0 | 0.0 | 0.00 | 29.98 |

All: 33 flights, 0 drones outside, 0.0 drone-s outside.

## Against the same cells on 35b0e74 (twin)

35b0e74 (the hand-in before the fixes): `../final_rerun_35b0e74_20261201/rec_t3/` and, for the default settings, `../final_91f_20261130/rec_1km/` (91f002d; same decisions with no emergency mark). Same seeds, settings, harness and fence_watch. Cells: 35b0e74 → 747332d.

| R_COMM | R_SAFE | T_MAX | refused | sites found | inside 10 s | route to the mast | closest pair min (m) | longest sortie max (s) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|---|
| 40 | 20 | 20 | 0 → 0 | 3.33 ± 1.15 → 3.33 ± 1.15 | 2.00 ± 0.00 → 2.00 ± 0.00 | 0.588 ± 0.002 → 0.588 ± 0.002 | 25.00 → 25.00 | 1174.6 → 1174.6 | 0 → 0 |
| 40 | 35 | 20 | 3 → 3 | 0.00 ± 0.00 → 0.00 ± 0.00 | 0.00 ± 0.00 → 0.00 ± 0.00 | — → — | — → — | 0.0 → 0.0 | 0 → 0 |
| 50 | 15 | 20 | 0 → 0 | 10.00 ± 0.00 → 10.00 ± 0.00 | 4.67 ± 0.58 → 4.67 ± 0.58 | 0.804 ± 0.000 → 0.801 ± 0.000 | 20.00 → 19.18 | 1172.2 → 1172.2 | 0 → 0 |
| 50 | 20 | 8 | 0 → 0 | 1.67 ± 1.15 → 1.67 ± 1.15 | 0.67 ± 0.58 → 0.67 ± 0.58 | 0.790 ± 0.000 → 0.814 ± 0.000 | 25.03 → 25.04 | 454.4 → 454.4 | 0 → 0 |
| 50 | 20 | 10 | 0 → 0 | 5.33 ± 1.15 → 5.33 ± 1.15 | 1.00 ± 0.00 → 1.00 ± 0.00 | 0.731 ± 0.000 → 0.735 ± 0.000 | 25.00 → 25.00 | 574.4 → 574.4 | 0 → 0 |
| 50 | 20 | 20 | 0 → 0 | 10.00 ± 0.00 → 10.00 ± 0.00 | 4.67 ± 0.58 → 4.67 ± 0.58 | 0.829 ± 0.000 → 0.830 ± 0.000 | 23.28 → 24.01 | 1174.8 → 1174.8 | 0 → 0 |
| 50 | 25 | 20 | 0 → 0 | 5.00 ± 1.73 → 5.00 ± 1.73 | 5.00 ± 1.73 → 5.00 ± 1.73 | 0.895 ± 0.001 → 0.895 ± 0.001 | 30.00 → 30.00 | 1177.0 → 1177.0 | 0 → 0 |
| 75 | 20 | 20 | 0 → 0 | 10.00 ± 0.00 → 8.67 ± 1.15 | 7.67 ± 2.52 → 7.67 ± 2.52 | 0.916 ± 0.000 → 0.930 ± 0.000 | 24.21 → 24.21 | 1174.4 → 1174.4 | 0 → 0 |
| 100 | 15 | 20 | 0 → 0 | 10.00 ± 0.00 → 10.00 ± 0.00 | 6.00 ± 1.73 → 6.00 ± 1.00 | 0.782 ± 0.000 → 0.778 ± 0.000 | 16.64 → 20.02 | 1172.0 → 1172.0 | 0 → 0 |
| 100 | 20 | 10 | 0 → 0 | 8.00 ± 0.00 → 7.67 ± 0.58 | 3.33 ± 1.15 → 3.33 ± 1.15 | 0.683 ± 0.000 → 0.701 ± 0.000 | 20.57 → 25.24 | 574.8 → 574.6 | 0 → 0 |
| 100 | 20 | 20 | 0 → 0 | 10.00 ± 0.00 → 10.00 ± 0.00 | 7.33 ± 1.53 → 6.67 ± 0.58 | 0.755 ± 0.000 → 0.784 ± 0.000 | 22.26 → 25.00 | 1174.4 → 1174.4 | 0 → 0 |
| 100 | 25 | 20 | 0 → 0 | 10.00 ± 0.00 → 10.00 ± 0.00 | 6.67 ± 1.15 → 7.00 ± 1.73 | 0.790 ± 0.000 → 0.800 ± 0.001 | 22.94 → 29.98 | 1177.2 → 1177.2 | 2 → 0 |
