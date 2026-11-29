Twin only. `uavsim_forest_1000`, fleet 24, conveyor, seeds 1-10, paired by seed. main = `main_fdce808`, fix = `fix_daca61f`.

| R_COMM | profile | seeds | sites found main -> fix | inside 10 s main -> fix | route to the mast main -> fix | closest pair (m) main / fix | longest sortie (s) main / fix | hard events main / fix |
|---|---|---|---|---|---|---|---|---|
| 50 | baseline | 10 | 9.80 -> 9.80 | 5.60 -> 5.60 | 0.7965 -> 0.7965 | 25.00 / 25.00 | 1174.6 / 1174.6 | 0 / 0 |
| 50 | fail1 | 30 | 9.87 -> 9.80 | 4.73 -> 4.93 | 0.7570 -> 0.7797 | 22.26 / 22.26 | 1174.6 / 1174.6 | 0 / 0 |
| 100 | baseline | 10 | 9.80 -> 9.80 | 6.60 -> 6.60 | 0.7997 -> 0.7997 | 23.81 / 23.81 | 1174.6 / 1174.6 | 0 / 0 |
| 100 | fail1 | 10 | 9.80 -> 9.80 | 6.40 -> 6.60 | 0.7808 -> 0.7927 | 23.81 / 23.81 | 1174.6 / 1174.6 | 0 / 0 |

**`fail1`: the loss and its 07 D121 recovery per seed, main -> fix** (s; never = not whole again before the line's end; refills ordered on the fix)

| R_COMM | seed | loss (t, slot kind, phase) | recovery main | recovery fix | refill ordered (t, launch, on slot) | verdict |
|---|---|---|---|---|---|---|
| 50 | 1 | 1011, search, station | 591.9 | 295.9 | 1021, 1224, 1297 | shorter |
| 50 | 2 | 1013, search, station | 813.8 | 221.9 | 1023, 1224, 1286 | shorter |
| 50 | 3 | 1047, search, station | 813.8 | 221.9 | 1059, 1224, 1282 | shorter |
| 50 | 4 | 672, search, station | 369.9 | 148 | 683, 779, 862 | shorter |
| 50 | 5 | 642, search, station | 887.8 | 148 | 653, 779, 833 | shorter |
| 50 | 6 | 507, None, excursion | 0 | 0 | none | same |
| 50 | 7 | 629, search, station | 221.9 | 221.9 | none | same |
| 50 | 8 | 946, None, excursion | 0 | 0 | none | same |
| 50 | 9 | 887, search, station | 517.9 | 443.9 | 1029, 1224, 1304 | shorter |
| 50 | 10 | 967, search, station | 369.9 | 369.9 | none | same |
| 100 | 1 | 1011, search, station | 363.4 | 0 | 1021, 1080, 1182 | shorter |
| 100 | 2 | 1013, search, station | 636 | 0 | 1023, 1080, 1157 | shorter |
| 100 | 3 | 1047, search, station | 726.8 | 0 | 1059, 1080, 1148 | shorter |
| 100 | 4 | 672, search, station | 454.3 | 454.3 | none | same |
| 100 | 5 | 642, None, excursion | 0 | 0 | none | same |
| 100 | 6 | 507, None, excursion | 0 | 0 | none | same |
| 100 | 7 | 629, search, station | 1453.6 | 1453.6 | none | same |
| 100 | 8 | 946, None, excursion | 0 | 0 | none | same |
| 100 | 9 | 887, search, station | 545.1 | 181.7 | 899, 965, 1061 | shorter |
| 100 | 10 | 967, search, station | 181.7 | 181.7 | none | same |

Recovery: 10 shorter, 10 same, 0 longer.

**`baseline`: event-identical (every event but the code version, checkout paths and wall clock)**

identical 20 of 20

**Q dry runs and the loss cases (flight A's layout, `flights_1km_20261127/fly_twin_combo.py`, 2400 s), main -> fix**

| run | sites_found | in_deadline | inside_10s_by_2400 | connectivity | min_sep_m | longest_sortie_s | hard_constraint_events | outer_launches | conveyor_recovery_s | worse |
|---|---|---|---|---|---|---|---|---|---|---|
| q3_ab | 9 -> 9 | 6 -> 6 | 6 -> 6 | 0.6645 -> 0.6848 | 25.0 -> 25.0 | 1174.4 -> 1174.4 | 0 -> 0 | 14 -> 13 | [None, None] -> [None, None] | gate-link recovery not shorter |
| q3_b | 9 -> 9 | 6 -> 9 | 6 -> 9 | 0.6886 -> 0.7863 | 25.0 -> 25.0 | 1174.4 -> 1174.4 | 0 -> 0 | 15 -> 14 | [None] -> [0.0] | no |
| e16_t900 | 10 -> 10 | 5 -> 5 | 5 -> 5 | 0.7446 -> 0.7463 | 25.0 -> 25.0 | 1174.6 -> 1174.6 | 0 -> 0 | 9 -> 9 | [591.9] -> [443.9] | no |
| q1_all | 10 -> 10 | 6 -> 6 | 6 -> 6 | 0.7643 -> 0.7643 | 25.0 -> 25.0 | 1174.6 -> 1174.6 | 0 -> 0 | 9 -> 9 | [] -> [] | no |
| q2_tmax | 6 -> 6 | 0 -> 0 | 0 -> 0 | 0.6019 -> 0.6019 | 24.73 -> 24.73 | 574.4 -> 574.4 | 0 -> 0 | 15 -> 15 | [] -> [] | no |
| q4_overlap | 9 -> 9 | 8 -> 8 | 8 -> 8 | 0.836 -> 0.836 | 18.97 -> 18.97 | 1172.0 -> 1172.0 | 0 -> 0 | 12 -> 12 | [] -> [] | no |
| q5_rise | 7 -> 7 | 5 -> 5 | 5 -> 5 | 0.8247 -> 0.8247 | 25.01 -> 25.01 | 1174.6 -> 1174.6 | 0 -> 0 | 10 -> 10 | [] -> [] | no |
| q6_rsafe25 | 5 -> 5 | 5 -> 5 | 5 -> 5 | 0.8987 -> 0.8987 | 30.01 -> 30.01 | 1177.2 -> 1177.2 | 0 -> 0 | 0 -> 0 | [] -> [] | no |

**Gate: FAIL**: R50 fail1: sites 9.87 -> 9.80; R50 s7: recovery not shorter ([221.9]); R50 s10: recovery not shorter ([369.9]); R100 s4: recovery not shorter ([454.3]); R100 s7: recovery not shorter ([1453.6]); R100 s10: recovery not shorter ([181.7]); q3_ab: gate-link recovery not shorter
