# Template §7.3: degradation against comms severity (twin)

Twin only (our simulator on the Mac, not `uavsim`). Made by `summarise.py` from committed records; every cell is mean ± std over the flights listed unless it says min, max or a count. Sites are marker-plate sites only.

- 15 records in `rec_sev_1km/`, 0 without metrics; baseline (BER 0) = `../final_20261129/rec_1km/` R_COMM 50, seeds 1, 2, 3, 4, 5

Profiles `bercurve_<BER>`: the bit-error rate is set on every link at 0 s for the whole flight. Δ = profile − baseline on the same seed (mean ± std). Plot: `severity.png`; data: `severity.csv`.

### 1 km, R_COMM 50 m (twin, fleet 24, policy.mode conveyor, 3500 s), seeds 1, 2, 3, 4, 5

| bit-error rate (every link, from 0 s) | profile | flights | sites found (marker-plate) | inside 10 s | route to the mast | PDR (reports) | PDR (telemetry) | detect→GCS p50 (s) | Δ sites | Δ inside 10 s | Δ route | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | `baseline` | 5 | 10.00 ± 0.00 of 10 | 4.60 ± 1.14 | 0.782 ± 0.000 | 0.835 ± 0.074 | 0.909 ± 0.000 | 161.1 ± 127.5 | — | — | — | 25.00 | 0 | 1174.6 |
| 0.001 | `bercurve_1e-3` | 5 | 10.00 ± 0.00 of 10 | 4.60 ± 1.14 | 0.782 ± 0.000 | 0.834 ± 0.075 | 0.909 ± 0.000 | 162.6 ± 127.0 | +0.00 ± 0.00 (n 5) | +0.00 ± 0.00 (n 5) | +0.000 ± 0.000 (n 5) | 25.00 | 0 | 1174.6 |
| 0.01 | `bercurve_1e-2` | 5 | 10.00 ± 0.00 of 10 | 0.00 ± 0.00 | 0.777 ± 0.012 | 0.946 ± 0.033 | 0.907 ± 0.002 | 273.3 ± 66.2 | +0.00 ± 0.00 (n 5) | -4.60 ± 1.14 (n 5) | -0.005 ± 0.012 (n 5) | 25.00 | 0 | 1174.6 |
| 0.1 | `bercurve_1e-1` | 5 | 0.00 ± 0.00 of 10 | 0.00 ± 0.00 | — | — | 0.000 ± 0.000 | — | -10.00 ± 0.00 (n 5) | -4.60 ± 1.14 (n 5) | — | — (none airborne) | 0 | 0.0 |
