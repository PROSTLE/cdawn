# Template §7 row "Packet loss": `loss_20` (twin)

Twin only (our simulator on the Mac, not `uavsim`). Made by `summarise.py` from committed records; every cell is mean ± std over the flights listed unless it says min, max or a count. Sites are marker-plate sites only.

- 1 km (fleet 24): 20 `loss_20` records in `rec_loss_1km/`, 0 without metrics; baseline: 20 records in `../final_20261129/rec_1km/`
- 500 m (fleet 20): 20 `loss_20` records in `rec_loss_500/`, 0 without metrics; baseline: 20 records in `../final_20261129/rec_500/`

Profile `loss_20` (`scenarios/eval_profiles.yaml`): from 300 s, 20 % of every link's transmission attempts are lost (on top of the distance model); ARQ retries and store-and-forward carry on.

### 1 km, R_COMM 50 m (twin, fleet 24, policy.mode conveyor, 3500 s)

| profile | flights | sites found (marker-plate) | completion rate | priority score | inside 10 s | PDR (reports) | detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.431 ± 0.099 | 5.60 ± 1.51 | 0.855 ± 0.067 | 88.5 ± 116.5 | 0.782 ± 0.000 | 10571 ± 2 | 37.0 ± 0.0 | — | 25.00 | 0 | 1174.6 |
| loss_20 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.431 ± 0.099 | 5.60 ± 1.51 | 0.855 ± 0.067 | 88.7 ± 116.5 | 0.782 ± 0.000 | 10571 ± 3 | 37.0 ± 0.0 | — | 25.00 | 0 | 1174.6 |

Change `loss_20` − baseline, same seeds (mean ± std): sites found +0.00 ± 0.00 (n 10); inside 10 s +0.00 ± 0.00 (n 10); PDR (reports) +0.000 ± 0.001 (n 10); detect→GCS p50 +0.2 ± 0.1 (n 10) s; route to the mast +0.000 ± 0.000 (n 10).

### 1 km, R_COMM 100 m (twin, fleet 24, policy.mode conveyor, 3500 s)

| profile | flights | sites found (marker-plate) | completion rate | priority score | inside 10 s | PDR (reports) | detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.485 ± 0.088 | 6.80 ± 1.03 | 0.975 ± 0.031 | 4.4 ± 11.5 | 0.773 ± 0.000 | 11108 ± 2 | 32.0 ± 0.0 | — | 23.17 | 0 | 1174.6 |
| loss_20 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.482 ± 0.093 | 6.70 ± 1.16 | 0.975 ± 0.031 | 5.2 ± 11.5 | 0.773 ± 0.000 | 11108 ± 2 | 32.0 ± 0.0 | — | 22.42 | 0 | 1174.6 |

Change `loss_20` − baseline, same seeds (mean ± std): sites found +0.00 ± 0.00 (n 10); inside 10 s -0.10 ± 0.32 (n 10); PDR (reports) +0.000 ± 0.000 (n 10); detect→GCS p50 +0.8 ± 2.1 (n 10) s; route to the mast +0.000 ± 0.000 (n 10).

### 500 m, R_COMM 50 m (twin, fleet 20, policy.mode conveyor, 3500 s)

| profile | flights | sites found (marker-plate) | completion rate | priority score | inside 10 s | PDR (reports) | detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.772 ± 0.085 | 9.80 ± 0.42 | 1.000 ± 0.000 | 0.8 ± 0.0 | 0.922 ± 0.000 | 3070 ± 11 | 37.0 ± 0.0 | — | 25.00 | 0 | 1174.6 |
| loss_20 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.772 ± 0.085 | 9.80 ± 0.42 | 1.000 ± 0.000 | 1.0 ± 0.1 | 0.922 ± 0.000 | 3070 ± 11 | 37.0 ± 0.0 | — | 25.00 | 0 | 1174.6 |

Change `loss_20` − baseline, same seeds (mean ± std): sites found +0.00 ± 0.00 (n 10); inside 10 s +0.00 ± 0.00 (n 10); PDR (reports) +0.000 ± 0.000 (n 10); detect→GCS p50 +0.2 ± 0.1 (n 10) s; route to the mast +0.000 ± 0.000 (n 10).

### 500 m, R_COMM 100 m (twin, fleet 20, policy.mode conveyor, 3500 s)

| profile | flights | sites found (marker-plate) | completion rate | priority score | inside 10 s | PDR (reports) | detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.801 ± 0.062 | 10.00 ± 0.00 | 1.000 ± 0.000 | 0.4 ± 0.0 | 0.980 ± 0.000 | 736 ± 1 | 35.0 ± 0.0 | — | 23.91 | 0 | 1174.6 |
| loss_20 | 10 | 10.00 ± 0.00 of 10 | 1.000 ± 0.000 | 0.801 ± 0.062 | 10.00 ± 0.00 | 1.000 ± 0.000 | 0.6 ± 0.1 | 0.980 ± 0.000 | 736 ± 1 | 35.0 ± 0.0 | — | 23.51 | 0 | 1174.6 |

Change `loss_20` − baseline, same seeds (mean ± std): sites found +0.00 ± 0.00 (n 10); inside 10 s +0.00 ± 0.00 (n 10); PDR (reports) +0.000 ± 0.000 (n 10); detect→GCS p50 +0.1 ± 0.1 (n 10) s; route to the mast +0.000 ± 0.000 (n 10).
