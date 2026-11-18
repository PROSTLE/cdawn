# Today's code (`487ddea`) with every landing slowed in the twin's physics only (twin, seed 1, `baseline`)

`fly_slowland.py` adds `REVIEW_LAND_EXTRA_S` seconds of position hold over the pad at the hand-off height; the schedule
still plans `apron.landing_budget_s` 36.5 s. Twin landings are 22.3–31.7 s from the descent start with no slowing (worker,
`landing_times_f3.txt`), so +11 s puts the slowest at about 42.4 s, past the analyser's 36.8 s at `R_COMM` 50 (`apron_slack.txt`).

| extra s | `R_COMM` | closest pair m | separation violations | collisions | flat | overtime | longest sortie s | command changes (by state) | all home | found |
|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 50 | 25.01 | 0 | 0 | 0 | 0 | 1180.8 | 0 {} | True | 9 |
| 11 | 50 | 25.01 | 0 | 0 | 0 | 0 | 1185.8 | 54 {'takeoff': 54} | True | 9 |
| 11 | 75 | 25.02 | 0 | 0 | 0 | 0 | 1185.8 | 0 {} | True | 10 |
| 11 | 100 | 25.01 | 0 | 0 | 0 | 0 | 1185.4 | 0 {} | True | 10 |

No hard-constraint event: at `R_COMM` 50 with +11 s the safety layer acts on the drones taking off (54 command changes);
with +6 s nothing interacts. The analyser's 36.8 s is a conservative margin, not a breach point, in the twin. In `uavsim`
the safety layer cannot act before the autopilot hands a take-off over: brief B09's flight 3 measures the landings.
