| Run | Descent | Pass | Closest airborne pair (m) | Longest airborne (s) |
|---|---|---|---|---|
| run1 | capture (3.0 m) | True | 25.72 | 164.4 |
| run2 | capture (3.0 m) | True | 25.72 | 164.7 |
| run3 | stall (1.0 m) | True | 25.73 | 172.2 |
| run4 | capture (3.0 m) | True | 25.73 | 163.1 |
| run5_descent3 | capture at 3.0 m/s (trial) (3.0 m) | True | 25.73 | 143.5 |

| Run | Drone | Descent | Arrival → disarm (s) | Wait over pad (s) | Descent to hand-off (s) | Centring (s) | ArduCopter LAND (s) | Max wander in descent (m) | Pad error, telemetry (m) |
|---|---|---|---|---|---|---|---|---|---|
| run1 | 0 | capture | 36.25 | 0.0 | 31.0 | 0.25 | 5.0 | 10.304 | 0.01 |
| run1 | 1 | capture | 36.5 | 6.0 | 25.5 | 0.25 | 4.75 | 3.477 | 0.02 |
| run1 | 2 | capture | 35.0 | 5.5 | 23.75 | 0.25 | 5.5 | 2.307 | 0.01 |
| run1 | 3 | capture | 35.5 | 5.75 | 24.25 | 0.25 | 5.25 | 1.409 | 0.01 |
| run2 | 0 | capture | 34.25 | 0.0 | 28.75 | 0.25 | 5.25 | 9.859 | 0.01 |
| run2 | 1 | capture | 36.75 | 6.25 | 25.25 | 0.25 | 5.0 | 3.461 | 0.01 |
| run2 | 2 | capture | 35.5 | 6.0 | 24.0 | 0.25 | 5.25 | 1.036 | 0.03 |
| run2 | 3 | capture | 37.0 | 6.0 | 25.5 | 0.25 | 5.25 | 3.623 | 0.01 |
| run3 | 0 | stall | 38.0 | 0.0 | 33.0 | 0.25 | 4.75 | 10.319 | 0.01 |
| run3 | 1 | stall | 38.0 | 5.5 | 27.25 | 0.25 | 5.0 | 3.444 | 0.01 |
| run3 | 2 | stall | 37.25 | 5.75 | 26.0 | 0.25 | 5.25 | 2.214 | 0.01 |
| run3 | 3 | stall | 37.25 | 5.5 | 26.5 | 0.25 | 5.0 | 2.119 | 0.01 |
| run4 | 0 | capture | 34.25 | 0.0 | 29.0 | 0.25 | 5.0 | 9.423 | 0.01 |
| run4 | 1 | capture | 35.75 | 6.25 | 24.25 | 0.25 | 5.0 | 3.048 | 0.02 |
| run4 | 2 | capture | 35.75 | 6.25 | 24.0 | 0.25 | 5.25 | 1.029 | 0.01 |
| run4 | 3 | capture | 36.75 | 5.75 | 25.25 | 0.25 | 5.5 | 3.5 | 0.01 |
| run5_descent3 | 0 | capture at 3.0 m/s (trial) | 29.5 | 0.0 | 24.25 | 0.25 | 5.0 | 10.304 | 0.01 |
| run5_descent3 | 1 | capture at 3.0 m/s (trial) | 28.25 | 2.75 | 20.25 | 0.25 | 5.0 | 10.304 | 0.01 |
| run5_descent3 | 2 | capture at 3.0 m/s (trial) | 27.25 | 2.75 | 19.0 | 0.25 | 5.25 | 9.026 | 0.02 |
| run5_descent3 | 3 | capture at 3.0 m/s (trial) | 28.0 | 2.25 | 20.0 | 0.25 | 5.5 | 8.446 | 0.02 |

| Run | Previous → next | Previous take-off command → clear (s) | Launch → next launch (s) |
|---|---|---|---|
| run1 | 0 → 1 | 18.0 | 31.5 |
| run1 | 1 → 2 | 18.5 | 19.0 |
| run1 | 2 → 3 | 17.5 | 18.5 |
| run2 | 0 → 1 | 18.25 | 31.75 |
| run2 | 1 → 2 | 17.5 | 18.75 |
| run2 | 2 → 3 | 17.5 | 18.5 |
| run3 | 0 → 1 | 17.5 | 31.0 |
| run3 | 1 → 2 | 18.0 | 19.0 |
| run3 | 2 → 3 | 18.0 | 18.5 |
| run4 | 0 → 1 | 17.5 | 31.0 |
| run4 | 1 → 2 | 17.75 | 18.75 |
| run4 | 2 → 3 | 17.75 | 18.5 |
| run5_descent3 | 0 → 1 | 17.75 | 31.25 |
| run5_descent3 | 1 → 2 | 18.5 | 19.25 |
| run5_descent3 | 2 → 3 | 17.5 | 18.5 |

{
 "capture_arrival_to_disarm_s": {
  "n": 12,
  "min": 34.25,
  "max": 37.0,
  "mean": 35.77
 },
 "stall_arrival_to_disarm_s": {
  "n": 4,
  "min": 37.25,
  "max": 38.0,
  "mean": 37.62
 },
 "capture at 3.0 m/s (trial): arrival_to_disarm_s": {
  "n": 4,
  "min": 27.25,
  "max": 29.5,
  "mean": 28.25
 },
 "apron.landing_budget_s": 45,
 "apron.takeoff_cycle_s": 19
}
