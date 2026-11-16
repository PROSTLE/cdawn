# Gate item 2 (brief B02, 07 D88): `cdawn.eval.conveyor_harness:clock_fleet`

Scenario `uavsim_forest_500`, `R_COMM` 50 m, 16 slots, period 65.6 s, fill period 51.4 s, minimum separation 25 m (`R_SAFE` + buffer), 384 runs, 11.9 min wall.

| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 24 / 24 | 24 / 24 | 25.01 | 0 |
| 30% | 120 / 120 | 24 / 24 | 25.01 | 0 |
| 60% | 120 / 120 | 24 / 24 | 25.01 | 0 |
| 100% | 120 / 120 | 24 / 24 | 25.01 | 0 |

Failed runs: 0.

Chain whole again after the disturbance (s; median over seeds, `never` if not within the run):

| case | 0% | 30% | 60% | 100% |
|---|---|---|---|---|
| fill | – | – | – | – |
| rotations | – | – | – | – |
| lost_slot_1 | never | never | never | never |
| lost_slot_2 | never | never | never | never |
| lost_slot_3 | never | never | never | never |
| lost_slot_4 | never | never | never | never |
| lost_slot_5 | never | never | never | never |
| lost_slot_6 | never | never | never | never |
| lost_slot_7 | never | never | never | never |
| lost_slot_8 | never | never | never | never |
| lost_slot_9 | never | never | never | never |
| lost_slot_10 | never | never | never | never |
| lost_slot_11 | never | never | never | never |
| lost_slot_12 | never | never | never | never |
| lost_slot_13 | never | never | never | never |
| lost_slot_14 | never | never | never | never |
| lost_slot_15 | never | never | never | never |
| lost_slot_16 | never | never | never | never |
| lost_during_step | never | never | never | never |
| two_lost_adjacent | never | never | never | never |
| two_lost_apart | never | never | never | never |
| radio_off | never | never | never | never |
| radio_off_on_pad | never | never | never | never |
| no_gcs_300s | never | never | never | never |

Longest sortie in any run: 1158 s (`T_MAX_BATTERY` 1200 s).
