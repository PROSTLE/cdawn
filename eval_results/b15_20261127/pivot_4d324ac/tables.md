# B15 twin tables, code 4d324ac (pivot line + outer search + lane fix), uavsim_forest_1000, fleet 24, seeds 1-10 (twin)

## main's 1 km band (km1000_20261123/batch_d470922) -> 4d324ac
| R_COMM | profile | seeds | sites found before -> after (min-max) | worse seeds | inside 10 s | route to the mast | detection latency p50 s | closest pair min (m) | longest sortie (s) | fence min (m) | hard events |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | baseline | 10 | 5.60 (3-10) -> 9.80 (9-10) | 0 | 3.50 -> 5.60 | 0.857 -> 0.797 | [('spawn_to_detect_mean_s', 278, 326)] | 25.01 -> 25.0 | 1174.6 | 21.99 | 0 -> 0 |
| 50 | fail1 | 10 | 5.30 (3-9) -> 9.70 (9-10) | 0 | 3.20 -> 5.10 | 0.829 -> 0.757 | [('spawn_to_detect_mean_s', 263, 367)] | 25.01 -> 25.0 | 1174.6 | 21.99 | 0 -> 0 |
| 100 | baseline | 10 | 5.60 (4-8) -> 9.80 (9-10) | 0 | 3.10 -> 6.60 | 0.908 -> 0.800 | [('spawn_to_detect_mean_s', 296, 320)] | 23.77 -> 23.81 | 1174.6 | 25.05 | 0 -> 0 |
| 100 | fail1 | 10 | 4.80 (2-7) -> 9.80 (9-10) | 0 | 3.10 -> 6.40 | 0.907 -> 0.781 | [('spawn_to_detect_mean_s', 256, 326)] | 23.77 -> 23.81 | 1174.6 | 25.05 | 0 -> 0 |

## v2 (530c928, two waves) -> 4d324ac
| R_COMM | profile | seeds | sites found before -> after (min-max) | worse seeds | inside 10 s | route to the mast | detection latency p50 s | closest pair min (m) | longest sortie (s) | fence min (m) | hard events |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | baseline | 10 | 10.00 (10-10) -> 9.80 (9-10) | 2 | 3.60 -> 5.60 | 0.760 -> 0.797 | [('spawn_to_detect_mean_s', 455, 326)] | 25.01 -> 25.0 | 1174.6 | 21.99 | 0 -> 0 |
| 50 | fail1 | 10 | 9.60 (6-10) -> 9.70 (9-10) | 3 | 3.30 -> 5.10 | 0.730 -> 0.757 | [('spawn_to_detect_mean_s', 463, 367)] | 25.01 -> 25.0 | 1174.6 | 21.99 | 0 -> 0 |
| 100 | baseline | 10 | 10.00 (10-10) -> 9.80 (9-10) | 2 | 3.40 -> 6.60 | 0.834 -> 0.800 | [('spawn_to_detect_mean_s', 399, 320)] | 23.35 -> 23.81 | 1174.6 | 25.05 | 0 -> 0 |
| 100 | fail1 | 10 | 9.20 (6-10) -> 9.80 (9-10) | 0 | 3.20 -> 6.40 | 0.819 -> 0.781 | [('spawn_to_detect_mean_s', 421, 326)] | 23.36 -> 23.81 | 1174.6 | 25.05 | 0 -> 0 |

## v3 (3e3bd89, B15-5 to B15-8 on the band) -> 4d324ac
| R_COMM | profile | seeds | sites found before -> after (min-max) | worse seeds | inside 10 s | route to the mast | detection latency p50 s | closest pair min (m) | longest sortie (s) | fence min (m) | hard events |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | baseline | 10 | 8.80 (8-10) -> 9.80 (9-10) | 0 | 3.40 -> 5.60 | 0.766 -> 0.797 | [('spawn_to_detect_mean_s', 433, 326)] | 25.01 -> 25.0 | 1174.6 | 21.99 | 0 -> 0 |
| 50 | fail1 | 10 | 8.80 (8-10) -> 9.70 (9-10) | 0 | 3.20 -> 5.10 | 0.746 -> 0.757 | [('spawn_to_detect_mean_s', 475, 367)] | 25.01 -> 25.0 | 1174.6 | 21.99 | 0 -> 0 |
| 100 | baseline | 10 | 10.00 (10-10) -> 9.80 (9-10) | 2 | 3.40 -> 6.60 | 0.838 -> 0.800 | [('spawn_to_detect_mean_s', 390, 320)] | 23.36 -> 23.81 | 1174.6 | 25.05 | 0 -> 0 |
| 100 | fail1 | 10 | 9.70 (9-10) -> 9.80 (9-10) | 1 | 3.00 -> 6.40 | 0.830 -> 0.781 | [('spawn_to_detect_mean_s', 438, 326)] | 23.36 -> 23.81 | 1174.6 | 25.05 | 0 -> 0 |

## v2 -> v3 (the band, before and after B15-5 to B15-8)
| R_COMM | profile | seeds | sites found before -> after (min-max) | worse seeds | inside 10 s | route to the mast | detection latency p50 s | closest pair min (m) | longest sortie (s) | fence min (m) | hard events |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | baseline | 10 | 10.00 (10-10) -> 8.80 (8-10) | 8 | 3.60 -> 3.40 | 0.760 -> 0.766 | [('spawn_to_detect_mean_s', 455, 433)] | 25.01 -> 25.01 | 1174.6 | 27.42 | 0 -> 0 |
| 50 | fail1 | 10 | 9.60 (6-10) -> 8.80 (8-10) | 7 | 3.30 -> 3.20 | 0.730 -> 0.746 | [('spawn_to_detect_mean_s', 463, 475)] | 25.01 -> 25.01 | 1174.6 | 27.42 | 0 -> 0 |
| 100 | baseline | 10 | 10.00 (10-10) -> 10.00 (10-10) | 0 | 3.40 -> 3.40 | 0.834 -> 0.838 | [('spawn_to_detect_mean_s', 399, 390)] | 23.35 -> 23.36 | 1174.6 | 26.2 | 0 -> 0 |
| 100 | fail1 | 10 | 9.20 (6-10) -> 9.70 (9-10) | 2 | 3.20 -> 3.00 | 0.819 -> 0.830 | [('spawn_to_detect_mean_s', 421, 438)] | 23.36 -> 23.36 | 1174.6 | 27.15 | 0 -> 0 |
