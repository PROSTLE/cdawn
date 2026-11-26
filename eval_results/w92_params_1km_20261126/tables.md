## Step 2: start values (twin)

| R_COMM / R_SAFE / T_MAX min / fleet | seed | console New run (S32 flag), design wall | line the GCS flies | sites found | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | fence margin (m) | hard-constraint events | all home at 2400 s | wall (min) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 / 15 / 20 / 24 | 1 | accepted, fleet 24 (343.4 s) | pivot ±83.8°, 1+11 slots, needs 16, 75.2% | 10/10 | 4 | 0.823 | 12.0 | 1172.0 | 26.34 | 13 | False | 9.4 |
| 100 / 15 / 20 / 24 | 2 | accepted, fleet 24 (343.9 s) | pivot ±83.8°, 1+11 slots, needs 16, 75.2% | 9/10 | 7 | 0.823 | 12.0 | 1172.0 | 27.79 | 13 | False | 9.4 |
| 100 / 20 / 20 / 24 | 1 | accepted, fleet 24 (5 s) | pivot ±82.7°, 1+10 slots, needs 14, 68.7% | 10/10 | 7 | 0.793 | 23.55 | 1174.4 | 24.93 | 0 | False | 7.5 |
| 100 / 20 / 20 / 24 | 2 | accepted, fleet 24 (5 s) | pivot ±82.7°, 1+10 slots, needs 14, 68.7% | 10/10 | 8 | 0.793 | 23.27 | 1174.4 | 25.58 | 0 | False | 7.5 |
| 100 / 25 / 20 / 24 | 1 | accepted, fleet 24 (421.8 s) | pivot ±83.8°, 1+10 slots, needs 14, 67.9% | 9/10 | 6 | 0.785 | 30.0 | 1176.8 | 24.55 | 0 | False | 13.0 |
| 100 / 25 / 20 / 24 | 2 | accepted, fleet 24 (422.9 s) | pivot ±83.8°, 1+10 slots, needs 14, 67.9% | 10/10 | 8 | 0.785 | 30.0 | 1177.2 | 27.77 | 0 | False | 13.0 |
| 30 / 20 / 20 / 24 | 1 | FLAG: fleet 24 cannot fly the conveyor line at R_COMM 30 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: gate relay cannot stand R_SAFE + buffer clear of the pads within the radio spacing) (313.1 s) | none: `Simulation()` raises ValueError, no flight | — | — | — | — | — | — | — | — | — |
| 30 / 20 / 20 / 24 | 2 | FLAG: fleet 24 cannot fly the conveyor line at R_COMM 30 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: gate relay cannot stand R_SAFE + buffer clear of the pads within the radio spacing) (312.8 s) | none: `Simulation()` raises ValueError, no flight | — | — | — | — | — | — | — | — | — |
| 40 / 20 / 20 / 24 | 1 | FLAG: fleet 24 cannot fly the conveyor line at R_COMM 40 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: two drones come within 17.6 m, below R_SAFE + buffer) (488 s) | none: `Simulation()` raises ValueError, no flight | — | — | — | — | — | — | — | — | — |
| 40 / 20 / 20 / 24 | 2 | FLAG: fleet 24 cannot fly the conveyor line at R_COMM 40 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: two drones come within 17.6 m, below R_SAFE + buffer) (490.9 s) | none: `Simulation()` raises ValueError, no flight | — | — | — | — | — | — | — | — | — |
| 50 / 15 / 20 / 24 | 1 | accepted, fleet 24 (379.4 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 9/10 | 5 | 0.813 | 20.0 | 1171.8 | 27.45 | 0 | False | 9.6 |
| 50 / 15 / 20 / 24 | 2 | accepted, fleet 24 (382.4 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 10/10 | 4 | 0.814 | 20.0 | 1172.0 | 27.89 | 0 | False | 9.7 |
| 50 / 20 / 10 / 24 | 1 | accepted, fleet 24 (333.5 s) | pivot ±78.8°, 1+6 slots, needs 11, 11.5% | 5/10 | 1 | 0.734 | 25.0 | 574.4 | 27.76 | 0 | False | 9.1 |
| 50 / 20 / 10 / 24 | 2 | accepted, fleet 24 (330.5 s) | pivot ±78.8°, 1+6 slots, needs 11, 11.5% | 2/10 | 1 | 0.734 | 25.0 | 574.4 | 27.79 | 0 | False | 9.0 |
| 50 / 20 / 15 / 24 | 1 | accepted, fleet 24 (390.2 s) | pivot ±78.8°, 1+10 slots, needs 15, 32.8% | 8/10 | 4 | 0.755 | 24.73 | 874.4 | 25.84 | 0 | False | 10.0 |
| 50 / 20 / 15 / 24 | 2 | accepted, fleet 24 (388.1 s) | pivot ±78.8°, 1+10 slots, needs 15, 32.8% | 8/10 | 2 | 0.755 | 24.81 | 874.4 | 27.76 | 0 | False | 10.0 |
| 50 / 20 / 20 / 12 | 1 | accepted, fleet 12 (680.3 s) | pivot ±78.8°, 1+8 slots, needs 12, 20.9% | 3/10 | 3 | 0.956 | 25.01 | 1174.4 | 28.36 | 0 | False | 13.3 |
| 50 / 20 / 20 / 12 | 2 | accepted, fleet 12 (678.3 s) | pivot ±78.8°, 1+8 slots, needs 12, 20.9% | 2/10 | 2 | 0.956 | 25.01 | 1174.6 | 28.36 | 0 | False | 13.3 |
| 50 / 20 / 20 / 18 | 1 | accepted, fleet 18 (758.9 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 5/10 | 1 | 0.611 | 25.0 | 1174.4 | 28.36 | 0 | False | 14.1 |
| 50 / 20 / 20 / 18 | 2 | accepted, fleet 18 (756.7 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 3/10 | 2 | 0.611 | 25.01 | 1174.4 | 27.79 | 0 | False | 14.1 |
| 50 / 20 / 20 / 24 | 1 | accepted, fleet 24 (33.9 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 8/10 | 5 | 0.827 | 25.0 | 1174.2 | 27.37 | 0 | False | 4.1 |
| 50 / 20 / 20 / 24 | 2 | accepted, fleet 24 (31.4 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 10/10 | 3 | 0.827 | 25.0 | 1174.2 | 27.88 | 0 | False | 4.0 |
| 50 / 25 / 20 / 24 | 1 | accepted, fleet 24 (636.5 s) | pivot ±47.3°, 1+15 slots, needs 21, 44.4% | 3/10 | 3 | 0.897 | 30.01 | 1176.8 | 33.2 | 0 | False | 13.8 |
| 50 / 25 / 20 / 24 | 2 | accepted, fleet 24 (632.7 s) | pivot ±47.3°, 1+15 slots, needs 21, 44.4% | 6/10 | 6 | 0.897 | 30.0 | 1177.0 | 33.2 | 0 | False | 13.8 |
| 75 / 20 / 20 / 24 | 1 | accepted, fleet 24 (496.7 s) | pivot ±48.7°, 1+15 slots, needs 21, 72.4% | 6/10 | 5 | 0.900 | 24.3 | 1174.4 | 27.76 | 0 | False | 11.8 |
| 75 / 20 / 20 / 24 | 2 | accepted, fleet 24 (494 s) | pivot ±48.7°, 1+15 slots, needs 21, 72.4% | 10/10 | 10 | 0.900 | 24.45 | 1174.4 | 27.89 | 0 | False | 11.7 |

## Step 3: live changes (twin)

| change (seed 1) | applied at (s), value in force | console slider offers it | reactions logged (GCS, drones) | closest pair per phase vs R_SAFE (m) | sites found | inside 10 s | route to the mast | longest sortie (s) | hard-constraint events | all home |
|---|---|---|---|---|---|---|---|---|---|---|
| rc100to50 (start R_COMM 100) | 300 s r_comm 50, 900 s r_comm 100 | r_comm 50: yes [10, 100], r_comm 100: yes [10, 100] | 300.2 s conveyor_change_kept {'why': 'no line fits'}; 900.2 s conveyor_change_kept {'why': 'still valid'} | from 0 s 22.3 vs 20, from 300 s 25.0 vs 20, from 900 s 25.01 vs 20 | 10/10 | 4 | 0.619 | 1174.4 | 0 | False |
| ber1e-3 (start R_COMM 50) | 600 s ber 0.001, 900 s ber 0 | ber 0.001: yes [0, 1], ber 0: yes [0, 1] | none | from 0 s 25.01 vs 20, from 600 s 25.02 vs 20, from 900 s 25.0 vs 20 | 8/10 | 5 | 0.827 | 1174.2 | 0 | False |
| loss20 (start R_COMM 50) | 600 s loss 0.2, 900 s loss 0 | loss 0.2: yes [0, 1], loss 0: yes [0, 1] | none | from 0 s 25.01 vs 20, from 600 s 25.02 vs 20, from 900 s 25.0 vs 20 | 8/10 | 5 | 0.827 | 1174.2 | 0 | False |
| rc50to100 (start R_COMM 50) | 300 s r_comm 100, 900 s r_comm 50 | r_comm 100: yes [10, 100], r_comm 50: yes [10, 100] | 300.2 s conveyor_change_kept {'why': 'still valid'}; 900.2 s conveyor_change_kept {'why': 'still valid'} | from 0 s 25.97 vs 20, from 300 s 25.01 vs 20, from 900 s 25.0 vs 20 | 8/10 | 5 | 0.838 | 1174.2 | 0 | False |
| rc50to30 (start R_COMM 50) | 300 s r_comm 30, 900 s r_comm 50 | r_comm 30: yes [10, 100], r_comm 50: yes [10, 100] | 300.2 s conveyor_change_kept {'why': 'no line fits'}; 900.2 s conveyor_change_kept {'why': 'still valid'} | from 0 s 25.97 vs 20, from 300 s 25.01 vs 20, from 900 s 25.0 vs 20 | 8/10 | 2 | 0.613 | 1174.2 | 0 | False |
| rs20to24 (start R_COMM 50) | 300 s r_safe 24, 900 s r_safe 20 | r_safe 24: yes [5, 24], r_safe 20: yes [5, 28] | 300.2 s conveyor_change_announced {'successor_t0': None, 'last_entry': 18}; 900.2 s conveyor_change_kept {'why': 'still valid'}; 24 drones logged `conveyor_change` | from 0 s 25.97 vs 20, from 300 s 25.01 vs 24, from 900 s 26.59 vs 20 | 9/10 | 2 | 0.379 | 1174.2 | 0 | False |
| tm20to10 (start R_COMM 50) | 300 s t_max_battery_min 10, 900 s t_max_battery_min 20 | t_max_battery_min 10: yes [10, 20], t_max_battery_min 20: yes [10, 20] | 300.2 s conveyor_tmax_gcs {'effect_step': 14, 'kind': 't_max_unwind'} | from 0 s 25.97 vs 20, from 300 s 25.01 vs 20, from 900 s 25.01 vs 20 | 1/10 | 1 | 0.723 | 574.4 | 0 | False |
