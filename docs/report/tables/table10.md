| Category | Performance metric | Baseline, twin | Under disturbance, twin | Baseline, uavsim b100 | Under disturbance, uavsim q3h |
|---|---|---|---|---|---|
| Mission | Completion rate (%) | 100 ± 0 | 100 ± 0 | 90 | 90 |
| Mission | Completion time: site appears → detected, mean (s) | 374 ± 109 | 388 ± 112 | 281 | 307 |
| Mission | Priority-weighted mission score (0 to 1) | 0.481 ± 0.062 | 0.456 ± 0.061 | 0.573 | 0.587 |
| Mission | Reports with image at the GCS within 10 s | 7.2 ± 0.8 | 6.5 ± 1.1 | 8 of 9 | 9 of 9 |
| Communication | Packet delivery ratio, detection reports (%) | 98.5 ± 2.4 | 95.9 ± 3.6 | 100.0 | 96.4 |
| Communication | Packet delivery ratio, all packets (%) | 98.0 ± 0.3 | 96.7 ± 1.4 | 96.2 | 96.4 |
| Communication | Latency, detection report, median (ms) | 218 ± 3 | 218 ± 4 | 19 | 19 |
| Communication | Latency, detection → image at the GCS, median (s) | 0.7 ± 0.1 | 4.9 ± 13.2 | 0.49 | 0.55 |
| Communication | Connectivity, relay-line drones on station (%) | n/a | n/a | 100.0 | 89.6 |
| Communication | Connectivity availability, all airborne drones (%) | 78.4 ± 0.0 | 71.7 ± 1.6 | 80.9 | 77.0 |
| Communication | Communication downtime, all drones (drone-s) | 10 037 ± 2 | 12 728 ± 658 | 7 759 | 9 011 |
| Autonomy | Relay reallocations (count; unplanned) | 32; 0 | 32; 2 | 32; 0 | 32; 1 |
| Autonomy | Recovery time: loss → every slot held again (s) | n/a | 504 ± 266 | n/a | 273 and 0 |
| Autonomy | Network reconfiguration efficiency (losses healed) | n/a | 1.00 (20 of 20) | n/a | 2 of 2 |
| Robustness | After 3 simultaneous losses: sites / reports within 10 s (% of baseline) | 100 / 100 | 100 / 85 | n/a | n/a |
| Safety | Collision count | 0 | 0 | 0 | 0 |
| Safety | Min. inter-UAV separation (m); R_SAFE 20 | 24.38 | 23.98 | 24.94 | 24.96 |
| Safety | Separation breaches / drones outside the geofence / flat batteries / sorties over T_MAX | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
