Twin (`uavsim_forest_1000`, fleet 24), branch `rcomm-drop` against `main`, recomputed from each flight's events.jsonl + judge.jsonl. `w92`: `../w92_params_1km_20261126/fly_w92.py` (varied seeds); `combo`: `../flights_1km_20261127/fly_twin_combo.py` (flight A's layout, 2400 s).

| flight | reaction to the change: branch / main | sites found | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | hard-constraint events | hash branch / main | event-identical |
|---|---|---|---|---|---|---|---|---|---|
| combo twin_q1_all | none / none | 10 / 10 | 6 / 6 | 0.7643 / 0.7643 | 25.0 / 25.0 | 1174.6 / 1174.6 | 0 / 0 | a87fb7d69ce5 / a87fb7d69ce5 | yes |
| combo twin_q9_s1 | 300.2 announced, successor 1789.8 / 300.2 kept (no line fits) | 6 / 8 | 3 / 1 | 0.3851 / 0.1446 | 25.14 / 25.0 | 1174.4 / 1174.4 | 0 / 0 | 2b1d60289cbf / 6d3bf5bec5d5 | no |
| combo twin_q9_s2 | 300.2 announced, successor 1789.8 / 300.2 kept (no line fits) | 5 / 8 | 2 / 1 | 0.3851 / 0.1446 | 25.14 / 25.0 | 1174.4 / 1174.4 | 0 / 0 | 88adf8cf82e2 / c3e27b689c05 | no |
| combo twin_q9_s3 | 300.2 announced, successor 1789.8 / 300.2 kept (no line fits) | 6 / 8 | 3 / 1 | 0.3851 / 0.1446 | 25.14 / 25.0 | 1174.4 / 1174.4 | 0 / 0 | 7f7d8f4fcb4e / cd80118c9b95 | no |
| combo twin_r100_none | none / none | 9 / 9 | 9 / 9 | 0.7998 / 0.7998 | 25.0 / 25.0 | 1174.4 / 1174.4 | 0 / 0 | 9194566a0e1f / 9194566a0e1f | yes |
| w92 rc100_rs20_tm20_n24_baseline_s1 | none / none | 9 / 9 | 5 / 5 | 0.7997 / 0.7997 | 24.38 / 24.38 | 1174.4 / 1174.4 | 0 / 0 | e296b312772c / e296b312772c | yes |
| w92 rc100_rs20_tm20_n24_baseline_s1_drop50 | 300.2 announced, successor 1789.8 / 300.2 kept (no line fits) | 7 / 9 | 0 / 1 | 0.3875 / 0.1433 | 24.92 / 24.28 | 1174.2 / 1174.4 | 0 / 0 | 4bad452c6475 / 568909e31583 | no |
| w92 rc100_rs20_tm20_n24_baseline_s1_drop50back100 | 300.2 announced, successor 1789.8 / 300.2 kept (no line fits) | 7 / 9 | 0 / 4 | 0.4168 / 0.6084 | 24.92 / 24.28 | 1174.2 / 1174.4 | 0 / 0 | 4215a2839e80 / f33e1b81d69c | no |
| w92 rc100_rs20_tm20_n24_baseline_s2_drop50 | 300.2 announced, successor 1789.8 / 300.2 kept (no line fits) | 8 / 9 | 1 / 1 | 0.3875 / 0.1435 | 25.13 / 24.09 | 1174.4 / 1174.4 | 0 / 0 | a8aac7e79d85 / 8ecff52956ac | no |
| w92 rc100_rs20_tm20_n24_baseline_s3_drop50 | 300.2 announced, successor 1789.8 / 300.2 kept (no line fits) | 8 / 9 | 2 / 0 | 0.3869 / 0.1443 | 25.13 / 24.3 | 1174.2 / 1174.4 | 0 / 0 | a36616311624 / 3417f142f872 | no |
| w92 rc40_rs20_tm20_n24_baseline_s1 | 0.2 kept (no line fits) / 0.2 kept (no line fits) | 4 / 4 | 3 / 3 | 0.5270 / 0.5270 | 25.01 / 25.01 | 1174.4 / 1174.4 | 0 / 0 | 45fb822ce02c / 45fb822ce02c | yes |
| w92 rc50_rs20_tm20_n24_baseline_s1 | none / none | 10 / 10 | 5 / 5 | 0.7965 / 0.7965 | 25.0 / 25.0 | 1174.2 / 1174.2 | 0 / 0 | f4afb8b2a789 / f4afb8b2a789 | yes |
| w92 rc50_rs20_tm20_n24_baseline_s1_rsafe24 | 300.2 announced, successor None / 300.2 announced, successor None | 9 / 9 | 2 / 2 | 0.3509 / 0.3509 | 25.01 / 25.01 | 1174.2 / 1174.2 | 0 / 0 | 0a9a8ece1dec / 0a9a8ece1dec | yes |
| w92 rc50_rs20_tm20_n24_baseline_s1_tm10 | none / none | 7 / 7 | 1 / 1 | 0.6022 / 0.6022 | 25.01 / 25.01 | 574.4 / 574.4 | 0 / 0 | b3a62ea76732 / b3a62ea76732 | yes |
