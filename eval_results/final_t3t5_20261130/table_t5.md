# T5: our conveyor against our earlier frontier design (twin, 1 km, fleet 24, 3500 s)

Not a fixed-role baseline: no fixed-role mode exists in the code (B06 step 7's `baseline_fixed` never landed). The frontier planner is the design the GCS falls back to when no line can be designed. Same seeds, same harness; conveyor cells are T1's records (`../final_20261129/rec_1km/`). Mean ± std over the seeds.

| R_COMM | profile | design | flights | sites found | inside 10 s | detect→GCS p50 (s) | route to the mast | closest pair min (m) | hard-constraint events | longest sortie max (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 | baseline | conveyor (ours) | 5 (seeds 1,2,3,4,5) | 10.00 ± 0.00 | 4.60 ± 1.14 | 161.1 ± 127.5 | 0.782 ± 0.000 | 25.00 | 0 | 1174.6 |
| 50 | baseline | frontier (earlier design) | 5 (seeds 1,2,3,4,5) | 8.20 ± 1.30 | 0.00 ± 0.00 | 86.3 ± 12.1 | 0.139 ± 0.022 | 12.11 | 24 (separation_violations 24) | 1143.0 |
| 50 | fail1 | conveyor (ours) | 5 (seeds 1,2,3,4,5) | 10.00 ± 0.00 | 4.00 ± 1.73 | 183.2 ± 119.3 | 0.724 ± 0.031 | 25.00 | 0 | 1174.6 |
| 50 | fail1 | frontier (earlier design) | 5 (seeds 1,2,3,4,5) | 8.40 ± 1.14 | 0.00 ± 0.00 | 88.4 ± 11.7 | 0.145 ± 0.045 | 2.38 | 27 (separation_violations 27) | 1131.2 |
| 100 | baseline | conveyor (ours) | 5 (seeds 1,2,3,4,5) | 10.00 ± 0.00 | 6.80 ± 1.30 | 8.0 ± 16.3 | 0.773 ± 0.000 | 23.17 | 0 | 1174.4 |
| 100 | baseline | frontier (earlier design) | 5 (seeds 1,2,3,4,5) | 7.20 ± 2.59 | 0.20 ± 0.45 | 52.1 ± 11.5 | 0.416 ± 0.071 | 8.53 | 21 (separation_violations 21) | 1164.4 |
| 100 | fail1 | conveyor (ours) | 5 (seeds 1,2,3,4,5) | 10.00 ± 0.00 | 6.60 ± 1.52 | 8.0 ± 16.3 | 0.752 ± 0.012 | 24.08 | 0 | 1174.4 |
| 100 | fail1 | frontier (earlier design) | 5 (seeds 1,2,3,4,5) | 8.40 ± 1.52 | 0.40 ± 0.89 | 55.2 ± 10.9 | 0.365 ± 0.042 | 13.70 | 20 (separation_violations 20) | 1156.4 |
