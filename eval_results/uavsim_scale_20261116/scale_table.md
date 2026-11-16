| Fleet | Hold: sim s / wall s | Real-time factor, hold (all airborne) | Real-time factor, take-offs / landings | Wall hours for a 2400 s mission: at the hold factor / at the slowest phase | Gazebo server (cores) | SITL, all (cores) | Our tool (cores) | Machine busy | Frames per drone per sim s (min / mean) | Frames received / dropped / decoded | Closest airborne pair (m) | Longest airborne (s) | Landed in place |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 180.25 / 188.29 | **0.9573** | 0.566 / 0.644 | 0.7 / 1.18 | 2.37 | 0.22 | 0.16 | 0.132 | 9.04 / 9.52 | 6863 / 0 / 6863 | 28.72 | 345.4 | 0 |
| 8 | 180.0 / 268.61 | **0.6701** | 0.311 / 0.35 | 0.99 / 2.14 | 2.68 | 0.39 | 0.23 | 0.166 | 8.99 / 9.53 | 13718 / 0 / 13719 | 20.06 | 476.2 | 0 |
| 12 | 180.0 / 399.7 | **0.4503** | 0.208 / 0.226 | 1.48 / 3.21 | 2.69 | 0.46 | 0.32 | 0.18 | 9.02 / 9.43 | 20359 / 0 / 20360 | 25.0 | 588.7 | 0 |
| 16 | 180.12 / 567.78 | **0.3172** | 0.15 / 0.164 | 2.1 / 4.44 | 2.49 | 0.5 | 0.38 | 0.18 | 9.25 / 9.44 | 27208 / 0 / 27210 | 25.01 | 764.7 | 0 |

Real-time factor by number of drones on their pads (measured; simulated s / wall s over every
second spent with that many on pads, the rest airborne):

| Fleet | 0 on pads | 1 on pads | 2 on pads | 3 on pads | 4 on pads | 5 on pads | 6 on pads | 7 on pads | 8 on pads | 9 on pads | 10 on pads | 11 on pads | 12 on pads | 13 on pads | 14 on pads | 15 on pads | 16 on pads |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 0.952 (262 s) | 0.698 (58 s) | 0.535 (54 s) | 0.439 (52 s) | 0.377 (14 s) |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 | 0.667 (260 s) | 0.501 (63 s) | 0.415 (58 s) | 0.352 (58 s) | 0.305 (59 s) | 0.271 (58 s) | 0.243 (58 s) | 0.222 (56 s) | 0.206 (13 s) |  |  |  |  |  |  |  |  |
| 12 | 0.448 (265 s) | 0.369 (58 s) | 0.321 (59 s) | 0.281 (60 s) | 0.252 (61 s) | 0.227 (59 s) | 0.207 (60 s) | 0.191 (62 s) | 0.176 (61 s) | 0.164 (62 s) | 0.153 (63 s) | 0.144 (60 s) | 0.137 (14 s) |  |  |  |  |
| 16 | 0.316 (270 s) | 0.273 (65 s) | 0.246 (64 s) | 0.222 (65 s) | 0.204 (69 s) | 0.188 (69 s) | 0.174 (65 s) | 0.162 (68 s) | 0.152 (66 s) | 0.142 (65 s) | 0.134 (69 s) | 0.127 (70 s) | 0.120 (66 s) | 0.115 (68 s) | 0.109 (69 s) | 0.104 (67 s) | 0.101 (11 s) |

ESTIMATE (fit, not a measurement): wall s per simulated s = 0.116 + 0.187 x airborne + 0.615 x on pads; largest residual of the group means 0.187; 3255 intervals from 4 run(s)
  estimate: 16 airborne + 4 on pads -> factor 0.180; a 2400 s mission 3.71 wall h
  estimate: 18 airborne + 5 on pads -> factor 0.152; a 2400 s mission 4.37 wall h
