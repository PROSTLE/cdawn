# Mid-flight bit-error jump (twin): the panel's BER slider moved to 1e-1 while the line is up (03 S25)

Twin only (our simulator on the Mac, not `uavsim`). Made by `summarise.py` from committed records; every cell is mean ± std over the flights listed unless it says min, max or a count. Sites are marker-plate sites only.

- 25 records in `rec_ber_1km/`, 0 without metrics; the baselines here were flown again through the same wrapper (mission log on, for the windows): 10 of 10 have `metrics` identical, key for key, to `../climbout_fix_20261201/gate34_747332d/rec_1km/`'s same flight (747332d)

Profiles (added by `harness/fly_ber.py`, plain `set_param ber` steps, same time on every seed): `berjump_1e-1` BER 0 until 1200 s, then 1e-1 to the end; `berpulse_1e-1` 1e-1 from 1200 s to 1500 s, then 0. Δ = profile − baseline on the same seed. 'Last drone down' = the last second any drone was airborne. End state from the twin's own home test (alive, on the ground, inside the pad radius).

### Whole flight (twin, 1 km, fleet 24, conveyor, 3500 s, seeds 1-5)

| R_COMM | profile | flights | hard-constraint events (coll / sep / fence / flat / sorties over T_MAX, tolerated or not) | sites found (marker-plate) | Δ sites | inside 10 s | Δ inside 10 s | route to the mast | airborne at 1200 s | take-offs after 1200 s | last drone down (s) | end: on its pad / landed out (open ground, D142) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | `baseline` | 5 | 0 / 0 / 0 / 0 / 0 | 10.00 ± 0.00 of 10 | — | 4.60 ± 1.14 | — | 0.830 ± 0.000 | 16.0 ± 0.0 | 18.0 ± 0.0 | 3234 ± 1 | 21.0 ± 0.0 / 3.0 ± 0.0 |
| 50 | `berjump_1e-1` | 5 | 0 / 0 / 0 / 0 / 0 | 4.80 ± 1.79 of 10 | -5.20 ± 1.79 (n 5) | 2.80 ± 1.48 | -1.80 ± 0.84 (n 5) | 0.632 ± 0.000 | 16.0 ± 0.0 | 1.0 ± 0.0 | 2379 ± 0 | 23.0 ± 0.0 / 1.0 ± 0.0 |
| 50 | `berpulse_1e-1` | 5 | 0 / 0 / 0 / 0 / 0 | 10.00 ± 0.00 of 10 | +0.00 ± 0.00 (n 5) | 3.40 ± 1.67 | -1.20 ± 1.30 (n 5) | 0.660 ± 0.000 | 16.0 ± 0.0 | 15.0 ± 0.0 | 3193 ± 0 | 20.0 ± 0.0 / 4.0 ± 0.0 |
| 100 | `baseline` | 5 | 0 / 0 / 0 / 0 / 0 | 10.00 ± 0.00 of 10 | — | 7.40 ± 1.14 | — | 0.784 ± 0.000 | 14.0 ± 0.0 | 32.0 ± 0.0 | 3477 ± 0 | 13.0 ± 0.0 / 11.0 ± 0.0 |
| 100 | `berjump_1e-1` | 5 | 0 / 0 / 0 / 0 / 0 | 5.20 ± 1.30 of 10 | -4.80 ± 1.30 (n 5) | 3.80 ± 1.48 | -3.60 ± 0.89 (n 5) | 0.658 ± 0.004 | 14.0 ± 0.0 | 1.0 ± 0.0 | 2386 ± 0 | 22.0 ± 0.0 / 2.0 ± 0.0 |

### By time window (twin, 1 km, R_COMM 50 m, mean ± std over seeds 1-5)

Route to the mast = connected / airborne drone-seconds in the window (the twin's `topology` events). Telemetry delivery = telemetry messages heard at the GCS, by send time, / (fleet × seconds) (every drone sends one a second; mission log). Detections = the twin's `detection` events (one per drone sighting) in the window; reaching the GCS = those whose report reached the GCS at any time.

| window (s) | profile | route to the mast | telemetry delivery | detections | reaching the GCS | inside 10 s |
|---|---|---|---|---|---|---|
| 0-1200 | `baseline` | 0.848 ± 0.000 | 0.966 ± 0.000 | 11.0 ± 6.4 | 4.8 ± 1.8 | 2.8 ± 1.5 |
| 0-1200 | `berjump_1e-1` | 0.848 ± 0.000 | 0.956 ± 0.000 | 11.0 ± 6.4 | 4.8 ± 1.8 | 2.8 ± 1.5 |
| 0-1200 | `berpulse_1e-1` | 0.848 ± 0.000 | 0.961 ± 0.000 | 11.0 ± 6.4 | 4.8 ± 1.8 | 2.8 ± 1.5 |
| 1200-1500 | `baseline` | 0.891 ± 0.000 | 0.953 ± 0.000 | 6.8 ± 2.2 | 0.8 ± 0.8 | 0.6 ± 0.5 |
| 1200-1500 | `berjump_1e-1` | 0.430 ± 0.000 | 0.000 ± 0.000 | 6.6 ± 2.2 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| 1200-1500 | `berpulse_1e-1` | 0.430 ± 0.000 | 0.532 ± 0.000 | 6.6 ± 2.2 | 0.6 ± 0.5 | 0.0 ± 0.0 |
| 1500-1800 | `baseline` | 0.893 ± 0.000 | 0.981 ± 0.000 | 4.6 ± 1.5 | 1.0 ± 1.0 | 0.4 ± 0.5 |
| 1500-1800 | `berjump_1e-1` | 0.053 ± 0.000 | 0.000 ± 0.000 | 3.8 ± 1.9 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| 1500-1800 | `berpulse_1e-1` | 0.244 ± 0.000 | 0.756 ± 0.000 | 3.8 ± 1.9 | 0.2 ± 0.4 | 0.0 ± 0.0 |
| 1800-3500 | `baseline` | 0.772 ± 0.000 | 0.940 ± 0.000 | 14.6 ± 2.1 | 3.4 ± 0.5 | 0.8 ± 0.4 |
| 1800-3500 | `berjump_1e-1` | 0.124 ± 0.000 | 0.000 ± 0.000 | 5.6 ± 1.5 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| 1800-3500 | `berpulse_1e-1` | 0.604 ± 0.000 | 0.885 ± 0.000 | 14.8 ± 1.6 | 4.4 ± 1.1 | 0.6 ± 0.5 |
