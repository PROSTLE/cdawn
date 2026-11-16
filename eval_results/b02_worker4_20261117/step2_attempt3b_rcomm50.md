# Gate item 2 (brief B02, 07 D88): `cdawn.eval.conveyor_harness:clock_fleet`

Scenario `uavsim_forest_500`, `R_COMM` 50 m, 16 slots, period 65.6 s, fill period 59.5 s, minimum separation 25 m (`R_SAFE` + buffer), 384 runs, 14.6 min wall.

| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 24 / 24 | 24 / 24 | 25.04 | 0 |
| 30% | 120 / 120 | 24 / 24 | 25.04 | 0 |
| 60% | 120 / 120 | 24 / 24 | 25.04 | 0 |
| 100% | 120 / 120 | 24 / 24 | 25.04 | 0 |

Failed runs: 0.

Chain whole again after the disturbance (s; median over seeds, `never` if not within the run):

| case | 0% | 30% | 60% | 100% |
|---|---|---|---|---|
| fill | – | – | – | – |
| rotations | – | – | – | – |
| lost_slot_1 | – | – | – | – |
| lost_slot_2 | 934 | 934 | 934 | 934 |
| lost_slot_3 | 869 | 869 | 869 | 869 |
| lost_slot_4 | 803 | 803 | 803 | 803 |
| lost_slot_5 | 738 | 738 | 738 | 738 |
| lost_slot_6 | 672 | 672 | 672 | 672 |
| lost_slot_7 | 606 | 606 | 606 | 606 |
| lost_slot_8 | 541 | 541 | 541 | 541 |
| lost_slot_9 | 475 | 475 | 475 | 475 |
| lost_slot_10 | 410 | 410 | 410 | 410 |
| lost_slot_11 | 344 | 344 | 344 | 344 |
| lost_slot_12 | 279 | 279 | 279 | 279 |
| lost_slot_13 | 213 | 213 | 213 | 213 |
| lost_slot_14 | 148 | 148 | 148 | 148 |
| lost_slot_15 | 82 | 82 | 82 | 82 |
| lost_slot_16 | 16 | 16 | 16 | 16 |
| lost_during_step | 492 | 492 | 492 | 492 |
| two_lost_adjacent | 541 | 541 | 541 | 541 |
| two_lost_apart | never | never | never | never |
| radio_off | 0 | 0 | 0 | 0 |
| radio_off_on_pad | 0 | 0 | 0 | 0 |
| no_gcs_300s | never | never | never | never |

Longest sortie in any run: 1159 s (`T_MAX_BATTERY` 1200 s).
