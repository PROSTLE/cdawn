| R_COMM | profile | n | sites new / 91f | inside 10 s new / 91f | route to mast new / 91f | closest pair new (91f) m | hard events | drones outside |
|---|---|---|---|---|---|---|---|---|
| 50 | baseline | 10 | 10.00 / 10.00 | 5.60 / 5.60 | 0.8298 / 0.8294 ▲ | 23.97 (22.91) | 0 | 0 |
| 50 | fail1 | 10 | 10.00 / 10.00 | 5.50 / 5.50 | 0.8009 / 0.8164 ▼ | 23.97 (22.91) | 0 | 0 |
| 50 | fail2 | 10 | 10.00 / 10.00 | 5.30 / 5.00 ▲ | 0.7728 / 0.7786 ▼ | 23.97 (22.91) | 0 | 0 |
| 50 | fail3 | 10 | 10.00 / 10.00 | 4.70 / 4.40 ▲ | 0.7476 / 0.7605 ▼ | 23.97 (20.74) | 0 | 0 |
| 50 | gcs_outage | 10 | 10.00 / 10.00 | 5.30 / 5.30 | 0.7989 / 0.8001 ▼ | 23.97 (22.91) | 0 | 0 |
| 50 | ber_1e-4 | 10 | 10.00 / 10.00 | 5.60 / 5.60 | 0.8298 / 0.8294 ▲ | 23.97 (22.63) | 0 | 0 |
| 50 | emergency | 10 | 10.00 / 10.00 | 5.60 / 5.60 | 0.8284 / 0.8294 ▼ | 22.28 (22.91) | 0 | 0 |
| 50 | combined | 10 | 10.00 / 10.00 | 4.70 / 4.40 ▲ | 0.7610 / 0.7728 ▼ | 22.30 (22.91) | 0 | 0 |
| 100 | baseline | 10 | 10.00 / 10.00 | 7.20 / 7.40 ▼ | 0.7835 / 0.7551 ▲ | 24.38 (22.26) | 0 | 0 |
| 100 | fail1 | 10 | 10.00 / 10.00 | 6.90 / 7.20 ▼ | 0.7546 / 0.7368 ▲ | 24.38 (21.89) | 0 | 0 |
| 100 | fail2 | 10 | 10.00 / 10.00 | 6.60 / 7.00 ▼ | 0.7299 / 0.7176 ▲ | 22.38 (21.89) | 0 | 0 |
| 100 | fail3 | 10 | 10.00 / 10.00 | 6.10 / 6.70 ▼ | 0.7135 / 0.7117 ▲ | 22.38 (22.17) | 0 | 0 |
| 100 | gcs_outage | 10 | 10.00 / 10.00 | 6.90 / 7.10 ▼ | 0.7584 / 0.7283 ▲ | 24.38 (22.66) | 0 | 0 |
| 100 | ber_1e-4 | 10 | 10.00 / 10.00 | 7.20 / 7.40 ▼ | 0.7835 / 0.7552 ▲ | 24.38 (22.00) | 0 | 0 |
| 100 | emergency | 10 | 10.00 / 10.00 | 7.20 / 7.40 ▼ | 0.7788 / 0.7551 ▲ | 24.38 (22.26) | 0 | 0 |
| 100 | combined | 10 | 10.00 / 10.00 | 6.50 / 6.90 ▼ | 0.7166 / 0.7198 ▼ | 23.98 (22.17) | 0 | 0 |

160 flights with metrics, 0 errors, 0 hard-constraint events, 0 drones outside
cells worse than 91f002d (paired means):
  R_COMM 50 fail1 connectivity 0.8009 < 0.8164
  R_COMM 50 fail2 connectivity 0.7728 < 0.7786
  R_COMM 50 fail3 connectivity 0.7476 < 0.7605
  R_COMM 50 gcs_outage connectivity 0.7989 < 0.8001
  R_COMM 50 emergency connectivity 0.8284 < 0.8294
  R_COMM 50 combined connectivity 0.761 < 0.7728
  R_COMM 100 baseline in_deadline 7.2 < 7.4
  R_COMM 100 fail1 in_deadline 6.9 < 7.2
  R_COMM 100 fail2 in_deadline 6.6 < 7
  R_COMM 100 fail3 in_deadline 6.1 < 6.7
  R_COMM 100 gcs_outage in_deadline 6.9 < 7.1
  R_COMM 100 ber_1e-4 in_deadline 7.2 < 7.4
  R_COMM 100 emergency in_deadline 7.2 < 7.4
  R_COMM 100 combined in_deadline 6.5 < 6.9
  R_COMM 100 combined connectivity 0.7166 < 0.7198
