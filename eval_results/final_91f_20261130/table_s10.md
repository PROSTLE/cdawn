# Template §10 table (twin)

Twin only (our simulator on the Mac, not `uavsim`). Made by `summarise.py` from the records in this folder; every cell is mean ± std over the seeds listed in `flights` unless it says min, max or a count.

- 1 km: 160 records in `rec_1km/`; 0 without metrics

### 1 km, R_COMM 50 m (twin, fleet 24, policy.mode conveyor, 3500 s)

| profile | flights | sites found | completion rate | priority score | inside 10 s | PDR (reports) | detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.412 ± 0.115 | 5.60 ± 1.51 | 0.881 ± 0.056 | 90.6 ± 117.5 | 0.829 ± 0.000 | 7762 ± 2 | 37.0 ± 0.0 | — | 22.91 | 0 | 1174.8 |
| fail1 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.403 ± 0.117 | 5.50 ± 1.72 | 0.900 ± 0.045 | 94.8 ± 127.3 | 0.816 ± 0.026 | 8141 ± 1127 | 37.0 ± 0.0 | 185 ± 157 s (n 10) | 22.91 | 0 | 1174.8 |
| fail2 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.376 ± 0.123 | 5.00 ± 1.76 | 0.898 ± 0.048 | 128.1 ± 132.2 | 0.779 ± 0.062 | 9693 ± 2593 | 37.0 ± 0.0 | 314 ± 267 s (n 16) ; 4 never | 22.91 | 0 | 1174.8 |
| fail3 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.332 ± 0.102 | 4.40 ± 1.58 | 0.888 ± 0.075 | 175.1 ± 123.0 | 0.761 ± 0.050 | 10320 ± 1972 | 37.0 ± 0.0 | 527 ± 276 s (n 24) ; 6 never | 20.74 | 0 | 1174.8 |
| gcs_outage | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.396 ± 0.108 | 5.30 ± 1.57 | 0.882 ± 0.056 | 98.2 ± 112.7 | 0.800 ± 0.003 | 9078 ± 187 | 37.0 ± 0.0 | — | 22.91 | 0 | 1174.8 |
| ber_1e-4 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.412 ± 0.115 | 5.60 ± 1.51 | 0.881 ± 0.055 | 90.9 ± 117.5 | 0.829 ± 0.000 | 7762 ± 2 | 37.0 ± 0.0 | — | 22.63 | 0 | 1174.8 |
| emergency | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.354 ± 0.099 * | 5.60 ± 1.51 | 0.881 ± 0.056 | 90.6 ± 117.5 | 0.829 ± 0.000 | 7762 ± 2 | 37.0 ± 0.0 | — | 22.91 | 0 | 1174.8 |
| combined | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.292 ± 0.091 * | 4.40 ± 1.71 | 0.898 ± 0.053 | 154.9 ± 129.1 | 0.773 ± 0.046 | 10033 ± 2019 | 37.0 ± 0.0 | 544 ± 320 s (n 20) | 22.91 | 0 | 1174.8 |

### 1 km, R_COMM 100 m (twin, fleet 24, policy.mode conveyor, 3500 s)

| profile | flights | sites found | completion rate | priority score | inside 10 s | PDR (reports) | detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.480 ± 0.096 | 7.40 ± 1.35 | 0.987 ± 0.023 | 2.0 ± 4.3 | 0.755 ± 0.000 | 11747 ± 4 | 32.0 ± 0.0 | — | 22.26 | 0 | 1174.6 |
| fail1 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.466 ± 0.091 | 7.20 ± 1.14 | 0.978 ± 0.035 | 2.0 ± 4.3 | 0.737 ± 0.032 | 12438 ± 1383 | 31.9 ± 0.3 | 191 ± 450 s (n 10) | 21.89 | 0 | 1174.6 |
| fail2 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.452 ± 0.110 | 7.00 ± 1.49 | 0.970 ± 0.033 | 4.0 ± 7.3 | 0.718 ± 0.051 | 13178 ± 2334 | 31.8 ± 0.4 | 300 ± 531 s (n 20) | 21.89 | 0 | 1174.6 |
| fail3 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.446 ± 0.110 | 6.70 ± 1.49 | 0.971 ± 0.031 | 4.1 ± 7.3 | 0.712 ± 0.049 | 13226 ± 2089 | 31.9 ± 0.3 | 309 ± 363 s (n 30) | 22.17 | 0 | 1174.6 |
| gcs_outage | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.463 ± 0.082 | 7.10 ± 0.74 | 0.980 ± 0.031 | 0.7 ± 0.1 | 0.728 ± 0.003 | 12921 ± 271 | 32.0 ± 0.0 | — | 22.66 | 0 | 1174.6 |
| ber_1e-4 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.480 ± 0.096 | 7.40 ± 1.35 | 0.987 ± 0.023 | 2.3 ± 4.3 | 0.755 ± 0.000 | 11746 ± 3 | 32.0 ± 0.0 | — | 22.00 | 0 | 1174.6 |
| emergency | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.412 ± 0.082 * | 7.40 ± 1.35 | 0.987 ± 0.023 | 2.0 ± 4.3 | 0.755 ± 0.000 | 11747 ± 4 | 32.0 ± 0.0 | — | 22.26 | 0 | 1174.6 |
| combined | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.395 ± 0.082 * | 6.90 ± 1.29 | 0.987 ± 0.024 | 2.6 ± 4.5 | 0.720 ± 0.020 | 13153 ± 946 | 32.0 ± 0.0 | 382 ± 260 s (n 20) | 22.17 | 0 | 1174.6 |

Sites found and completion rate count the marker-plate sites only (10 per flight), the sites the organisers score. The survivor the twin places at an emergency mark has no plate, so our RGB-only drones can never report it, and `uavsim` places none (`eval_results/emergency_diag_20261130/README.md`); it is left out, and the emergency is reported as region coverage in `table_s7.md`. Priority score is the metric's own and still counts that survivor in its denominator (marked *).
