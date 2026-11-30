# Organisers' geofence, every pose (twin)

Twin only. `fence_watch.py` (eval_results/geofence_20261130/) judged every drone's pose at every step against the organisers' geofence (03 S72: forest x, y in [-500, 500]; corridor x in [-600, -500] full width; apron x in [-630, -600], y in [-21, 21]), tolerance 0 m. Closest pair is fence_watch's own 3-D minimum over the same poses.

| R_COMM | profile | flights | drones outside (sum) | drone-s outside (sum) | deepest (m) | closest pair min (m) |
|---|---|---|---|---|---|---|
| 50 | baseline | 10 | 0 | 0.0 | 0.00 | 22.91 |
| 50 | fail1 | 10 | 0 | 0.0 | 0.00 | 22.91 |
| 50 | fail2 | 10 | 0 | 0.0 | 0.00 | 22.91 |
| 50 | fail3 | 10 | 0 | 0.0 | 0.00 | 20.74 |
| 50 | gcs_outage | 10 | 0 | 0.0 | 0.00 | 22.91 |
| 50 | ber_1e-4 | 10 | 0 | 0.0 | 0.00 | 22.63 |
| 50 | emergency | 10 | 0 | 0.0 | 0.00 | 22.91 |
| 50 | combined | 10 | 0 | 0.0 | 0.00 | 22.91 |
| 100 | baseline | 10 | 0 | 0.0 | 0.00 | 22.26 |
| 100 | fail1 | 10 | 0 | 0.0 | 0.00 | 21.89 |
| 100 | fail2 | 10 | 0 | 0.0 | 0.00 | 21.89 |
| 100 | fail3 | 10 | 0 | 0.0 | 0.00 | 22.17 |
| 100 | gcs_outage | 10 | 0 | 0.0 | 0.00 | 22.66 |
| 100 | ber_1e-4 | 10 | 0 | 0.0 | 0.00 | 22.00 |
| 100 | emergency | 10 | 0 | 0.0 | 0.00 | 22.26 |
| 100 | combined | 10 | 0 | 0.0 | 0.00 | 22.17 |

All: 160 flights, 0 drones outside, 0.0 drone-s outside.
