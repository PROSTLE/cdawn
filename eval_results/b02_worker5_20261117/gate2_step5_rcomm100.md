# Gate item 2 (brief B02, 07 D88): `cdawn.eval.conveyor_harness:clock_fleet`

Scenario `uavsim_forest_500`, `R_COMM` 100 m, 13 slots, period 79.4 s, fill period 22.2 s, minimum separation 25 m (`R_SAFE` + buffer), 336 runs, 1.9 min wall.

| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 21 / 21 | 21 / 21 | 25.00 | 0 |
| 30% | 105 / 105 | 21 / 21 | 25.00 | 0 |
| 60% | 105 / 105 | 21 / 21 | 25.00 | 0 |
| 100% | 105 / 105 | 21 / 21 | 25.00 | 0 |

Failed runs: 0.

Chain whole again after the disturbance (s; median over seeds, `never` if not within the run):

| case | 0% | 30% | 60% | 100% |
|---|---|---|---|---|
| fill | – | – | – | – |
| rotations | – | – | – | – |
| lost_slot_1 | 952 | 952 | 952 | 952 |
| lost_slot_2 | 873 | 873 | 873 | 873 |
| lost_slot_3 | 794 | 794 | 794 | 794 |
| lost_slot_4 | 714 | 714 | 714 | 714 |
| lost_slot_5 | 635 | 635 | 635 | 635 |
| lost_slot_6 | 556 | 556 | 556 | 556 |
| lost_slot_7 | 476 | 476 | 476 | 476 |
| lost_slot_8 | 397 | 397 | 397 | 397 |
| lost_slot_9 | 317 | 317 | 317 | 317 |
| lost_slot_10 | 238 | 238 | 238 | 238 |
| lost_slot_11 | 159 | 159 | 159 | 159 |
| lost_slot_12 | 79 | 79 | 79 | 79 |
| lost_slot_13 | 0 | 0 | 0 | 0 |
| lost_during_step | 496 | 496 | 496 | 496 |
| two_lost_adjacent | 556 | 556 | 556 | 556 |
| two_lost_apart | never | never | never | never |
| radio_off | 0 | 0 | 0 | 0 |
| radio_off_on_pad | 0 | 0 | 0 | 0 |
| no_gcs_300s | never | never | never | never |

Longest sortie in any run: 1158 s (`T_MAX_BATTERY` 1200 s).
