# §10 results in the template's rows (twin, 1 km, fleet 24, code 91f002d)

Made by `docs/report/make_assets.py` from `eval_results/final_91f_20261130/rec_1km/` (seeds 1-10, mean ± std over seeds). **Twin only.** Baseline = `baseline` profile; under disturbance = `combined` (bit errors from 400 s, a relay switched off at 450-900 s, an emergency region at 900 s, a searcher switched off at 1050-1200 s). Robustness row = `fail3` (three drones switched off at once) against baseline on the same seeds.

## R_COMM 100 m (the organisers' default, headline)

| Category | Performance metric | Baseline | Under disturbance (`combined`) |
|---|---|---|---|
| Mission | Completion rate (%) | 100 ± 0 | 100 ± 0 |
| Mission | Completion time: mean site appearance → detection (s) | 380 ± 83 | 385 ± 85 |
| Mission | Reports with image at the GCS inside 10 s (of 10) | 7.4 ± 1.3 | 6.9 ± 1.3 |
| Mission | Priority-weighted mission score (our metric) | 0.480 ± 0.096 | 0.395 ± 0.082 * |
| Communication | Packet delivery ratio, detection reports (%) | 98.7 ± 2.3 | 98.7 ± 2.4 |
| Communication | Packet delivery ratio, all packets (%) | 98.3 ± 0.0 | 96.8 ± 0.7 |
| Communication | Latency, report packets p50 (ms) | 218 ± 3 | 218 ± 4 |
| Communication | Latency, telemetry p50 (ms) | 2.3 ± 0.0 | 2.5 ± 0.7 |
| Communication | Connectivity availability: airborne time with a route to the GCS (%) | 75.5 ± 0.0 | 72.0 ± 2.0 |
| Communication | Communication downtime, summed over drones (drone-s) | 11747 ± 4 | 13153 ± 946 |
| Communication | Longest single outage of one drone (s) | 528 ± 0 | 530 ± 2 |
| Autonomy | Relay reallocations (count) | 32.0 ± 0.0 (unplanned 0.0 ± 0.0) | 32.0 ± 0.0 (unplanned 2.0 ± 0.0) |
| Autonomy | Recovery time: loss → every line slot held again (s) | — | 382 ± 260 (n 20) |
| Autonomy | Network reconfiguration efficiency (losses healed before the line ends) | — (no loss) | 1.00 (20 of 20 losses healed) |
| Robustness | Sites found after 3 simultaneous failures (fail3, % of baseline) | 100 % | 100 % |
| Robustness | Reports inside 10 s after 3 simultaneous failures (fail3, % of baseline) | 100 % | 92 % |
| Safety | Collision count (all flights) | 0 | 0 |
| Safety | Min. inter-UAV separation (m), R_SAFE 20 | 22.26 | 22.17 |
| Safety | Separation violations / geofence exits / flat batteries / sorties over T_MAX | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

## R_COMM 50 m (robustness)

| Category | Performance metric | Baseline | Under disturbance (`combined`) |
|---|---|---|---|
| Mission | Completion rate (%) | 100 ± 0 | 100 ± 0 |
| Mission | Completion time: mean site appearance → detection (s) | 646 ± 355 | 646 ± 343 |
| Mission | Reports with image at the GCS inside 10 s (of 10) | 5.6 ± 1.5 | 4.4 ± 1.7 |
| Mission | Priority-weighted mission score (our metric) | 0.412 ± 0.115 | 0.292 ± 0.091 * |
| Communication | Packet delivery ratio, detection reports (%) | 88.1 ± 5.6 | 89.8 ± 5.3 |
| Communication | Packet delivery ratio, all packets (%) | 96.1 ± 0.0 | 94.8 ± 0.9 |
| Communication | Latency, report packets p50 (ms) | 221 ± 4 | 220 ± 5 |
| Communication | Latency, telemetry p50 (ms) | 2.3 ± 0.0 | 2.3 ± 0.0 |
| Communication | Connectivity availability: airborne time with a route to the GCS (%) | 82.9 ± 0.0 | 77.3 ± 4.6 |
| Communication | Communication downtime, summed over drones (drone-s) | 7762 ± 2 | 10033 ± 2019 |
| Communication | Longest single outage of one drone (s) | 998 ± 0 | 985 ± 9 |
| Autonomy | Relay reallocations (count) | 37.0 ± 0.0 (unplanned 0.0 ± 0.0) | 37.0 ± 0.0 (unplanned 1.1 ± 0.9) |
| Autonomy | Recovery time: loss → every line slot held again (s) | — | 544 ± 320 (n 20) |
| Autonomy | Network reconfiguration efficiency (losses healed before the line ends) | — (no loss) | 1.00 (20 of 20 losses healed) |
| Robustness | Sites found after 3 simultaneous failures (fail3, % of baseline) | 100 % | 100 % |
| Robustness | Reports inside 10 s after 3 simultaneous failures (fail3, % of baseline) | 100 % | 79 % |
| Safety | Collision count (all flights) | 0 | 0 |
| Safety | Min. inter-UAV separation (m), R_SAFE 20 | 22.91 | 22.91 |
| Safety | Separation violations / geofence exits / flat batteries / sorties over T_MAX | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

\* The twin's `combined` profile places a plateless survivor at the emergency mark, which an RGB-only drone can never report; our priority score still counts it in the denominator, so this cell is lower than the swarm's real performance (`eval_results/emergency_diag_20261130/`). The organisers gave no formula for the priority score (03 S63); ours is defined in `cdawn/eval/metrics.py`.
