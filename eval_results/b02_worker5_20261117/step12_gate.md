# Steps 1 and 2 in the harness (brief B02 fifth session, 07 D111, D114)

Clock slots in metres (`cdawn/eval/conveyor_harness.py`), `uavsim_forest_500`. Pass: no tick below R_SAFE + buffer in force (for a geometry change: the old line held to the old value and to the new R_SAFE until the new line's first launch, the new line to the new value); no sortie over the limit in force except one launched before a drop whose plan overruns it, and none of those longer than its plan before the drop.

| `R_COMM` | case | loss | runs passed | closest pair (m) | slots after | pause steps | overrunning sorties (tolerated) | longest sortie (s) | new line: first launch / whole after the change (s) |
|---|---|---|---|---|---|---|---|---|---|
| 50 | tmax_drop_fill | 0 % | 1 / 1 | 25.01 | 10 | 0 | 0 | 811.2 |  |
| 50 | tmax_drop_fill | 30 % | 5 / 5 | 25.01 | 10 | 0 | 0 | 811.2 |  |
| 50 | tmax_drop_fill | 60 % | 5 / 5 | 25.01 | 10 | 0 | 0 | 811.2 |  |
| 50 | tmax_drop_fill | 100 % | 5 / 5 | 25.01 | 10 | 0 | 0 | 811.2 |  |
| 50 | tmax_drop_rotation | 0 % | 1 / 1 | 25.01 | 10 | 5 | 16 | 1158.4 |  |
| 50 | tmax_drop_rotation | 30 % | 5 / 5 | 25.01 | 10 | 5 | 16 | 1158.4 |  |
| 50 | tmax_drop_rotation | 60 % | 5 / 5 | 25.01 | 10 | 5 | 16 | 1158.4 |  |
| 50 | tmax_drop_rotation | 100 % | 5 / 5 | 25.01 | 10 | 5 | 16 | 1158.4 |  |
| 50 | rsafe_20_to_25 | 0 % | 1 / 1 | 25.02 | 0 | 0 | 0 | 1158.4 |  |
| 50 | rsafe_20_to_25 | 30 % | 5 / 5 | 25.02 | 0 | 0 | 0 | 1158.4 |  |
| 50 | rsafe_20_to_25 | 60 % | 5 / 5 | 25.02 | 0 | 0 | 0 | 1158.4 |  |
| 50 | rsafe_20_to_25 | 100 % | 5 / 5 | 25.02 | 0 | 0 | 0 | 1158.4 |  |
| 50 | end_rule | 0 % | 1 / 1 | 25.02 | 0 | 15 | 0 | 1158.4 |  |
| 50 | end_rule | 30 % | 5 / 5 | 25.02 | 0 | 15 | 0 | 1158.4 |  |
| 50 | end_rule | 60 % | 5 / 5 | 25.02 | 0 | 15 | 0 | 1158.4 |  |
| 50 | end_rule | 100 % | 5 / 5 | 25.02 | 0 | 15 | 0 | 1158.4 |  |
| 75 | tmax_drop_fill | 0 % | 1 / 1 | 25.02 | 9 | 0 | 0 | 789.4 |  |
| 75 | tmax_drop_fill | 30 % | 5 / 5 | 25.02 | 9 | 0 | 0 | 789.4 |  |
| 75 | tmax_drop_fill | 60 % | 5 / 5 | 25.02 | 9 | 0 | 0 | 789.4 |  |
| 75 | tmax_drop_fill | 100 % | 5 / 5 | 25.02 | 9 | 0 | 0 | 789.4 |  |
| 75 | tmax_drop_rotation | 0 % | 1 / 1 | 25.00 | 9 | 5 | 15 | 1158.4 |  |
| 75 | tmax_drop_rotation | 30 % | 5 / 5 | 25.00 | 9 | 5 | 15 | 1158.4 |  |
| 75 | tmax_drop_rotation | 60 % | 5 / 5 | 25.00 | 9 | 5 | 15 | 1158.4 |  |
| 75 | tmax_drop_rotation | 100 % | 5 / 5 | 25.00 | 9 | 5 | 15 | 1158.4 |  |
| 75 | rsafe_20_to_25 | 0 % | 1 / 1 | 25.00 | 13 | 0 | 0 | 1161.0 | 1230.1 / 1983.3 |
| 75 | rsafe_20_to_25 | 30 % | 5 / 5 | 25.00 | 13 | 0 | 0 | 1161.0 | 1230.1 / 1983.3 |
| 75 | rsafe_20_to_25 | 60 % | 5 / 5 | 25.00 | 13 | 0 | 0 | 1161.0 | 1230.1 / 1983.3 |
| 75 | rsafe_20_to_25 | 100 % | 5 / 5 | 25.00 | 13 | 0 | 0 | 1161.0 | 1230.1 / 1983.3 |
| 75 | end_rule | 0 % | 1 / 1 | 25.00 | 0 | 14 | 0 | 1158.4 |  |
| 75 | end_rule | 30 % | 5 / 5 | 25.00 | 0 | 14 | 0 | 1158.4 |  |
| 75 | end_rule | 60 % | 5 / 5 | 25.00 | 0 | 14 | 0 | 1158.4 |  |
| 75 | end_rule | 100 % | 5 / 5 | 25.00 | 0 | 14 | 0 | 1158.4 |  |
| 100 | tmax_drop_fill | 0 % | 1 / 1 | 25.00 | 9 | 0 | 0 | 841.0 |  |
| 100 | tmax_drop_fill | 30 % | 5 / 5 | 25.00 | 9 | 0 | 0 | 841.0 |  |
| 100 | tmax_drop_fill | 60 % | 5 / 5 | 25.00 | 9 | 0 | 0 | 841.0 |  |
| 100 | tmax_drop_fill | 100 % | 5 / 5 | 25.00 | 9 | 0 | 0 | 841.0 |  |
| 100 | tmax_drop_rotation | 0 % | 1 / 1 | 25.01 | 9 | 4 | 14 | 1158.4 |  |
| 100 | tmax_drop_rotation | 30 % | 5 / 5 | 25.01 | 9 | 4 | 14 | 1158.4 |  |
| 100 | tmax_drop_rotation | 60 % | 5 / 5 | 25.01 | 9 | 4 | 14 | 1158.4 |  |
| 100 | tmax_drop_rotation | 100 % | 5 / 5 | 25.01 | 9 | 4 | 14 | 1158.4 |  |
| 100 | rcomm_100_to_75 | 0 % | 1 / 1 | 25.04 | 14 | 0 | 0 | 1158.4 | 1227.4 / 1984.2 |
| 100 | rcomm_100_to_75 | 30 % | 5 / 5 | 25.04 | 14 | 0 | 0 | 1158.4 | 1227.4 / 1984.2 |
| 100 | rcomm_100_to_75 | 60 % | 5 / 5 | 25.04 | 14 | 0 | 0 | 1158.4 | 1227.4 / 1984.2 |
| 100 | rcomm_100_to_75 | 100 % | 5 / 5 | 25.04 | 14 | 0 | 0 | 1158.4 | 1227.4 / 1984.2 |
| 100 | rsafe_20_to_25 | 0 % | 1 / 1 | 26.00 | 13 | 0 | 0 | 1161.0 | 1227.4 / 2119.7 |
| 100 | rsafe_20_to_25 | 30 % | 5 / 5 | 26.00 | 13 | 0 | 0 | 1161.0 | 1227.4 / 2119.7 |
| 100 | rsafe_20_to_25 | 60 % | 5 / 5 | 26.00 | 13 | 0 | 0 | 1161.0 | 1227.4 / 2119.7 |
| 100 | rsafe_20_to_25 | 100 % | 5 / 5 | 26.00 | 13 | 0 | 0 | 1161.0 | 1227.4 / 2119.7 |
| 100 | end_rule | 0 % | 1 / 1 | 25.02 | 0 | 13 | 0 | 1158.4 |  |
| 100 | end_rule | 30 % | 5 / 5 | 25.02 | 0 | 13 | 0 | 1158.4 |  |
| 100 | end_rule | 60 % | 5 / 5 | 25.02 | 0 | 13 | 0 | 1158.4 |  |
| 100 | end_rule | 100 % | 5 / 5 | 25.02 | 0 | 13 | 0 | 1158.4 |  |

Runs: 208; failed: 0.
