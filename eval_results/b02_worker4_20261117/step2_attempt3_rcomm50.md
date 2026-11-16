# Gate item 2 (brief B02, 07 D88): `cdawn.eval.conveyor_harness:clock_fleet`

Scenario `uavsim_forest_500`, `R_COMM` 50 m, 16 slots, period 65.6 s, fill period 59.5 s, minimum separation 25 m (`R_SAFE` + buffer), 384 runs, 14.5 min wall.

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
| lost_slot_1 | 967 | 967 | 967 | 967 |
| lost_slot_2 | 901 | 901 | 901 | 901 |
| lost_slot_3 | 836 | 836 | 836 | 836 |
| lost_slot_4 | 770 | 770 | 770 | 770 |
| lost_slot_5 | 705 | 705 | 705 | 705 |
| lost_slot_6 | 639 | 639 | 639 | 639 |
| lost_slot_7 | 574 | 574 | 574 | 574 |
| lost_slot_8 | 508 | 508 | 508 | 508 |
| lost_slot_9 | 443 | 443 | 443 | 443 |
| lost_slot_10 | 377 | 377 | 377 | 377 |
| lost_slot_11 | 311 | 311 | 311 | 311 |
| lost_slot_12 | 246 | 246 | 246 | 246 |
| lost_slot_13 | 180 | 180 | 180 | 180 |
| lost_slot_14 | 115 | 115 | 115 | 115 |
| lost_slot_15 | 49 | 49 | 49 | 49 |
| lost_slot_16 | – | – | – | – |
| lost_during_step | 492 | 492 | 492 | 492 |
| two_lost_adjacent | 492 | 492 | 492 | 492 |
| two_lost_apart | never | never | never | never |
| radio_off | 0 | 0 | 0 | 0 |
| radio_off_on_pad | 0 | 0 | 0 | 0 |
| no_gcs_300s | never | never | never | never |

Longest sortie in any run: 1159 s (`T_MAX_BATTERY` 1200 s).
