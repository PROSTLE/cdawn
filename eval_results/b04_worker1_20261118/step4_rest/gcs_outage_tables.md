Step 1's six `gcs_outage` flights (varied windows, `../../w4_first_20261118/`):

Profile `gcs_outage`:

| `R_COMM` | seed | outage (s) | launches in outage: outage / baseline | all launches identical to baseline | turns missed / withheld | finds detected in outage | delivered after restore | delivered in priority order | delivery after restore (s) |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 1 | 1010.6–1100.6 | 2 / 2 | True | 0 / 0 | 0 | 0 | – () | – |
| 50 | 2 | 1012.8–1102.8 | 2 / 2 | True | 0 / 0 | 0 | 0 | – () | – |
| 50 | 3 | 1047.0–1137.0 | 1 / 1 | True | 0 / 0 | 0 | 0 | – () | – |
| 100 | 1 | 1010.6–1100.6 | 2 / 2 | True | 0 / 0 | 0 | 0 | – () | – |
| 100 | 2 | 1012.8–1102.8 | 2 / 2 | True | 0 / 0 | 1 | 1 | True (3) | 0.2 |
| 100 | 3 | 1047.0–1137.0 | 1 / 1 | True | 0 / 0 | 0 | 0 | – () | – |

Profile `gcs_outage_t300`:

| `R_COMM` | seed | outage (s) | launches in outage: outage / baseline | all launches identical to baseline | turns missed / withheld | finds detected in outage | delivered after restore | delivered in priority order | delivery after restore (s) |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 1 | 300.0–390.0 | 2 / 2 | True | 0 / 0 | 0 | 0 | – () | – |
| 50 | 2 | 300.0–390.0 | 2 / 2 | True | 0 / 0 | 1 | 1 | True (1) | 0.2 |
| 50 | 3 | 300.0–390.0 | 2 / 2 | True | 0 / 0 | 1 | 1 | True (1) | 0.2 |
| 100 | 1 | 300.0–390.0 | 1 / 1 | True | 0 / 0 | 2 | 2 | True (5, 3) | 0.2, 0.2 |
| 100 | 2 | 300.0–390.0 | 1 / 1 | True | 0 / 0 | 1 | 1 | True (1) | 0.2 |
| 100 | 3 | 300.0–390.0 | 1 / 1 | True | 0 / 0 | 1 | 1 | True (1) | 0.2 |

Profile `gcs_outage_t400`:

| `R_COMM` | seed | outage (s) | launches in outage: outage / baseline | all launches identical to baseline | turns missed / withheld | finds detected in outage | delivered after restore | delivered in priority order | delivery after restore (s) |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 1 | 400.0–490.0 | 2 / 2 | True | 0 / 0 | 1 | 1 | True (4) | 0.2 |
| 50 | 2 | 400.0–490.0 | 2 / 2 | True | 0 / 0 | 0 | 0 | – () | – |
| 50 | 3 | 400.0–490.0 | 2 / 2 | True | 0 / 0 | 3 | 3 | False (1, 4, 2) | 0.2, 0.2, 0.2 |
| 100 | 1 | 400.0–490.0 | 1 / 1 | True | 0 / 0 | 4 | 4 | False (5, 1, 4, 3) | 0.2, 0.2, 0.2, 0.2 |
| 100 | 2 | 400.0–490.0 | 1 / 1 | True | 0 / 0 | 2 | 2 | False (1, 2) | 0.2, 0.2 |
| 100 | 3 | 400.0–490.0 | 1 / 1 | True | 0 / 0 | 4 | 4 | False (1, 3, 4, 2) | 0.2, 0.2, 0.2, 0.2 |

Profile `gcs_outage_t500`:

| `R_COMM` | seed | outage (s) | launches in outage: outage / baseline | all launches identical to baseline | turns missed / withheld | finds detected in outage | delivered after restore | delivered in priority order | delivery after restore (s) |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 1 | 500.0–590.0 | 1 / 1 | True | 0 / 0 | 2 | 2 | True (5, 1) | 3.0, 38.2 |
| 50 | 2 | 500.0–590.0 | 1 / 1 | True | 0 / 0 | 1 | 1 | True (2) | 38.2 |
| 50 | 3 | 500.0–590.0 | 1 / 1 | True | 0 / 0 | 1 | 1 | True (3) | 3.2 |
| 100 | 1 | 500.0–590.0 | 2 / 2 | True | 0 / 0 | 1 | 1 | True (2) | 0.2 |
| 100 | 2 | 500.0–590.0 | 2 / 2 | True | 0 / 0 | 0 | 0 | – () | – |
| 100 | 3 | 500.0–590.0 | 2 / 2 | True | 0 / 0 | 0 | 0 | – () | – |

