84525cb + the fix (twin, macOS arm64, rsafe_rise.py --vary, R_SAFE set at 190 s):

| seed | R_COMM | R_SAFE from 190 s | fleet | twin violations (pairs) | closest pair (whole flight) | time with a pair below | pair-seconds below | longest stretch | longest, one pair | first / last below | worst: distance, t, phases |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 50 | 25 | 20 | 0 | 25.0 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 1 | 100 | 21 | 19 | 0 | 24.11 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 1 | 100 | 22 | 19 | 0 | 24.11 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 1 | 100 | 23 | 19 | 0 | 24.11 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 2 | 50 | 25 | 20 | 0 | 25.0 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 2 | 100 | 21 | 19 | 0 | 24.32 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 2 | 100 | 22 | 19 | 0 | 24.32 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 2 | 100 | 23 | 19 | 0 | 24.32 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 3 | 50 | 25 | 20 | 0 | 25.0 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 3 | 100 | 21 | 19 | 0 | 24.13 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 3 | 100 | 22 | 19 | 0 | 24.13 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 3 | 100 | 23 | 19 | 0 | 24.13 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |

84525cb without the fix, the seeds table_vary.md does not have:

| seed | R_COMM | R_SAFE from 190 s | fleet | twin violations (pairs) | closest pair (whole flight) | time with a pair below | pair-seconds below | longest stretch | longest, one pair | first / last below | worst: distance, t, phases |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 100 | 21 | 19 | 0 | 24.32 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 3 | 100 | 21 | 19 | 1 | 20.54 | 0.8 s | 0.8 s | 0.8 s | 0.8 s | 254.4 / 255.0 | 20.54 m at 254.6 s: uav_6 station 19.7 m / uav_7 station 19.8 m |

R_COMM 100, R_SAFE 21, seed 3: pair-seconds below by phase pair {'station / station': 0.8}; by whether the pair was in the air at the change {'both in the line in the air': 0.8}
