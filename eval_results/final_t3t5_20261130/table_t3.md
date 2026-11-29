# T3: evaluator settings sweep (twin, 1 km, fleet 24, conveyor, baseline, 3500 s)

T3: 1 km, baseline profile, seeds 1-3, one evaluator value changed at a time from R_COMM 50 / R_SAFE 20 m /
T_MAX_BATTERY 20 min, plus R_SAFE 15, 25 and T_MAX 10 at R_COMM 100, T_MAX 8 at R_COMM 50 and R_COMM 40 with R_SAFE 35
(the start `tests/test_no_line_start.py` refuses: the hand-in code flies R_COMM 40 at R_SAFE 20 with the R_COMM 45 line,
B15-9, so this is the refusal case). The cells at the default R_SAFE and T_MAX for R_COMM
50 and 100 are T1's own records (`rec_1km/conveyor_baseline_r{50,100}_s{1,2,3}.json`: same harness, seeds and set-up).
A setting is "refused" when the twin logged `mission_not_possible` at the start (07 D238: no line flies; the GCS says so
in its log and launches nothing).

| R_COMM (m) | R_SAFE (m) | T_MAX (min) | flights | refused at start | sites found | inside 10 s | route to the mast | closest pair min (m) | min − R_SAFE (m) | longest sortie max (s) / T_MAX (s) | hard-constraint events | records |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 40 | 20 | 20 | 3 | 0 | 3.67 ± 0.58 | 2.33 ± 0.58 | 0.559 ± 0.002 | 25.01 | +5.01 | 1174.6 / 1200 | 0 | `rec_t3/conveyor_baseline_r40_s1_t3.json`, `rec_t3/conveyor_baseline_r40_s2_t3.json`, `rec_t3/conveyor_baseline_r40_s3_t3.json` |
| 40 | 35 | 20 | 3 | 3 (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: slot spacing would be below R_SAFE + buffer (radio range or footprint too small)) | 0.00 ± 0.00 | 0.00 ± 0.00 | — | — (none airborne together) | — | 0.0 / 1200 | 0 | `rec_t3/conveyor_baseline_r40_s1_t3_rs35.json`, `rec_t3/conveyor_baseline_r40_s2_t3_rs35.json`, `rec_t3/conveyor_baseline_r40_s3_t3_rs35.json` |
| 50 | 15 | 20 | 3 | 0 | 10.00 ± 0.00 | 4.67 ± 0.58 | 0.783 ± 0.000 | 20.00 | +5.00 | 1172.2 / 1200 | 0 | `rec_t3/conveyor_baseline_r50_s1_t3_rs15.json`, `rec_t3/conveyor_baseline_r50_s2_t3_rs15.json`, `rec_t3/conveyor_baseline_r50_s3_t3_rs15.json` |
| 50 | 20 | 8 | 3 | 0 | 1.67 ± 1.15 | 0.67 ± 0.58 | 0.754 ± 0.000 | 25.04 | +5.04 | 454.4 / 480 | 0 | `rec_t3/conveyor_baseline_r50_s1_t3_tm8.json`, `rec_t3/conveyor_baseline_r50_s2_t3_tm8.json`, `rec_t3/conveyor_baseline_r50_s3_t3_tm8.json` |
| 50 | 20 | 10 | 3 | 0 | 7.33 ± 1.53 | 1.00 ± 0.00 | 0.656 ± 0.000 | 25.00 | +5.00 | 574.4 / 600 | 0 | `rec_t3/conveyor_baseline_r50_s1_t3_tm10.json`, `rec_t3/conveyor_baseline_r50_s2_t3_tm10.json`, `rec_t3/conveyor_baseline_r50_s3_t3_tm10.json` |
| 50 | 20 | 20 | 3 | 0 | 10.00 ± 0.00 | 4.67 ± 0.58 | 0.782 ± 0.000 | 25.00 | +5.00 | 1174.6 / 1200 | 0 | `../final_20261129/rec_1km/conveyor_baseline_r50_s1.json`, `../final_20261129/rec_1km/conveyor_baseline_r50_s2.json`, `../final_20261129/rec_1km/conveyor_baseline_r50_s3.json` |
| 50 | 25 | 20 | 3 | 0 | 5.00 ± 1.73 | 5.00 ± 1.73 | 0.900 ± 0.000 | 30.00 | +5.00 | 1177.0 / 1200 | 0 | `rec_t3/conveyor_baseline_r50_s1_t3_rs25.json`, `rec_t3/conveyor_baseline_r50_s2_t3_rs25.json`, `rec_t3/conveyor_baseline_r50_s3_t3_rs25.json` |
| 75 | 20 | 20 | 3 | 0 | 10.00 ± 0.00 | 7.67 ± 2.52 | 0.915 ± 0.000 | 24.21 | +4.21 | 1174.4 / 1200 | 0 | `rec_t3/conveyor_baseline_r75_s1_t3.json`, `rec_t3/conveyor_baseline_r75_s2_t3.json`, `rec_t3/conveyor_baseline_r75_s3_t3.json` |
| 100 | 15 | 20 | 3 | 0 | 10.00 ± 0.00 | 6.00 ± 2.65 | 0.782 ± 0.000 | 20.02 | +5.02 | 1172.0 / 1200 | 0 | `rec_t3/conveyor_baseline_r100_s1_t3_rs15.json`, `rec_t3/conveyor_baseline_r100_s2_t3_rs15.json`, `rec_t3/conveyor_baseline_r100_s3_t3_rs15.json` |
| 100 | 20 | 10 | 3 | 0 | 9.67 ± 0.58 | 3.33 ± 1.15 | 0.664 ± 0.000 | 24.65 | +4.65 | 574.6 / 600 | 0 | `rec_t3/conveyor_baseline_r100_s1_t3_tm10.json`, `rec_t3/conveyor_baseline_r100_s2_t3_tm10.json`, `rec_t3/conveyor_baseline_r100_s3_t3_tm10.json` |
| 100 | 20 | 20 | 3 | 0 | 10.00 ± 0.00 | 6.33 ± 1.53 | 0.773 ± 0.000 | 23.48 | +3.48 | 1174.4 / 1200 | 0 | `../final_20261129/rec_1km/conveyor_baseline_r100_s1.json`, `../final_20261129/rec_1km/conveyor_baseline_r100_s2.json`, `../final_20261129/rec_1km/conveyor_baseline_r100_s3.json` |
| 100 | 25 | 20 | 3 | 0 | 10.00 ± 0.00 | 6.67 ± 1.53 | 0.764 ± 0.000 | 29.29 | +4.29 | 1177.2 / 1200 | 0 | `rec_t3/conveyor_baseline_r100_s1_t3_rs25.json`, `rec_t3/conveyor_baseline_r100_s2_t3_rs25.json`, `rec_t3/conveyor_baseline_r100_s3_t3_rs25.json` |
