# Step 5 in the harness: hand-over with T_eff 120 s (brief B02 fifth session, 07 D99, D118)

Clock slots in metres (`cdawn/eval/conveyor_harness.py`, `run_handover_case`), `uavsim_forest_500`, a GCS at the mast (`HarnessGCS`) hearing and sending with the beacons' loss rate. Pass: never two launches on one step, no tick below R_SAFE + buffer. Turns unflown: launch steps after the disturbance on which nobody launched (mean over seeds). Short: seconds after the disturbance in periods with a slot never held (mean).

| `R_COMM` | case | loss | runs passed | double launches | closest pair (m) | turns unflown / after | short (s) | hand-overs | withheld |
|---|---|---|---|---|---|---|---|---|---|
| 50 | h_lost | 0 % | 1 / 1 | 0 | 25.01 | 0.0 / 35 | 556 | 4.0 | 0.0 |
| 50 | h_lost | 30 % | 5 / 5 | 0 | 25.01 | 0.0 / 35 | 556 | 151.6 | 0.0 |
| 50 | h_lost_on_pad | 0 % | 1 / 1 | 0 | 25.01 | 1.0 / 35 | 972 | 3.0 | 0.0 |
| 50 | h_lost_on_pad | 30 % | 5 / 5 | 0 | 25.01 | 1.0 / 35 | 972 | 151.0 | 0.0 |
| 50 | h_gcs_outage_90s | 0 % | 1 / 1 | 0 | 25.01 | 0.0 / 37 | 0 | 4.0 | 0.0 |
| 50 | h_gcs_outage_90s | 30 % | 5 / 5 | 0 | 25.01 | 0.0 / 37 | 0 | 152.8 | 0.0 |
| 50 | h_gcs_outage_300s | 0 % | 1 / 1 | 0 | 25.01 | 3.0 / 40 | 1111 | 4.0 | 3.0 |
| 50 | h_gcs_outage_300s | 30 % | 5 / 5 | 0 | 25.01 | 3.0 / 40 | 1111 | 148.0 | 3.0 |
| 50 | h_gcs_outage_600s | 0 % | 1 / 1 | 0 | 25.01 | 7.0 / 44 | 1389 | 4.0 | 7.0 |
| 50 | h_gcs_outage_600s | 30 % | 5 / 5 | 0 | 25.01 | 7.0 / 44 | 1389 | 158.0 | 7.0 |
| 100 | h_lost | 0 % | 1 / 1 | 0 | 25.00 | 0.0 / 31 | 556 | 4.0 | 0.0 |
| 100 | h_lost | 30 % | 5 / 5 | 0 | 25.00 | 0.0 / 31 | 556 | 110.2 | 0.0 |
| 100 | h_lost_on_pad | 0 % | 1 / 1 | 0 | 25.00 | 1.0 / 31 | 952 | 3.0 | 0.0 |
| 100 | h_lost_on_pad | 30 % | 5 / 5 | 0 | 25.00 | 1.0 / 31 | 952 | 123.4 | 0.0 |
| 100 | h_gcs_outage_90s | 0 % | 1 / 1 | 0 | 25.00 | 0.0 / 32 | 0 | 0.0 | 0.0 |
| 100 | h_gcs_outage_90s | 30 % | 5 / 5 | 0 | 25.00 | 0.0 / 32 | 0 | 120.4 | 0.0 |
| 100 | h_gcs_outage_300s | 0 % | 1 / 1 | 0 | 25.00 | 2.0 / 35 | 1032 | 4.0 | 2.0 |
| 100 | h_gcs_outage_300s | 30 % | 5 / 5 | 0 | 25.00 | 2.0 / 35 | 1032 | 111.6 | 2.0 |
| 100 | h_gcs_outage_600s | 0 % | 1 / 1 | 0 | 25.00 | 6.0 / 39 | 1349 | 4.0 | 6.0 |
| 100 | h_gcs_outage_600s | 30 % | 5 / 5 | 0 | 25.00 | 6.0 / 39 | 1349 | 123.0 | 6.0 |

Runs: 60; failed: 0.
