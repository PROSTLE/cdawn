| R_COMM | profile | seeds | sites found 5439ba7 → v3 (worse / better on) | inside 10 s 5439ba7 → v3 (worse / better) | route to the mast 5439ba7 → v3 | link losses: reconnect 5439ba7 | reconnect v3 | takeovers v3 | closest pair 5439ba7 / v3 (m) | longest sortie v3 (s) | hard-constraint events 5439ba7 / v3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 75 | fail1 | 1–5 (5) | 8.20 → **8.20** (0 / 0) | 7.00 → **7.00** (0 / 0) | 0.824 → 0.823 | 5: 251–810 s (median 655) | 251–810 s (median 655) | 0 | 23.98 / 23.98 | 1174.4 | 0 / 0 |
| 75 | relay_loss | 1–5 (5) | 8.40 → **8.40** (0 / 0) | 5.40 → **5.40** (0 / 0) | 0.740 → 0.740 | 5: 844–908 s (median 874) | 844–908 s (median 874) | 0 | 22.90 / 22.90 | 1174.4 | 0 / 0 |
| 100 | fail1 | 1–5 (5) | 9.00 → **9.00** (0 / 0) | 6.60 → **7.00** (0 / 2) | 0.797 → 0.802 | 4: 301–695 s (median 622) | 301–695 s (median 622) | 0 | 24.97 / 24.97 | 1174.4 | 0 / 0 |
| 100 | relay_loss | 1–5 (5) | 9.00 → **9.00** (0 / 0) | 5.40 → **5.80** (0 / 2) | 0.725 → 0.731 | 5: 778–871 s (median 835) | 778–871 s (median 835) | 0 | 24.97 / 24.97 | 1174.4 | 0 / 0 |

Per seed, found/inside 5439ba7 → v3, link-loss reconnect s 5439ba7 → v3:
- R_COMM 75 fail1: s1 5/5 → 5/5 [472 → 472]; s2 10/9 → 10/9 [719 → 719]; s3 8/6 → 8/6 [810 → 810]; s4 10/9 → 10/9 [251 → 251]; s5 8/6 → 8/6 [655 → 655]
- R_COMM 75 relay_loss: s1 6/4 → 6/4 [908 → 908]; s2 10/8 → 10/8 [844 → 844]; s3 8/6 → 8/6 [872 → 872]; s4 10/4 → 10/4 [874 → 874]; s5 8/5 → 8/5 [904 → 904]
- R_COMM 100 fail1: s1 8/8 → 8/8; s2 9/5 → 9/6 [596 → 596]; s3 9/6 → 9/7 [647 → 647]; s4 10/8 → 10/8 [301 → 301]; s5 9/6 → 9/6 [695 → 695]
- R_COMM 100 relay_loss: s1 8/6 → 8/6 [871 → 871]; s2 10/5 → 10/6 [778 → 778]; s3 8/5 → 8/6 [835 → 835]; s4 10/6 → 10/6 [846 → 846]; s5 9/5 → 9/5 [786 → 786]

Takeovers (v3): drone, entry, ordered → launch, closest airborne neighbour per phase (m, drone, s):

no takeover flew
raw logs: 5439ba7 20/20, v3 20/20; 5439ba7 codes ['5439ba7'], v3 codes ['59239f8']
