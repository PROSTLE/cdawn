# Steps 1 and 2 in the harness (brief B02 fifth session, 07 D111, D114)

Clock slots in metres (`cdawn/eval/conveyor_harness.py`), `uavsim_forest_500`. Pass: no tick below R_SAFE + buffer in force (for a geometry change: the old line held to the old value and to the new R_SAFE until the new line's first launch, the new line to the new value); no sortie over the limit in force except one launched before a drop whose plan overruns it, and none of those longer than its plan before the drop.

| `R_COMM` | case | loss | runs passed | closest pair (m) | slots after | pause steps | overrunning sorties (tolerated) | longest sortie (s) | new line: first launch / whole after the change (s) |
|---|---|---|---|---|---|---|---|---|---|
| 50 | tmax_drop_fill | 0 % | 1 / 1 | 25.00 | 10 | 0 | 0 | 811.2 |  |
| 50 | tmax_drop_fill | 30 % | 5 / 5 | 25.00 | 10 | 0 | 0 | 811.2 |  |
| 50 | tmax_drop_fill | 60 % | 5 / 5 | 25.00 | 10 | 0 | 0 | 811.2 |  |
| 50 | tmax_drop_fill | 100 % | 5 / 5 | 25.00 | 10 | 0 | 0 | 811.2 |  |
| 50 | tmax_drop_rotation | 0 % | 1 / 1 | 25.01 | 0 | 15 | 0 | 857.2 |  |
| 50 | tmax_drop_rotation | 30 % | 5 / 5 | 25.01 | 0 | 15 | 0 | 857.2 |  |
| 50 | tmax_drop_rotation | 60 % | 5 / 5 | 25.01 | 0 | 15 | 0 | 857.2 |  |
| 50 | tmax_drop_rotation | 100 % | 5 / 5 | 25.01 | 0 | 15 | 0 | 858.4 |  |
| 50 | rsafe_20_to_25 | 0 % | 1 / 1 | 25.12 | 0 | 0 | 0 | 1158.4 |  |
| 50 | rsafe_20_to_25 | 30 % | 5 / 5 | 25.12 | 0 | 0 | 0 | 1158.4 |  |
| 50 | rsafe_20_to_25 | 60 % | 5 / 5 | 25.12 | 0 | 0 | 0 | 1158.4 |  |
| 50 | rsafe_20_to_25 | 100 % | 5 / 5 | 25.12 | 0 | 0 | 0 | 1158.4 |  |
| 50 | end_rule | 0 % | 1 / 1 | 25.01 | 0 | 15 | 0 | 1158.4 |  |
| 50 | end_rule | 30 % | 5 / 5 | 25.01 | 0 | 15 | 0 | 1158.4 |  |
| 50 | end_rule | 60 % | 5 / 5 | 25.01 | 0 | 15 | 0 | 1158.4 |  |
| 50 | end_rule | 100 % | 5 / 5 | 25.01 | 0 | 15 | 0 | 1158.4 |  |
| 75 | tmax_drop_fill | 0 % | 1 / 1 | 25.00 | 9 | 0 | 0 | 789.2 |  |
| 75 | tmax_drop_fill | 30 % | 5 / 5 | 25.00 | 9 | 0 | 0 | 789.2 |  |
| 75 | tmax_drop_fill | 60 % | 5 / 5 | 25.00 | 9 | 0 | 0 | 789.2 |  |
| 75 | tmax_drop_fill | 100 % | 5 / 5 | 25.00 | 9 | 0 | 0 | 789.2 |  |
| 75 | tmax_drop_rotation | 0 % | 1 / 1 | 25.16 | 0 | 14 | 0 | 824.8 |  |
| 75 | tmax_drop_rotation | 30 % | 5 / 5 | 25.16 | 0 | 14 | 0 | 824.8 |  |
| 75 | tmax_drop_rotation | 60 % | 5 / 5 | 25.16 | 0 | 14 | 0 | 824.8 |  |
| 75 | tmax_drop_rotation | 100 % | 5 / 5 | 25.01 | 0 | 14 | 0 | 858.4 |  |
| 75 | rsafe_20_to_25 | 0 % | 1 / 1 | 25.09 | 13 | 0 | 0 | 1161.0 | 1487.3 / 1764.8 |
| 75 | rsafe_20_to_25 | 30 % | 5 / 5 | 25.09 | 13 | 0 | 0 | 1161.0 | 1487.3 / 1764.8 |
| 75 | rsafe_20_to_25 | 60 % | 5 / 5 | 25.09 | 13 | 0 | 0 | 1161.0 | 1487.3 / 1764.8 |
| 75 | rsafe_20_to_25 | 100 % | 5 / 5 | 25.09 | 13 | 0 | 0 | 1161.0 | 1487.3 / 1863.9 |
| 75 | end_rule | 0 % | 1 / 1 | 25.00 | 0 | 14 | 0 | 1158.4 |  |
| 75 | end_rule | 30 % | 5 / 5 | 25.00 | 0 | 14 | 0 | 1158.4 |  |
| 75 | end_rule | 60 % | 5 / 5 | 25.00 | 0 | 14 | 0 | 1158.4 |  |
| 75 | end_rule | 100 % | 5 / 5 | 25.00 | 0 | 14 | 0 | 1158.4 |  |
| 100 | tmax_drop_fill | 0 % | 1 / 1 | 25.00 | 9 | 0 | 0 | 841.0 |  |
| 100 | tmax_drop_fill | 30 % | 5 / 5 | 25.00 | 9 | 0 | 0 | 841.0 |  |
| 100 | tmax_drop_fill | 60 % | 5 / 5 | 25.00 | 9 | 0 | 0 | 841.0 |  |
| 100 | tmax_drop_fill | 100 % | 5 / 5 | 25.00 | 9 | 0 | 0 | 841.0 |  |
| 100 | tmax_drop_rotation | 0 % | 1 / 1 | 25.00 | 0 | 13 | 0 | 785.0 |  |
| 100 | tmax_drop_rotation | 30 % | 5 / 5 | 25.00 | 0 | 13 | 0 | 785.0 |  |
| 100 | tmax_drop_rotation | 60 % | 5 / 5 | 25.00 | 0 | 13 | 0 | 785.0 |  |
| 100 | tmax_drop_rotation | 100 % | 5 / 5 | 25.00 | 0 | 13 | 0 | 858.4 |  |
| 100 | rcomm_100_to_75 | 0 % | 1 / 1 | 25.01 | 14 | 0 | 0 | 1158.4 | 1511.1 / 1787.9 |
| 100 | rcomm_100_to_75 | 30 % | 5 / 5 | 25.01 | 14 | 0 | 0 | 1158.4 | 1511.1 / 1787.9 |
| 100 | rcomm_100_to_75 | 60 % | 5 / 5 | 25.01 | 14 | 0 | 0 | 1158.4 | 1511.1 / 1787.9 |
| 100 | rcomm_100_to_75 | 100 % | 5 / 5 | 25.10 | 14 | 0 | 0 | 1158.4 | 1511.1 / 1898.7 |
| 100 | rsafe_20_to_25 | 0 % | 1 / 1 | 25.24 | 13 | 0 | 0 | 1161.0 | 1511.1 / 1768.9 |
| 100 | rsafe_20_to_25 | 30 % | 5 / 5 | 25.24 | 13 | 0 | 0 | 1161.0 | 1511.1 / 1768.9 |
| 100 | rsafe_20_to_25 | 60 % | 5 / 5 | 25.24 | 13 | 0 | 0 | 1161.0 | 1511.1 / 1768.9 |
| 100 | rsafe_20_to_25 | 100 % | 5 / 5 | 25.24 | 13 | 0 | 0 | 1161.0 | 1511.1 / 1887.8 |
| 100 | end_rule | 0 % | 1 / 1 | 25.03 | 0 | 13 | 0 | 1158.4 |  |
| 100 | end_rule | 30 % | 5 / 5 | 25.03 | 0 | 13 | 0 | 1158.4 |  |
| 100 | end_rule | 60 % | 5 / 5 | 25.03 | 0 | 13 | 0 | 1158.4 |  |
| 100 | end_rule | 100 % | 5 / 5 | 25.03 | 0 | 13 | 0 | 1158.4 |  |

Runs: 208; failed: 0.
