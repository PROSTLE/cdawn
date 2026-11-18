# Gate item 2 (brief B02, 07 D88): `cdawn.eval.conveyor_harness:clock_fleet`

Scenario `uavsim_forest_500`, `R_COMM` 50 m, 15 slots, period 69.5 s, fill period 23.6 s, minimum separation 25 m (`R_SAFE` + buffer), 368 runs, 11.3 min wall.

| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 23 / 23 | 23 / 23 | 25.00 | 0 |
| 30% | 115 / 115 | 23 / 23 | 25.00 | 0 |
| 60% | 115 / 115 | 23 / 23 | 25.00 | 0 |
| 100% | 115 / 115 | 23 / 23 | 25.00 | 0 |

Failed runs: 0.

Chain whole again after the disturbance (s; median over seeds, `never` if not within the run):

| case | 0% | 30% | 60% | 100% |
|---|---|---|---|---|
| fill | – | – | – | – |
| rotations | – | – | – | – |
| lost_slot_1 | 973 | 973 | 973 | 973 |
| lost_slot_2 | 903 | 903 | 903 | 903 |
| lost_slot_3 | 834 | 834 | 834 | 834 |
| lost_slot_4 | 764 | 764 | 764 | 764 |
| lost_slot_5 | 695 | 695 | 695 | 695 |
| lost_slot_6 | 625 | 625 | 625 | 625 |
| lost_slot_7 | 556 | 556 | 556 | 556 |
| lost_slot_8 | 486 | 486 | 486 | 486 |
| lost_slot_9 | 417 | 417 | 417 | 417 |
| lost_slot_10 | 347 | 347 | 347 | 347 |
| lost_slot_11 | 278 | 278 | 278 | 278 |
| lost_slot_12 | 208 | 208 | 208 | 208 |
| lost_slot_13 | 139 | 139 | 139 | 139 |
| lost_slot_14 | 69 | 69 | 69 | 69 |
| lost_slot_15 | 0 | 0 | 0 | 0 |
| lost_during_step | 504 | 504 | 504 | 504 |
| two_lost_adjacent | 556 | 556 | 556 | 556 |
| two_lost_apart | never | never | never | never |
| radio_off | 0 | 0 | 0 | 0 |
| radio_off_on_pad | 0 | 0 | 0 | 0 |
| no_gcs_300s | never | never | never | never |

Longest sortie in any run: 1167 s (`T_MAX_BATTERY` 1200 s).
