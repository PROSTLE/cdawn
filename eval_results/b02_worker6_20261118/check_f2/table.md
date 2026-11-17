| profile | `R_COMM` | seed | fleet | slots | connectivity | inside 10 s | found | appearance → detection (s) | closest pair (m) | separation violations | longest sortie (s) | overtime | flat | fence | collisions | interventions changing a command | early exits / battery short | chain first whole (s) | all home | hand-overs / withheld / double launches (step 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | 50 | 1 | 20 | 16 | 92.5 % | 9 of 10 | 9 | 209.1 | 25.01 | 0 | 1174.8 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 391.8 | True | 0 / 0 / 0 |
| `baseline` | 75 | 1 | 18 | 14 | 96.5 % | 10 of 10 | 10 | 200.6 | 25.02 | 0 | 1174.8 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 331.8 | True | 0 / 0 / 0 |
| `baseline` | 100 | 1 | 18 | 14 | 98.0 % | 10 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |
| `ber_1e-4` | 100 | 1 | 18 | 14 | 98.0 % | 10 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |
| `combined` | 100 | 1 | 18 | 14 | 92.8 % | 10 of 11 | 10 | 186.6 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |
| `endurance_drop` | 50 | 1 | 20 | 16 | 97.8 % | 4 of 10 | 4 | 869.0 | 25.0 | 0 | 874.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | None | True | 63 / 0 / 0 |
| `endurance_drop` | 100 | 1 | 18 | 14 | 99.4 % | 8 of 10 | 8 | 299.6 | 25.0 | 0 | 874.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 43 / 0 / 0 |
| `fail1` | 50 | 1 | 20 | 16 | 78.6 % | 9 of 10 | 9 | 209.1 | 25.01 | 0 | 1174.8 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 391.8 | True | 0 / 0 / 0 |
| `fail1` | 100 | 1 | 18 | 14 | 95.8 % | 10 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |
| `fail3` | 100 | 1 | 18 | 14 | 83.0 % | 10 of 10 | 10 | 193.0 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |
| `gcs_outage` | 100 | 1 | 18 | 14 | 94.1 % | 9 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |

With uavsim's take-off delays (first launch 20.25 s, later 7.3 s; the schedule plans 9 s):

| profile | `R_COMM` | seed | fleet | slots | connectivity | inside 10 s | found | appearance → detection (s) | closest pair (m) | separation violations | longest sortie (s) | overtime | flat | fence | collisions | interventions changing a command | early exits / battery short | chain first whole (s) | all home | hand-overs / withheld / double launches (step 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | 50 | 1 | 20 | 16 | 92.5 % | 9 of 10 | 9 | 209.1 | 25.01 | 0 | 1174.8 | 0 | 0 | 0 | 0 | 4 | 0 / 0 | 391.8 | True | 0 / 0 / 0 |
| `baseline` | 100 | 1 | 18 | 14 | 98.0 % | 10 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 67 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |
