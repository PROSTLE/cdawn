Twin only. `uavsim_forest_1000`, fleet 24, conveyor, paired by seed. base = `fix_daca61f` (`/Users/aryankalra/Desktop/iitb/cdawn_fastrefill/eval_results/fast_refill_20261128/fix_daca61f`), fix = `fix_d0bfd16`.

| R_COMM | profile | seeds | sites found base -> fix | inside 10 s base -> fix | route to the mast base -> fix | closest pair (m) base / fix | longest sortie (s) base / fix | hard events base / fix |
|---|---|---|---|---|---|---|---|---|
| 50 | baseline | 10 | 9.80 -> 9.80 | 5.60 -> 5.60 | 0.7965 -> 0.7965 | 25.00 / 25.00 | 1174.6 / 1174.6 | 0 / 0 |
| 50 | fail1 | 30 | 9.80 -> 9.80 | 4.93 -> 4.93 | 0.7797 -> 0.7797 | 22.26 / 22.26 | 1174.6 / 1174.6 | 0 / 0 |
| 100 | baseline | 10 | 9.80 -> 9.80 | 6.60 -> 6.60 | 0.7997 -> 0.7997 | 23.81 / 23.81 | 1174.6 / 1174.6 | 0 / 0 |
| 100 | fail1 | 10 | 9.80 -> 9.80 | 6.60 -> 6.60 | 0.7927 -> 0.7927 | 23.81 / 23.81 | 1174.6 / 1174.6 | 0 / 0 |

**`fail1`: the loss and its 07 D121 recovery per seed, base -> fix** (s; never = not whole again before the line's end; refills ordered on the fix: t ordered, launch, on slot, cruise layer m)

| R_COMM | seed | loss (t, slot kind, phase) | recovery base | recovery fix | sites base -> fix | refills on the fix | verdict |
|---|---|---|---|---|---|---|---|
| 50 | 1 | 1011, search, station | 295.9 | 295.9 | 8 -> 8 | 1021, 1224, 1297, 45 | same |
| 50 | 2 | 1013, search, station | 221.9 | 221.9 | 10 -> 10 | 1023, 1224, 1286, 45 | same |
| 50 | 3 | 1047, search, station | 221.9 | 221.9 | 9 -> 9 | 1059, 1224, 1282, 45 | same |
| 50 | 4 | 672, search, station | 148 | 148 | 10 -> 10 | 683, 779, 862, 45 | same |
| 50 | 5 | 642, search, station | 148 | 148 | 10 -> 10 | 653, 779, 833, 45 | same |
| 50 | 6 | 507, None, excursion | 0 | 0 | 10 -> 10 | none | same |
| 50 | 7 | 629, search, station | 221.9 | 221.9 | 9 -> 9 | none | same |
| 50 | 8 | 946, None, excursion | 0 | 0 | 10 -> 10 | none | same |
| 50 | 9 | 887, search, station | 443.9 | 443.9 | 10 -> 10 | 1029, 1224, 1304, 45 | same |
| 50 | 10 | 967, search, station | 369.9 | 369.9 | 10 -> 10 | none | same |
| 50 | 11 | 729, None, excursion | 0 | 0 | 10 -> 10 | none | same |
| 50 | 12 | 748, search, station | 0 | 0 | 10 -> 10 | 759, 779, 867, 45 | same |
| 50 | 13 | 929, None, excursion | 0 | 0 | 10 -> 10 | none | same |
| 50 | 14 | 1002, search, station | 295.9 | 295.9 | 10 -> 10 | none | same |
| 50 | 15 | 764, search, station | 0 | 0 | 10 -> 10 | 775, 779, 843, 45 | same |
| 50 | 16 | 534, search, station | 221.9 | 221.9 | 10 -> 10 | 545, 684, 754, 45 | same |
| 50 | 17 | 908, link, station | 443.9 | 443.9 | 10 -> 10 | 919, 1299, 1366, 70 | same |
| 50 | 18 | 875, search, station | 369.9 | 369.9 | 10 -> 10 | none | same |
| 50 | 19 | 1031, link, station | 221.9 | 221.9 | 10 -> 10 | 1041, 1224, 1277, 45 | same |
| 50 | 20 | 945, search, station | 443.9 | 443.9 | 10 -> 10 | none | same |
| 50 | 21 | 786, search, station | 0 | 0 | 10 -> 10 | 797, 800, 850, 45 | same |
| 50 | 22 | 716, search, station | 74 | 74 | 10 -> 10 | 727, 779, 828, 45 | same |
| 50 | 23 | 603, None, home | 1257.7 | 1257.7 | 9 -> 9 | none | same |
| 50 | 24 | 876, link, station | 517.9 | 517.9 | 9 -> 9 | 887, 1301, 1374, 70 | same |
| 50 | 25 | 1038, search, station | 295.9 | 295.9 | 10 -> 10 | none | same |
| 50 | 26 | 674, search, station | 148 | 148 | 10 -> 10 | 685, 779, 852, 45 | same |
| 50 | 27 | 974, search, station | 221.9 | 221.9 | 10 -> 10 | none | same |
| 50 | 28 | 992, None, excursion | 0 | 0 | 10 -> 10 | none | same |
| 50 | 29 | 873, search, station | 369.9 | 369.9 | 10 -> 10 | none | same |
| 50 | 30 | 811, search, station | 295.9 | 295.9 | 10 -> 10 | none | same |
| 100 | 1 | 1011, search, station | 0 | 0 | 9 -> 9 | 1021, 1080, 1182, 45 | same |
| 100 | 2 | 1013, search, station | 0 | 0 | 10 -> 10 | 1023, 1080, 1157, 45 | same |
| 100 | 3 | 1047, search, station | 0 | 0 | 10 -> 10 | 1059, 1080, 1148, 45 | same |
| 100 | 4 | 672, search, station | 454.3 | 454.3 | 10 -> 10 | none | same |
| 100 | 5 | 642, None, excursion | 0 | 0 | 10 -> 10 | none | same |
| 100 | 6 | 507, None, excursion | 0 | 0 | 10 -> 10 | none | same |
| 100 | 7 | 629, search, station | 1453.6 | 1453.6 | 10 -> 10 | none | same |
| 100 | 8 | 946, None, excursion | 0 | 0 | 10 -> 10 | none | same |
| 100 | 9 | 887, search, station | 181.7 | 181.7 | 9 -> 9 | 899, 965, 1061, 45 | same |
| 100 | 10 | 967, search, station | 181.7 | 181.7 | 10 -> 10 | none | same |

Recovery: 0 shorter, 40 same, 0 longer.

**`baseline`: event-identical (every event but the code version, checkout paths and wall clock)**

identical 20 of 20

**Q dry runs and the loss cases (flight A's layout, `flights_1km_20261127/fly_twin_combo.py`, 2400 s), base -> fix**

| run | sites_found | in_deadline | inside_10s_by_2400 | connectivity | min_sep_m | longest_sortie_s | hard_constraint_events | outer_launches | conveyor_recovery_s | worse |
|---|---|---|---|---|---|---|---|---|---|---|
| q3_ab | 9 -> 9 | 6 -> 7 | 6 -> 7 | 0.6848 -> 0.7593 | 25.0 -> 25.0 | 1174.4 -> 1174.4 | 0 -> 0 | 13 -> 13 | [None, None] -> [726.8, 0.0] | no |
| q3_b | 9 -> 9 | 9 -> 9 | 9 -> 9 | 0.7863 -> 0.7863 | 25.0 -> 25.0 | 1174.4 -> 1174.4 | 0 -> 0 | 14 -> 14 | [0.0] -> [0.0] | no |
| e16_t900 | 10 -> 10 | 5 -> 5 | 5 -> 5 | 0.7463 -> 0.7463 | 25.0 -> 25.0 | 1174.6 -> 1174.6 | 0 -> 0 | 9 -> 9 | [443.9] -> [443.9] | no |
| q1_all | 10 -> 10 | 6 -> 6 | 6 -> 6 | 0.7643 -> 0.7643 | 25.0 -> 25.0 | 1174.6 -> 1174.6 | 0 -> 0 | 9 -> 9 | [] -> [] | no |
| q2_tmax | 6 -> 6 | 0 -> 0 | 0 -> 0 | 0.6019 -> 0.6019 | 24.73 -> 24.73 | 574.4 -> 574.4 | 0 -> 0 | 15 -> 15 | [] -> [] | no |
| q4_overlap | 9 -> 9 | 8 -> 8 | 8 -> 8 | 0.836 -> 0.836 | 18.97 -> 18.97 | 1172.0 -> 1172.0 | 0 -> 0 | 12 -> 12 | [] -> [] | no |
| q5_rise | 7 -> 7 | 5 -> 5 | 5 -> 5 | 0.8247 -> 0.8247 | 25.01 -> 25.01 | 1174.6 -> 1174.6 | 0 -> 0 | 10 -> 10 | [] -> [] | no |
| q6_rsafe25 | 5 -> 5 | 5 -> 5 | 5 -> 5 | 0.8987 -> 0.8987 | 30.01 -> 30.01 | 1177.2 -> 1177.2 | 0 -> 0 | 0 -> 0 | [] -> [] | no |

**Gate: PASS**
