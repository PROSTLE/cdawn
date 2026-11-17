# Gate item 2 (brief B02, 07 D88): `cdawn.eval.conveyor_harness:clock_fleet`

Scenario `uavsim_forest_500`, `R_COMM` 75 m, 14 slots, period 74.4 s, fill period 23.5 s, minimum separation 25 m (`R_SAFE` + buffer), 352 runs, 17.6 min wall.

| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 22 / 22 | 22 / 22 | 25.01 | 0 |
| 30% | 110 / 110 | 22 / 22 | 25.01 | 0 |
| 60% | 110 / 110 | 22 / 22 | 25.01 | 0 |
| 100% | 110 / 110 | 22 / 22 | 25.01 | 0 |

Failed runs: 0.

Chain whole again after the disturbance (s; median over seeds, `never` if not within the run):

| case | 0% | 30% | 60% | 100% |
|---|---|---|---|---|
| fill | – | – | – | – |
| rotations | – | – | – | – |
| lost_slot_1 | 968 | 968 | 968 | 968 |
| lost_slot_2 | 893 | 893 | 893 | 893 |
| lost_slot_3 | 819 | 819 | 819 | 819 |
| lost_slot_4 | 744 | 744 | 744 | 744 |
| lost_slot_5 | 670 | 670 | 670 | 670 |
| lost_slot_6 | 596 | 596 | 596 | 596 |
| lost_slot_7 | 521 | 521 | 521 | 521 |
| lost_slot_8 | 447 | 447 | 447 | 447 |
| lost_slot_9 | 372 | 372 | 372 | 372 |
| lost_slot_10 | 298 | 298 | 298 | 298 |
| lost_slot_11 | 223 | 223 | 223 | 223 |
| lost_slot_12 | 149 | 149 | 149 | 149 |
| lost_slot_13 | 0 | 0 | 0 | 0 |
| lost_slot_14 | 0 | 0 | 0 | 0 |
| lost_during_step | 465 | 465 | 465 | 465 |
| two_lost_adjacent | 521 | 521 | 521 | 521 |
| two_lost_apart | never | never | never | never |
| radio_off | 0 | 0 | 0 | 0 |
| radio_off_on_pad | 0 | 0 | 0 | 0 |
| no_gcs_300s | never | never | never | never |

Longest sortie in any run: 1167 s (`T_MAX_BATTERY` 1200 s).
