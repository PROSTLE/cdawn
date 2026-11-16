# Gate item 2 (brief B02, 07 D88): `cdawn.eval.conveyor_harness:clock_fleet`

Scenario `uavsim_forest_500`, `R_COMM` 50 m, 16 slots, period 65.6 s, fill period 59.5 s, minimum separation 25 m (`R_SAFE` + buffer), 384 runs, 11.9 min wall.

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
| lost_slot_1 | 983 | 983 | 983 | 983 |
| lost_slot_2 | 918 | 918 | 918 | 918 |
| lost_slot_3 | 852 | 852 | 852 | 852 |
| lost_slot_4 | 787 | 787 | 787 | 787 |
| lost_slot_5 | 721 | 721 | 721 | 721 |
| lost_slot_6 | 656 | 656 | 656 | 656 |
| lost_slot_7 | 590 | 590 | 590 | 590 |
| lost_slot_8 | 524 | 524 | 524 | 524 |
| lost_slot_9 | 459 | 459 | 459 | 459 |
| lost_slot_10 | 393 | 393 | 393 | 393 |
| lost_slot_11 | 328 | 328 | 328 | 328 |
| lost_slot_12 | 262 | 262 | 262 | 262 |
| lost_slot_13 | 197 | 197 | 197 | 197 |
| lost_slot_14 | 131 | 131 | 131 | 131 |
| lost_slot_15 | 66 | 66 | 66 | 66 |
| lost_slot_16 | 0 | 0 | 0 | 0 |
| lost_during_step | 492 | 492 | 492 | 492 |
| two_lost_adjacent | 524 | 524 | 524 | 524 |
| two_lost_apart | never | never | never | never |
| radio_off | 0 | 0 | 0 | 0 |
| radio_off_on_pad | 0 | 0 | 0 | 0 |
| no_gcs_300s | never | never | never | never |

Longest sortie in any run: 1159 s (`T_MAX_BATTERY` 1200 s).
