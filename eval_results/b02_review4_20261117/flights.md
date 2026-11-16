# Review flights, brief B02 fourth session (2026-11-17, macOS arm64, `.venv`, code at `e2e457f`)

Calibrated twin, `uavsim_forest_500`, `policy.mode: conveyor`, flown with the worker's driver:

    python eval_results/b02_worker4_20261117/fly_step3.py --profile <p> --rcomm <r> --seed <s> --out eval_results/b02_review4_20261117/twin

One JSON per run in `twin/`, logs gzipped in `twin/logs/`. Collisions, fence exits, flat batteries and overtime sorties: 0 in every run. No drone set is home at the end in any run (no end rule yet).

| profile | `R_COMM` | seed | fleet | connectivity | inside 10 s | found | appearance → detection (s) | closest pair (m) | separation violations | longest sortie (s) | interventions changing a command | early exits | chain first whole (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | 50 | 1 | 20 | 73.1 % | 6 of 10 | 9 | 418.1 | 25.04 | 0 | 1166.4 | 4016 | 0 | 961.0 |
| `fail1` | 50 | 1 | 20 | 59.4 % | 5 of 10 | 9 | 431.9 | 25.05 | 0 | 1166.4 | 3737 | 0 | 1026.0 |
| `baseline` | 75 | 1 | 20 | 97.3 % | 10 of 10 | 10 | 319.8 | 24.99 | 0 | 1165.4 | 5317 | 0 | 877.0 |
| `baseline` | 100 | 1 | 18 | 98.2 % | 10 of 10 | 10 | 382.9 | 25.0 | 0 | 1165.4 | 3218 | 0 | 986.0 |
| `baseline` | 100 | 2 | 18 | 98.2 % | 10 of 10 | 10 | 270.7 | 25.0 | 0 | 1165.4 | 3218 | 0 | 986.0 |
| `baseline` | 100 | 3 | 18 | 98.2 % | 10 of 10 | 10 | 309.3 | 25.0 | 0 | 1165.4 | 3218 | 0 | 986.0 |
| `ber_1e-4` | 100 | 1 | 18 | 98.2 % | 10 of 10 | 10 | 382.9 | 25.0 | 0 | 1165.4 | 3012 | 0 | 986.0 |
| `combined` | 100 | 1 | 18 | 94.5 % | 10 of 11 | 10 | 382.9 | 25.0 | 0 | 1165.4 | 2804 | 0 | 1060.0 |
| `endurance_drop` | 100 | 1 | 18 | 100.0 % | 0 of 10 | 0 | None | 19.74 | 2 | 707.6 | 9795 | 33 | None |
| `fail1` | 100 | 1 | 18 | 96.4 % | 10 of 10 | 10 | 382.9 | 25.0 | 0 | 1165.4 | 2959 | 0 | 1060.0 |
| `fail3` | 100 | 2 | 18 | 77.0 % | 7 of 10 | 10 | 342.4 | 25.0 | 0 | 1165.4 | 2713 | 0 | 1208.0 |
| `gcs_outage` | 100 | 1 | 18 | 95.2 % | 9 of 10 | 10 | 382.9 | 25.0 | 0 | 1165.4 | 3218 | 0 | 986.0 |

`twin/logs/…gcs_outage…T031113` is the first attempt at `gcs_outage`: it stopped at 600 s with `KeyError: 'on'`
(the profile's `on` key, read by YAML as a boolean; fixed in this review). The row above is the re-flight.
