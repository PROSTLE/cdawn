# Verification batch, 2026-11-12 (after 07 D20–D25)

`python tools/verify_missions.py 1,2,3 1,2 eval_results/verify_20261112/runs.jsonl 100`

Baseline profile (no injected disturbances), full mission, one row per run. Every value is computed by
`cdawn.eval.metrics.from_logs` from that run's own event and judge logs. Small N: 3 seeds (1 km) and 2 seeds
(500 m) per R_COMM value, so these are checks, not statistics.

| World | R_COMM (m) | Seed | Found | In 10 s | Priority score | Connectivity | Min sep (m) | Sep. violations | Collisions | Out of charge | Geofence exits |
|---|---|---|---|---|---|---|---|---|---|---|---|
| forest_1km | 50 (params.yaml) | 1 | 5/10 | 0 | 0.0431 | 0.1372 | 21.51 | 0 | 0 | 0 | 0 |
| forest_1km | 50 (params.yaml) | 2 | 0/10 | 0 | 0.0 | 0.0523 | 20.13 | 0 | 0 | 0 | 0 |
| forest_1km | 50 (params.yaml) | 3 | 4/10 | 0 | 0.0227 | 0.1827 | 20.26 | 0 | 0 | 0 | 0 |
| forest_1km | 100.0 | 1 | 5/10 | 0 | 0.0158 | 0.2948 | 22.65 | 0 | 0 | 0 | 0 |
| forest_1km | 100.0 | 2 | 5/10 | 0 | 0.0275 | 0.2973 | 22.48 | 0 | 0 | 0 | 0 |
| forest_1km | 100.0 | 3 | 6/10 | 2 | 0.1205 | 0.266 | 21.3 | 0 | 0 | 0 | 0 |
| uavsim_forest_500 | 50.0 | 1 | 10/10 | 0 | 0.1498 | 0.3207 | 21.82 | 0 | 0 | 0 | 0 |
| uavsim_forest_500 | 50.0 | 2 | 9/10 | 0 | 0.1049 | 0.1718 | 20.25 | 0 | 0 | 0 | 0 |
| uavsim_forest_500 | 100.0 | 1 | 9/10 | 3 | 0.3839 | 0.5459 | 17.95 | 1 | 0 | 0 | 0 |
| uavsim_forest_500 | 100.0 | 2 | 9/10 | 2 | 0.1893 | 0.4375 | 21.09 | 0 | 0 | 0 | 0 |

Totals over 10 runs: collisions 0, out of charge 0, geofence exits 0, separation violations 1.
