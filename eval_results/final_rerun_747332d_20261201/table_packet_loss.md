# Template §7 row "Packet loss": `loss_20` (twin)

Twin only (our simulator on the Mac, not `uavsim`). Made by `summarise.py` from committed records; every cell is mean ± std over the flights listed unless it says min, max or a count. Sites are marker-plate sites only.

- 1 km (fleet 24): 20 `loss_20` records in `rec_loss_1km/`, 0 without metrics; baseline: 20 records in `../climbout_fix_20261201/gate34_747332d/rec_1km/`

Profile `loss_20` (`scenarios/eval_profiles.yaml`): from 300 s, 20 % of every link's transmission attempts are lost (on top of the distance model); ARQ retries and store-and-forward carry on.

### 1 km, R_COMM 50 m (twin, fleet 24, policy.mode conveyor, 3500 s)

| profile | flights | sites found (marker-plate) | completion rate | priority score | inside 10 s | PDR (reports) | detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.422 ± 0.107 | 5.60 ± 1.51 | 0.891 ± 0.054 | 87.3 ± 113.8 | 0.830 ± 0.000 | 7776 ± 2 | 37.0 ± 0.0 | — | 23.97 | 0 | 1174.8 |
| loss_20 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.422 ± 0.107 | 5.60 ± 1.51 | 0.891 ± 0.054 | 87.5 ± 113.7 | 0.830 ± 0.000 | 7776 ± 2 | 37.0 ± 0.0 | — | 23.82 | 0 | 1174.8 |

Change `loss_20` − baseline, same seeds (mean ± std): sites found +0.00 ± 0.00 (n 10); inside 10 s +0.00 ± 0.00 (n 10); PDR (reports) +0.000 ± 0.000 (n 10); detect→GCS p50 +0.2 ± 0.1 (n 10) s; route to the mast +0.000 ± 0.000 (n 10).

### 1 km, R_COMM 100 m (twin, fleet 24, policy.mode conveyor, 3500 s)

| profile | flights | sites found (marker-plate) | completion rate | priority score | inside 10 s | PDR (reports) | detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.481 ± 0.062 | 7.20 ± 0.79 | 0.985 ± 0.024 | 0.7 ± 0.1 | 0.784 ± 0.000 | 10037 ± 2 | 32.0 ± 0.0 | — | 24.38 | 0 | 1174.6 |
| loss_20 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.481 ± 0.062 | 7.20 ± 0.79 | 0.985 ± 0.024 | 0.8 ± 0.1 | 0.784 ± 0.000 | 10038 ± 3 | 32.0 ± 0.0 | — | 24.10 | 0 | 1174.6 |

Change `loss_20` − baseline, same seeds (mean ± std): sites found +0.00 ± 0.00 (n 10); inside 10 s +0.00 ± 0.00 (n 10); PDR (reports) -0.000 ± 0.000 (n 10); detect→GCS p50 +0.1 ± 0.1 (n 10) s; route to the mast -0.000 ± 0.000 (n 10).
