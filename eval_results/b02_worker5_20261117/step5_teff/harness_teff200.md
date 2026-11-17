# Step 5 in the harness: hand-over with T_eff 200 s (brief B02 fifth session, 07 D99, D118)

Clock slots in metres (`cdawn/eval/conveyor_harness.py`, `run_handover_case`), `uavsim_forest_500`, a GCS at the mast (`HarnessGCS`) hearing and sending with the beacons' loss rate. Pass: never two launches on one step, no tick below R_SAFE + buffer. Turns unflown: launch steps after the disturbance on which nobody launched (mean over seeds). Short: seconds after the disturbance in periods with a slot never held (mean).

| `R_COMM` | case | loss | runs passed | double launches | closest pair (m) | turns unflown / after | short (s) | hand-overs | withheld |
|---|---|---|---|---|---|---|---|---|---|
| 50 | h_lost | 0 % | 1 / 1 | 0 | 25.01 | 1.0 / 35 | 1528 | 3.0 | 0.0 |
| 50 | h_lost | 30 % | 5 / 5 | 0 | 25.01 | 1.0 / 35 | 1528 | 141.4 | 0.0 |
| 50 | h_lost_on_pad | 0 % | 1 / 1 | 0 | 25.01 | 1.0 / 35 | 972 | 4.0 | 0.0 |
| 50 | h_lost_on_pad | 30 % | 5 / 5 | 0 | 25.01 | 1.0 / 35 | 972 | 146.0 | 0.0 |
| 50 | h_gcs_outage_90s | 0 % | 1 / 1 | 0 | 25.01 | 0.0 / 37 | 0 | 8.0 | 0.0 |
| 50 | h_gcs_outage_90s | 30 % | 5 / 5 | 0 | 25.01 | 0.0 / 37 | 0 | 149.2 | 0.0 |
| 50 | h_gcs_outage_300s | 0 % | 1 / 1 | 0 | 25.01 | 2.0 / 40 | 1042 | 10.0 | 2.0 |
| 50 | h_gcs_outage_300s | 30 % | 5 / 5 | 0 | 25.01 | 2.0 / 40 | 1042 | 123.6 | 2.0 |
| 50 | h_gcs_outage_600s | 0 % | 1 / 1 | 0 | 25.01 | 6.0 / 44 | 1320 | 10.0 | 6.0 |
| 50 | h_gcs_outage_600s | 30 % | 5 / 5 | 0 | 25.01 | 6.0 / 44 | 1320 | 132.0 | 6.0 |
| 100 | h_lost | 0 % | 1 / 1 | 0 | 25.00 | 0.0 / 31 | 556 | 4.0 | 0.0 |
| 100 | h_lost | 30 % | 5 / 5 | 0 | 25.00 | 0.0 / 31 | 556 | 121.4 | 0.0 |
| 100 | h_lost_on_pad | 0 % | 1 / 1 | 0 | 25.00 | 1.0 / 31 | 952 | 4.0 | 0.0 |
| 100 | h_lost_on_pad | 30 % | 5 / 5 | 0 | 25.00 | 1.0 / 31 | 952 | 136.0 | 0.0 |
| 100 | h_gcs_outage_90s | 0 % | 1 / 1 | 0 | 25.00 | 0.0 / 32 | 0 | 0.0 | 0.0 |
| 100 | h_gcs_outage_90s | 30 % | 5 / 5 | 0 | 25.00 | 0.0 / 32 | 0 | 129.2 | 0.0 |
| 100 | h_gcs_outage_300s | 0 % | 1 / 1 | 0 | 25.00 | 1.0 / 35 | 952 | 6.0 | 1.0 |
| 100 | h_gcs_outage_300s | 30 % | 5 / 5 | 0 | 25.00 | 1.0 / 35 | 952 | 132.0 | 1.0 |
| 100 | h_gcs_outage_600s | 0 % | 1 / 1 | 0 | 25.00 | 5.0 / 39 | 1270 | 12.0 | 5.0 |
| 100 | h_gcs_outage_600s | 30 % | 5 / 5 | 0 | 25.00 | 5.0 / 39 | 1270 | 109.0 | 5.0 |

Runs: 60; failed: 0.
