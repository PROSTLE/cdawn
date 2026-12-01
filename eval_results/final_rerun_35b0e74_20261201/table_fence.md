# Organisers' geofence, every pose (twin, 35b0e74)

Twin only. `fence_watch.py` (`eval_results/geofence_20261130/`) judged every drone's pose at every step against the organisers' geofence (03 S72: forest x, y in [-500, 500]; corridor x in [-600, -500] full width; apron x in [-630, -600], y in [-21, 21]), tolerance 0 m. Closest pair is fence_watch's own 3-D minimum over the same poses. Hard-constraint events are the record's own (`metrics`).

| set | R_COMM | profile | flights | fence verdicts | drones outside (sum) | drone-s outside (sum) | deepest (m) | closest pair min (m) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|---|
| packet loss | 50 | `loss_20` | 10 | 10 | 0 | 0.0 | 0.00 | 22.34 | 0 |
| packet loss | 100 | `loss_20` | 10 | 10 | 0 | 0.0 | 0.00 | 22.70 | 0 |
| comms severity | 50 | `bercurve_1e-3` | 5 | 5 | 0 | 0.0 | 0.00 | 23.28 | 0 |
| comms severity | 50 | `bercurve_1e-2` | 5 | 5 | 0 | 0.0 | 0.00 | 22.15 | 0 |
| comms severity | 50 | `bercurve_1e-1` | 5 | 5 | 0 | 0.0 | 0.00 | inf | 0 |
| BER jump | 50 | `baseline` | 5 | 5 | 0 | 0.0 | 0.00 | 23.28 | 0 |
| BER jump | 50 | `berjump_1e-1` | 5 | 5 | 0 | 0.0 | 0.00 | 21.92 | 0 |
| BER jump | 50 | `berpulse_1e-1` | 5 | 5 | 0 | 0.0 | 0.00 | 21.92 | 0 |
| BER jump | 100 | `baseline` | 5 | 5 | 0 | 0.0 | 0.00 | 22.26 | 0 |
| BER jump | 100 | `berjump_1e-1` | 5 | 5 | 0 | 0.0 | 0.00 | 24.47 | 0 |
| kept logs | 100 | `baseline` | 1 | 1 | 0 | 0.0 | 0.00 | 22.66 | 0 |
| kept logs | 100 | `fail3` | 1 | 1 | 0 | 0.0 | 0.00 | 23.35 | 0 |
| kept logs | 100 | `combined` | 1 | 1 | 0 | 0.0 | 0.00 | 24.09 | 0 |

All: 63 flights, 63 fence verdicts, 0 drones outside, 0.0 drone-s outside, 0 hard-constraint events.
