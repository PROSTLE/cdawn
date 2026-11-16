# Is brief B08's first flight flyable? The conveyor in the twin with a small fleet (2026-11-17, macOS arm64, `a3af7d1`)

    python eval_results/b02_review4_20261117/small_fleet/fly_small.py --fleet <n> --rcomm 100 --tmax-min <m> --duration 1500

`uavsim_forest_500`, `policy.mode: conveyor`, seed 1, no disturbance, 1500 s. No collision, fence exit, flat battery or overtime sortie in any.
With 4 drones the analyser finds no line at any setting, with 6 or 8 none at `R_COMM` 50 (`formation.design`: reason `fleet`).

| fleet | `T_MAX_BATTERY` (min) | slots (link + search) | period (s) | width covered | connectivity | closest pair (m) | separation violations | longest sortie (s) | sorties | found |
|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 20 | 5 (4 + 1) | 214.9 | 11.5 % | 99.9 % | 25.76 | 0 | 1165.2 | 10 | 2 of 9 |
| 8 | 10 | 5 (4 + 1) | 86.0 | 11.5 % | 99.7 % | 25.02 | 0 | 565.4 | 19 | 2 of 9 |
| 8 | 20 | 6 (4 + 2) | 178.5 | 22.1 % | 100.0 % | 24.88 | 0 | 1150.0 | 12 | 3 of 9 |
