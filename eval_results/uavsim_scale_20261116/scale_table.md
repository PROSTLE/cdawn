| Fleet | Hold: sim s / wall s | Real-time factor, hold (all airborne) | Real-time factor, take-offs / landings | Wall hours for a 2400 s mission: at the hold factor / at the slowest phase | Gazebo server (cores) | SITL, all (cores) | Our tool (cores) | Machine busy | Frames per drone per sim s (min / mean) | Frames received / dropped / decoded | Closest airborne pair (m) | Longest airborne (s) | Landed in place |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 180.25 / 188.29 | **0.9573** | 0.566 / 0.644 | 0.7 / 1.18 | 2.37 | 0.22 | 0.16 | 0.132 | 9.04 / 9.52 | 6863 / 0 / 6863 | 28.72 | 345.4 | 0 |
| 4 | 180.0 / 187.54 | **0.9598** | 0.557 / 0.639 | 0.69 / 1.2 | 2.35 | 0.22 | 0.17 | 0.129 | 9.1 / 9.47 | 6821 / 0 / 6821 | 29.84 | 335.2 | 0 |
| 8 | 180.0 / 268.61 | **0.6701** | 0.311 / 0.35 | 0.99 / 2.14 | 2.68 | 0.39 | 0.23 | 0.166 | 8.99 / 9.53 | 13718 / 0 / 13719 | 20.06 | 476.2 | 0 |
| 12 | 180.0 / 399.7 | **0.4503** | 0.208 / 0.226 | 1.48 / 3.21 | 2.69 | 0.46 | 0.32 | 0.18 | 9.02 / 9.43 | 20359 / 0 / 20360 | 25.0 | 588.7 | 0 |
| 16 | 180.12 / 567.78 | **0.3172** | 0.15 / 0.164 | 2.1 / 4.44 | 2.49 | 0.5 | 0.38 | 0.18 | 9.25 / 9.44 | 27208 / 0 / 27210 | 25.01 | 764.7 | 0 |
| 23 | 180.0 / 906.35 | **0.1986** | 0.092 / 0.107 | 3.36 / 7.25 | 2.26 | 0.55 | 0.37 | 0.183 | 9.46 / 9.58 | 39656 / 0 / 39656 | 24.99 | 1072.1 | 0 |

Real-time factor by number of drones on their pads (measured; simulated s / wall s over every
second spent with that many on pads, the rest airborne):

| Fleet | 0 on pads | 1 on pads | 2 on pads | 3 on pads | 4 on pads | 5 on pads | 6 on pads | 7 on pads | 8 on pads | 9 on pads | 10 on pads | 11 on pads | 12 on pads | 13 on pads | 14 on pads | 15 on pads | 16 on pads | 17 on pads | 18 on pads | 19 on pads | 20 on pads | 21 on pads | 22 on pads | 23 on pads |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 0.953 (517 s) | 0.698 (114 s) | 0.536 (111 s) | 0.440 (108 s) | 0.377 (28 s) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 | 0.667 (260 s) | 0.501 (63 s) | 0.415 (58 s) | 0.352 (58 s) | 0.305 (59 s) | 0.271 (58 s) | 0.243 (58 s) | 0.222 (56 s) | 0.206 (13 s) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 12 | 0.448 (265 s) | 0.369 (58 s) | 0.321 (59 s) | 0.281 (60 s) | 0.252 (61 s) | 0.227 (59 s) | 0.207 (60 s) | 0.191 (62 s) | 0.176 (61 s) | 0.164 (62 s) | 0.153 (63 s) | 0.144 (60 s) | 0.137 (14 s) |  |  |  |  |  |  |  |  |  |  |  |
| 16 | 0.316 (270 s) | 0.273 (65 s) | 0.246 (64 s) | 0.222 (65 s) | 0.204 (69 s) | 0.188 (69 s) | 0.174 (65 s) | 0.162 (68 s) | 0.152 (66 s) | 0.142 (65 s) | 0.134 (69 s) | 0.127 (70 s) | 0.120 (66 s) | 0.115 (68 s) | 0.109 (69 s) | 0.104 (67 s) | 0.101 (11 s) |  |  |  |  |  |  |  |
| 23 | 0.198 (276 s) | 0.180 (71 s) | 0.167 (71 s) | 0.156 (72 s) | 0.146 (72 s) | 0.138 (73 s) | 0.130 (73 s) | 0.123 (72 s) | 0.117 (70 s) | 0.111 (73 s) | 0.104 (73 s) | 0.098 (75 s) | 0.094 (70 s) | 0.090 (73 s) | 0.087 (70 s) | 0.084 (74 s) | 0.081 (71 s) | 0.079 (75 s) | 0.074 (72 s) | 0.067 (73 s) | 0.069 (73 s) | 0.071 (73 s) | 0.069 (73 s) | 0.068 (11 s) |

Command → first response (dead time, B02 review follow-up 4; measured, simulated s on each drone's
own clock, from the first setpoint of a new command to velocity 0.3 m/s toward it):

| Fleet | Commands | Median (s) | 90th percentile (s) | Max (s) | No response in 10 s | Median with ≥ 3/4 of the fleet airborne (s) |
|---|---|---|---|---|---|---|
| 4 | 16 | 0.75 | 1.0 | 1.0 | 0 | 0.75 |
| 23 | 92 | 0.75 | 1.0 | 2.0 | 0 | 0.75 |

ESTIMATE (fit, not a measurement): wall s per simulated s = -0.280 + 0.227 x airborne + 0.676 x on pads; largest residual of the group means 1.478; 5473 intervals from 6 run(s)
  estimate: 23 airborne + 0 on pads -> factor 0.202; a 2400 s mission 3.29 wall h
  estimate: 16 airborne + 4 on pads -> factor 0.165; a 2400 s mission 4.04 wall h
  estimate: 18 airborne + 5 on pads -> factor 0.139; a 2400 s mission 4.79 wall h
