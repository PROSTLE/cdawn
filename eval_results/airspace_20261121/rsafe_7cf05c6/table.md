7cf05c6 + the fix (twin, macOS arm64, rsafe_rise.py --vary, R_SAFE set at 190 s; eval_results/b05_rsafe_20261121/analyse_rsafe.py fix):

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

7cf05c6 without the fix, R_COMM 100, R_SAFE 21 (analyse_rsafe.py base):

| seed | R_COMM | R_SAFE from 190 s | fleet | twin violations (pairs) | closest pair (whole flight) | time with a pair below | pair-seconds below | longest stretch | longest, one pair | first / last below | worst: distance, t, phases |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 100 | 21 | 19 | 1 | 18.23 | 2.0 s | 2.0 s | 2.0 s | 2.0 s | 254.2 / 256.0 | 18.23 m at 255.0 s: uav_6 station 20.4 m / uav_7 station 22.2 m |
| 2 | 100 | 21 | 19 | 0 | 24.32 | 0.0 s | 0.0 s | 0.0 s | 0 s | None / None | — |
| 3 | 100 | 21 | 19 | 1 | 20.54 | 0.8 s | 0.8 s | 0.8 s | 0.8 s | 254.4 / 255.0 | 20.54 m at 254.6 s: uav_6 station 19.7 m / uav_7 station 19.8 m |

R_COMM 100, R_SAFE 21, seed 1: pair-seconds below by phase pair {'station / station': 2.0}; by whether the pair was in the air at the change {'both in the line in the air': 1.9999999999999998}

R_COMM 100, R_SAFE 21, seed 3: pair-seconds below by phase pair {'station / station': 0.8}; by whether the pair was in the air at the change {'both in the line in the air': 0.8}

7cf05c6 + the fix, R_COMM 100, R_SAFE 25 (added check, not in the brief's gates; analyse_rsafe.py fix25):

| seed | R_COMM | R_SAFE from 190 s | fleet | twin violations (pairs) | closest pair (whole flight) | time with a pair below | pair-seconds below | longest stretch | longest, one pair | first / last below | worst: distance, t, phases |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 100 | 25 | 19 | 5 | 24.11 | 5.4 s | 5.4 s | 1.4 s | 1.4 s | 225.0 / 537.2 | 24.11 m at 462.6 s: uav_14 station 20.0 m / uav_15 wait 20.0 m |
| 2 | 100 | 25 | 19 | 1 | 24.32 | 1.0 s | 1.0 s | 1.0 s | 1.0 s | 202.6 / 203.4 | 24.77 m at 203.0 s: uav_7 station 20.0 m / uav_8 wait 20.0 m |
| 3 | 100 | 25 | 19 | 2 | 24.13 | 2.4 s | 2.4 s | 1.4 s | 1.4 s | 246.4 / 389.2 | 24.13 m at 247.0 s: uav_9 station 20.0 m / uav_10 wait 20.0 m |

R_COMM 100, R_SAFE 25, seed 1: pair-seconds below by phase pair {'station / wait': 3.4, 'station / takeoff': 2.0}; by whether the pair was in the air at the change {'a drone launched after the change': 5.4}

R_COMM 100, R_SAFE 25, seed 2: pair-seconds below by phase pair {'station / wait': 1.0}; by whether the pair was in the air at the change {'both in the line in the air': 1.0}

R_COMM 100, R_SAFE 25, seed 3: pair-seconds below by phase pair {'station / wait': 1.6, 'station / takeoff': 0.8}; by whether the pair was in the air at the change {'a drone launched after the change': 2.4}

7cf05c6 without the fix, R_COMM 100, R_SAFE 25 (analyse_rsafe.py base25; the same numbers as eval_results/b05_rsafe_20261121/table_vary.md on beaf146):

| seed | R_COMM | R_SAFE from 190 s | fleet | twin violations (pairs) | closest pair (whole flight) | time with a pair below | pair-seconds below | longest stretch | longest, one pair | first / last below | worst: distance, t, phases |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 100 | 25 | 19 | 5 | 24.43 | 3.6 s | 3.6 s | 0.8 s | 0.8 s | 225.0 / 536.8 | 24.53 m at 246.8 s: uav_9 station 20.0 m / uav_10 takeoff 20.0 m |
| 2 | 100 | 25 | 19 | 1 | 24.32 | 1.0 s | 1.0 s | 1.0 s | 1.0 s | 202.6 / 203.4 | 24.77 m at 203.0 s: uav_7 station 20.0 m / uav_8 wait 20.0 m |
| 3 | 100 | 25 | 19 | 2 | 24.49 | 2.0 s | 2.0 s | 1.0 s | 1.0 s | 246.4 / 389.2 | 24.49 m at 246.8 s: uav_9 station 20.0 m / uav_10 takeoff 20.0 m |

R_COMM 100, R_SAFE 25, seed 1: pair-seconds below by phase pair {'station / wait': 1.8, 'station / takeoff': 1.8}; by whether the pair was in the air at the change {'a drone launched after the change': 3.6}

R_COMM 100, R_SAFE 25, seed 2: pair-seconds below by phase pair {'station / wait': 1.0}; by whether the pair was in the air at the change {'both in the line in the air': 1.0}

R_COMM 100, R_SAFE 25, seed 3: pair-seconds below by phase pair {'station / wait': 1.2, 'station / takeoff': 0.8}; by whether the pair was in the air at the change {'a drone launched after the change': 2.0}

At R_SAFE 25 both break the live value, by the same number of pairs (5 / 1 / 2); with the fix the worst is 24.11 m (24.43 m without) and the time below 5.4 / 1.0 / 2.4 s (3.6 / 1.0 / 2.0 s). The fix's 24.11 m pair (seed 1, 462.6 s, uav_14 station / uav_15 wait) is the closest pair of the whole flight at R_SAFE 21, 22 and 23 as well: the line's own spacing of 25 m, which at R_SAFE 25 leaves no margin. Without the fix the drones' layers deconflicted at 30 m against that line (the mechanism that gave 18.23 m at 21 m) and here pushed it to 24.43 m. A rise to 25 m or more needs the unwind of eval_results/b05_rsafe_20261121/README.md §(iii).
