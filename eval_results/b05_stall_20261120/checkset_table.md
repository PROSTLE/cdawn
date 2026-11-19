| profile | `R_COMM` | seed | fleet | slots | connectivity | inside 10 s | found | appearance → detection (s) | closest pair (m) | separation violations | longest sortie (s) | overtime | flat | fence | collisions | interventions changing a command | early exits / battery short | chain first whole (s) | all home | hand-overs / withheld / double launches (step 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | 50 | 1 | 19 | 15 | 93.4 % | 10 of 10 | 10 | 235.0 | 25.0 | 0 | 1174.6 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 367.8 | True | 0 / 0 / 0 |
| `baseline` | 75 | 1 | 18 | 14 | 96.5 % | 10 of 10 | 10 | 200.6 | 25.02 | 0 | 1174.8 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 331.8 | True | 0 / 0 / 0 |
| `baseline` | 100 | 1 | 18 | 14 | 98.0 % | 10 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |
| `ber_1e-4` | 100 | 1 | 18 | 14 | 98.0 % | 10 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |
| `combined` | 100 | 1 | 18 | 14 | 92.8 % | 10 of 11 | 10 | 186.6 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | False | 0 / 0 / 0 |
| `endurance_drop` | 50 | 1 | 19 | 15 | 96.2 % | 5 of 10 | 5 | 301.8 | 25.0 | 0 | 874.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | None | True | 56 / 0 / 0 |
| `endurance_drop` | 100 | 1 | 18 | 14 | 98.6 % | 9 of 10 | 9 | 267.1 | 25.01 | 0 | 874.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 43 / 0 / 0 |
| `fail1` | 50 | 1 | 19 | 15 | 75.0 % | 9 of 10 | 10 | 235.0 | 25.0 | 0 | 1174.6 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 367.8 | True | 0 / 0 / 0 |
| `fail1` | 100 | 1 | 18 | 14 | 95.8 % | 10 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |
| `fail3` | 100 | 1 | 18 | 14 | 83.0 % | 10 of 10 | 10 | 193.0 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | False | 0 / 0 / 0 |
| `gcs_outage` | 100 | 1 | 18 | 14 | 94.1 % | 9 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |

With uavsim's take-off delays (first launch 20.25 s, later 7.3 s; the schedule plans 9 s):

| profile | `R_COMM` | seed | fleet | slots | connectivity | inside 10 s | found | appearance → detection (s) | closest pair (m) | separation violations | longest sortie (s) | overtime | flat | fence | collisions | interventions changing a command | early exits / battery short | chain first whole (s) | all home | hand-overs / withheld / double launches (step 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | 50 | 1 | 19 | 15 | 93.4 % | 10 of 10 | 10 | 235.0 | 25.0 | 0 | 1174.6 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 367.8 | True | 0 / 0 / 0 |
| `baseline` | 100 | 1 | 18 | 14 | 98.0 % | 10 of 10 | 10 | 184.7 | 25.01 | 0 | 1174.4 | 0 | 0 | 0 | 0 | 64 | 0 / 0 | 315.8 | True | 0 / 0 / 0 |

F2's drops (T_MAX_BATTERY to 15 min during rotation; f2_try2: 3 / 3 / 4 / 5 flat, 1 overtime, given up on purpose):

| profile | `R_COMM` | seed | fleet | slots | connectivity | inside 10 s | found | appearance → detection (s) | closest pair (m) | separation violations | longest sortie (s) | overtime | flat | fence | collisions | interventions changing a command | early exits / battery short | chain first whole (s) | all home | hand-overs / withheld / double launches (step 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `drop_rot1200` | 50 | 1 | 19 | 15 | 94.0 % | 9 of 10 | 9 | 258.3 | 23.38 | 0 | 1054.2 | 0 | 0 | 0 | 0 | 64 | 0 / 4 | 367.8 | False | 0 / 0 / 0 |
| `drop_rot1200` | 100 | 1 | 18 | 14 | 98.4 % | 9 of 10 | 9 | 204.0 | 25.02 | 0 | 1069.2 | 0 | 0 | 0 | 0 | 1 | 0 / 4 | 315.8 | False | 0 / 0 / 0 |
| `drop_rot900` | 50 | 1 | 19 | 15 | 88.5 % | 8 of 10 | 9 | 258.3 | 25.01 | 0 | 866.8 | 0 | 0 | 0 | 0 | 0 | 0 / 3 | 367.8 | False | 25 / 0 / 0 |
| `drop_rot900` | 100 | 1 | 18 | 14 | 97.8 % | 10 of 10 | 10 | 186.0 | 25.02 | 0 | 874.4 | 0 | 0 | 0 | 0 | 0 | 0 / 3 | 315.8 | False | 30 / 0 / 0 |
