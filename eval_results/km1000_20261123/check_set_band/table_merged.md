| group | profile | `R_COMM` | seed | fleet | collisions / sep. viol. / fence / flat / overtime (tolerated) | closest pair (m) | connectivity | inside 10 s | found | D121 recovery per loss (slot) | driver: first full again (s) | all home (F10) | loss alarms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| check | `baseline` | 50 | 1 | 19 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 91.8 % | 10 of 10 | 10 | – | None | False | 1 |
| check | `baseline` | 75 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.02 | 95.8 % | 10 of 10 | 10 | – | None | True | 0 |
| check | `baseline` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.01 | 98.0 % | 10 of 10 | 10 | – | None | True | 0 |
| check | `ber_1e-4` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.01 | 98.0 % | 10 of 10 | 10 | – | None | True | 0 |
| check | `combined` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.01 | 97.1 % | 10 of 11 | 10 | 600 s uav_13 (link 4): never; 1200 s uav_0 (search 7): never | None | True | 2 |
| check | `endurance_drop` | 50 | 1 | 19 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 91.8 % | 6 of 10 | 10 | – | None | False | 1 |
| check | `endurance_drop` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 96.3 % | 9 of 10 | 10 | – | None | False | 0 |
| check | `fail1` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.01 | 98.2 % | 10 of 10 | 10 | 600 s uav_2 (home): never | 35.0 | True | 1 |
| check | `fail3` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.01 | 86.4 % | 10 of 10 | 10 | 600 s uav_2 (home): never; 600 s uav_3 (search 14): never; 600 s uav_4 (search 13): never | 109.0 | True | 3 |
| check | `gcs_outage` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.01 | 94.1 % | 9 of 10 | 10 | – | None | True | 3 |
| delayed | `baseline` | 50 | 1 | 19 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 91.8 % | 10 of 10 | 10 | – | None | False | 1 |
| delayed | `baseline` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.01 | 98.0 % | 10 of 10 | 10 | – | None | True | 0 |
| drops | `drop_rot1200` | 50 | 1 | 19 | 0 / 0 / 0 / 0 / 0 (5) | 23.38 | 91.2 % | 10 of 10 | 10 | – | None | False | 1 |
| drops | `drop_rot1200` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (5) | 25.02 | 96.1 % | 10 of 10 | 10 | – | None | False | 0 |
| drops | `drop_rot900` | 50 | 1 | 19 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 92.7 % | 9 of 10 | 10 | – | None | False | 1 |
| drops | `drop_rot900` | 100 | 1 | 18 | 0 / 0 / 0 / 0 / 0 (0) | 25.01 | 95.3 % | 10 of 10 | 10 | – | None | False | 0 |
| failtimes | `fail1_t900` | 50 | 1 | 19 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 80.0 % | 9 of 10 | 10 | 900 s uav_0 (link 3): 833.7 s | 883.0 | False | 2 |
gate item 2, R_COMM 50:
| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 23 / 23 | 23 / 23 | 25.00 | 0 |
| 30% | 115 / 115 | 23 / 23 | 25.00 | 0 |
| 60% | 115 / 115 | 23 / 23 | 25.00 | 0 |
| 100% | 115 / 115 | 23 / 23 | 25.00 | 0 |

Failed runs: 0.
gate item 2, R_COMM 75:
| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 22 / 22 | 22 / 22 | 25.01 | 0 |
| 30% | 110 / 110 | 22 / 22 | 25.01 | 0 |
| 60% | 110 / 110 | 22 / 22 | 25.01 | 0 |
| 100% | 110 / 110 | 22 / 22 | 25.01 | 0 |

Failed runs: 0.
gate item 2, R_COMM 100:
| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 22 / 22 | 22 / 22 | 25.00 | 0 |
| 30% | 110 / 110 | 22 / 22 | 25.00 | 0 |
| 60% | 110 / 110 | 22 / 22 | 25.00 | 0 |
| 100% | 110 / 110 | 22 / 22 | 25.00 | 0 |

Failed runs: 0.
