# Gate item 2 (brief B02, 07 D88): `cdawn.eval.conveyor_harness:clock_fleet`

Scenario `uavsim_forest_500`, `R_COMM` 100 m, 14 slots, period 74.2 s, fill period 22.2 s, minimum separation 25 m (`R_SAFE` + buffer), 352 runs, 16.8 min wall.

| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |
|---|---|---|---|---|
| 0% | 22 / 22 | 22 / 22 | 25.00 | 0 |
| 30% | 110 / 110 | 22 / 22 | 25.00 | 0 |
| 60% | 110 / 110 | 22 / 22 | 25.00 | 0 |
| 100% | 110 / 110 | 22 / 22 | 25.00 | 0 |

Failed runs: 0.

Chain whole again after the disturbance (s; median over seeds, `never` if not within the run):

| case | 0% | 30% | 60% | 100% |
|---|---|---|---|---|
| fill | – | – | – | – |
| rotations | – | – | – | – |
| lost_slot_1 | 964 | 964 | 964 | 964 |
| lost_slot_2 | 890 | 890 | 890 | 890 |
| lost_slot_3 | 816 | 816 | 816 | 816 |
| lost_slot_4 | 742 | 742 | 742 | 742 |
| lost_slot_5 | 667 | 667 | 667 | 667 |
| lost_slot_6 | 593 | 593 | 593 | 593 |
| lost_slot_7 | 519 | 519 | 519 | 519 |
| lost_slot_8 | 445 | 445 | 445 | 445 |
| lost_slot_9 | 371 | 371 | 371 | 371 |
| lost_slot_10 | 297 | 297 | 297 | 297 |
| lost_slot_11 | 222 | 222 | 222 | 222 |
| lost_slot_12 | 148 | 148 | 148 | 148 |
| lost_slot_13 | 74 | 74 | 74 | 74 |
| lost_slot_14 | 0 | 0 | 0 | 0 |
| lost_during_step | 463 | 463 | 463 | 463 |
| two_lost_adjacent | 519 | 519 | 519 | 519 |
| two_lost_apart | never | never | never | never |
| radio_off | 0 | 0 | 0 | 0 |
| radio_off_on_pad | 0 | 0 | 0 | 0 |
| no_gcs_300s | never | never | never | never |

Longest sortie in any run: 1167 s (`T_MAX_BATTERY` 1200 s).
