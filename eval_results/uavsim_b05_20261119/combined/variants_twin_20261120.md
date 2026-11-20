# The combined flight's twin dry runs on `9c1bffc` (B05, 07 D175)

Twin, macOS arm64, fleet 20, `R_COMM` 50, `T_MAX_BATTERY` 20 min, seed 1, the flight's `inject_combined.jsonl` (radio off for the link drone at 460 s, emergency at 630 s, radio on at 700 s, bit-error rate 1e-3 from 850 to 1000 s, the `T_MAX_BATTERY` drop) with the drop moved or changed as named. `variants.py` reads `twin_combined_<tag>.json` and the run's own events.

| tag | drop | hard-constraint events | closest pair (m) | longest sortie (s) | late turns | bridge recall: spare / GCS | land-outs (spots) | closest two land-outs (m) | connectivity | sites |
|---|---|---|---|---|---|---|---|---|---|---|
| `r9c` | 15 min at 1250 s (the flight's) | 0 | 25.0 | 1082.4 | 0 | t 1250.2: pad, descent 1253.0, clear True; agree | 4: uav_16 (-299, -175), uav_15 (-299, -150), uav_14 (-299, -125), uav_13 (-299, -100) | 25.0 | 0.8284 | 9 of 10 |
| `r9c1150` | 15 min at 1150 s | 0 | 25.0 | 990.8 | 0 | t 1150.2: pad, descent 1549.0, clear True; agree | 4: uav_14 (-299, 150), uav_13 (-299, -50), uav_12 (-299, 125), uav_11 (-299, 100) | 25.0 | 0.8038 | 9 of 10 |
| `r9c1200` | 15 min at 1200 s | 0 | 23.38 | 1054.2 | 0 | t 1200.2: pad, descent 1242.0, clear True; agree | 4: uav_15 (-299, 175), uav_14 (-299, 200), uav_13 (-299, -125), uav_12 (-299, -100) | 25.0 | 0.8136 | 9 of 10 |
| `r9c900` | 15 min at 900 s | 0 | 25.0 | 867.0 | 0 | t 900.2: spot (-299.0, -150.0), clear True; agree | 4: uav_14 (-299, -175), uav_11 (-299, -200), uav_19 (-299, -150), uav_9 (-299, -225) | 25.0 | 0.8062 | 9 of 10 |
| `r9c17` | 17 min at 1250 s | 0 | 25.0 | 1082.4 | 0 | t 1250.2: pad, descent 1253.0, clear True; agree | 3: uav_15 (-299, -150), uav_14 (-299, -125), uav_13 (-299, -100) | 25.0 | 0.8307 | 9 of 10 |
| `r9c17_1150` | 17 min at 1150 s | 0 | 25.0 | 990.8 | 0 | t 1150.2: pad, descent 1629.0, clear True; agree | 2: uav_13 (-299, 125), uav_11 (-299, 100) | 25.0 | 0.8129 | 9 of 10 |
| `r9cdrop` | 15 min at 1250 s, the drop alone | 0 | 25.0 | 1082.4 | 0 | none (no bridge) | 4: uav_16 (-299, -175), uav_15 (-299, -150), uav_14 (-299, -125), uav_13 (-299, -100) | 25.0 | 0.9493 | 9 of 10 |

Hard-constraint events: separation below `R_SAFE`, collisions, fence exits, flat batteries, overtime sorties (the json's counts). Every drone not landed out is home in each run (`fly_twin_combined.py`'s check; `all_home` is False only because of the land-outs).
