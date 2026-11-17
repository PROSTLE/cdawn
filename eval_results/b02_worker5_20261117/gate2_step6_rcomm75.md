# Gate item 2 (brief B02, 07 D88): `cdawn.eval.conveyor_harness:clock_fleet`

Scenario `uavsim_forest_500`, `R_COMM` 75 m, 14 slots, period 73.8 s, fill period 23.5 s, minimum separation 25 m (`R_SAFE` + buffer), 352 runs, 2.4 min wall.

| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 22 / 22 | 22 / 22 | 25.08 | 0 |
| 30% | 110 / 110 | 22 / 22 | 25.08 | 0 |
| 60% | 110 / 110 | 22 / 22 | 25.08 | 0 |
| 100% | 110 / 110 | 22 / 22 | 25.08 | 0 |

Failed runs: 0.

Chain whole again after the disturbance (s; median over seeds, `never` if not within the run):

| case | 0% | 30% | 60% | 100% |
|---|---|---|---|---|
| fill | – | – | – | – |
| rotations | – | – | – | – |
| lost_slot_1 | 960 | 960 | 960 | 960 |
| lost_slot_2 | 886 | 886 | 886 | 886 |
| lost_slot_3 | 812 | 812 | 812 | 812 |
| lost_slot_4 | 738 | 738 | 738 | 738 |
| lost_slot_5 | 665 | 665 | 665 | 665 |
| lost_slot_6 | 591 | 591 | 591 | 591 |
| lost_slot_7 | 517 | 517 | 517 | 517 |
| lost_slot_8 | 443 | 443 | 443 | 443 |
| lost_slot_9 | 369 | 369 | 369 | 369 |
| lost_slot_10 | 295 | 295 | 295 | 295 |
| lost_slot_11 | 222 | 222 | 222 | 222 |
| lost_slot_12 | 148 | 148 | 148 | 148 |
| lost_slot_13 | 74 | 74 | 74 | 74 |
| lost_slot_14 | 0 | 0 | 0 | 0 |
| lost_during_step | 461 | 461 | 461 | 461 |
| two_lost_adjacent | 517 | 517 | 517 | 517 |
| two_lost_apart | never | never | never | never |
| radio_off | 0 | 0 | 0 | 0 |
| radio_off_on_pad | 0 | 0 | 0 | 0 |
| no_gcs_300s | never | never | never | never |

Longest sortie in any run: 1158 s (`T_MAX_BATTERY` 1200 s).
