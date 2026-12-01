# Mid-flight bit-error jump (twin): the panel's BER slider moved to 1e-1 while the line is up (03 S25)

Twin only (our simulator on the Mac, not `uavsim`). Made by `summarise.py` from committed records; every cell is mean ± std over the flights listed unless it says min, max or a count. Sites are marker-plate sites only.

- 25 records in `rec_ber_1km/`, 0 without metrics; the baselines here were flown again through the same wrapper (mission log on, for the windows): 10 of 10 have `metrics` identical, key for key, to `../final_91f_20261130/rec_1km/`'s same flight (91f002d)

Profiles (added by `harness/fly_ber.py`, plain `set_param ber` steps, same time on every seed): `berjump_1e-1` BER 0 until 1200 s, then 1e-1 to the end; `berpulse_1e-1` 1e-1 from 1200 s to 1500 s, then 0. Δ = profile − baseline on the same seed. 'Last drone down' = the last second any drone was airborne. End state from the twin's own home test (alive, on the ground, inside the pad radius).

### Whole flight (twin, 1 km, fleet 24, conveyor, 3500 s, seeds 1-5)

| R_COMM | profile | flights | hard-constraint events (coll / sep / fence / flat / sorties over T_MAX, tolerated or not) | sites found (marker-plate) | Δ sites | inside 10 s | Δ inside 10 s | route to the mast | airborne at 1200 s | take-offs after 1200 s | last drone down (s) | end: on its pad / landed out (open ground, D142) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | `baseline` | 5 | 0 / 0 / 0 / 0 / 0 | 10.00 ± 0.00 of 10 | — | 4.60 ± 1.14 | — | 0.829 ± 0.000 | 16.0 ± 0.0 | 18.0 ± 0.0 | 3409 ± 0 | 22.0 ± 0.0 / 2.0 ± 0.0 |
| 50 | `berjump_1e-1` | 5 | 0 / 0 / 0 / 0 / 0 | 3.60 ± 2.19 of 10 | -6.40 ± 2.19 (n 5) | 2.80 ± 1.48 | -1.80 ± 0.84 (n 5) | 0.644 ± 0.000 | 16.0 ± 0.0 | 1.0 ± 0.0 | 2379 ± 0 | 23.0 ± 0.0 / 1.0 ± 0.0 |
| 50 | `berpulse_1e-1` | 5 | 0 / 0 / 0 / 0 / 0 | 10.00 ± 0.00 of 10 | +0.00 ± 0.00 (n 5) | 3.40 ± 1.67 | -1.20 ± 1.30 (n 5) | 0.679 ± 0.000 | 16.0 ± 0.0 | 14.0 ± 0.0 | 3193 ± 0 | 20.0 ± 0.0 / 4.0 ± 0.0 |
| 100 | `baseline` | 5 | 0 / 0 / 0 / 0 / 0 | 10.00 ± 0.00 of 10 | — | 7.80 ± 1.30 | — | 0.755 ± 0.000 | 15.0 ± 0.0 | 33.0 ± 0.0 | 3500 ± 0 | 10.0 ± 0.0 / 9.0 ± 0.0 |
| 100 | `berjump_1e-1` | 5 | 0 / 0 / 0 / 0 / 0 | 5.20 ± 1.30 of 10 | -4.80 ± 1.30 (n 5) | 4.40 ± 1.67 | -3.40 ± 1.14 (n 5) | 0.669 ± 0.000 | 15.0 ± 0.0 | 1.0 ± 0.0 | 2386 ± 0 | 21.0 ± 0.0 / 3.0 ± 0.0 |

### By time window (twin, 1 km, R_COMM 50 m, mean ± std over seeds 1-5)

Route to the mast = connected / airborne drone-seconds in the window (the twin's `topology` events). Telemetry delivery = telemetry messages heard at the GCS, by send time, / (fleet × seconds) (every drone sends one a second; mission log). Detections = the twin's `detection` events (one per drone sighting) in the window; reaching the GCS = those whose report reached the GCS at any time.

| window (s) | profile | route to the mast | telemetry delivery | detections | reaching the GCS | inside 10 s |
|---|---|---|---|---|---|---|
| 0-1200 | `baseline` | 0.872 ± 0.000 | 0.973 ± 0.000 | 9.6 ± 7.0 | 3.6 ± 2.2 | 2.8 ± 1.5 |
| 0-1200 | `berjump_1e-1` | 0.872 ± 0.000 | 0.968 ± 0.000 | 9.6 ± 7.0 | 3.6 ± 2.2 | 2.8 ± 1.5 |
| 0-1200 | `berpulse_1e-1` | 0.872 ± 0.000 | 0.973 ± 0.000 | 9.6 ± 7.0 | 3.6 ± 2.2 | 2.8 ± 1.5 |
| 1200-1500 | `baseline` | 0.921 ± 0.000 | 0.966 ± 0.000 | 6.6 ± 2.2 | 0.6 ± 0.5 | 0.6 ± 0.5 |
| 1200-1500 | `berjump_1e-1` | 0.436 ± 0.000 | 0.000 ± 0.000 | 6.6 ± 2.2 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| 1200-1500 | `berpulse_1e-1` | 0.436 ± 0.000 | 0.532 ± 0.000 | 6.6 ± 2.2 | 0.6 ± 0.5 | 0.0 ± 0.0 |
| 1500-1800 | `baseline` | 0.893 ± 0.000 | 0.948 ± 0.000 | 5.2 ± 1.9 | 1.2 ± 1.3 | 0.4 ± 0.5 |
| 1500-1800 | `berjump_1e-1` | 0.053 ± 0.000 | 0.000 ± 0.000 | 3.8 ± 1.9 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| 1500-1800 | `berpulse_1e-1` | 0.240 ± 0.000 | 0.723 ± 0.000 | 3.8 ± 1.9 | 0.2 ± 0.4 | 0.0 ± 0.0 |
| 1800-3500 | `baseline` | 0.742 ± 0.000 | 0.941 ± 0.000 | 14.6 ± 2.1 | 4.6 ± 1.5 | 0.8 ± 0.4 |
| 1800-3500 | `berjump_1e-1` | 0.124 ± 0.000 | 0.000 ± 0.000 | 5.6 ± 1.5 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| 1800-3500 | `berpulse_1e-1` | 0.632 ± 0.000 | 0.890 ± 0.000 | 13.6 ± 1.1 | 5.6 ± 1.9 | 0.6 ± 0.5 |
