| R_COMM | profile | seeds | sites found ref → v2 (worse / better on) | inside 10 s ref → v2 (worse / better) | route to the mast ref → v2 | link losses: reconnect ref | reconnect v2 | takeovers | closest pair v2 (m) | longest sortie v2 (s) | hard-constraint events ref / v2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | fail1 | 1–10 (10) | 8.50 → **8.40** (1 / 0) | 5.00 → **5.10** (0 / 1) | 0.771 → 0.777 | 7: 159–850 s (median 566) | 159–850 s (median 505) | 3 | 25.00 | 1174.6 | 0 / 0 |
| 50 | relay_loss | 1–10 (10) | 8.50 → **8.30** (2 / 0) | 3.10 → **3.60** (0 / 3) | 0.629 → 0.651 | 10: 872–936 s (median 892) | 274–936 s (median 880) | 4 | 25.00 | 1174.6 | 0 / 0 |
| 100 | fail1 | 2–7 (6) | 9.83 → **9.83** (0 / 0) | 6.00 → **6.67** (0 / 1) | 0.749 → 0.767 | 5: 72–786 s (median 596) | 72–596 s (median 107) | 4 | 22.77 | 1174.4 | 0 / 0 |
| 100 | relay_loss | 1–10 (10) | 9.70 → **9.80** (0 / 1) | 5.30 → **6.70** (0 / 7) | 0.684 → 0.754 | 10: 760–874 s (median 817) | 55–600 s (median 82) | 10 | 22.77 | 1174.6 | 0 / 0 |

Per seed, found/inside ref → v2, link-loss reconnect s ref → v2:
- R_COMM 50 fail1: s1 8/5 → 8/5; s2 10/3 → 10/3 [736 → 736]; s3 7/3 → 7/3 [850 → 850]; s4 8/5 → 8/5 [337 → 337]; s5 7/1 → 6/2 [811 → 314]; s6 10/7 → 10/7; s7 8/5 → 8/5 [159 → 159]; s8 10/8 → 10/8; s9 9/7 → 9/7 [566 → 505]; s10 8/6 → 8/6 [412 → 557]
- R_COMM 50 relay_loss: s1 8/4 → 8/4 [886 → 886]; s2 10/3 → 10/3 [884 → 884]; s3 7/3 → 7/3 [924 → 924]; s4 9/3 → 8/4 [929 → 274]; s5 7/1 → 6/2 [885 → 308]; s6 9/1 → 9/4 [872 → 455]; s7 8/3 → 8/3 [898 → 322]; s8 10/4 → 10/4 [877 → 877]; s9 9/6 → 9/6 [936 → 936]; s10 8/3 → 8/3 [930 → 930]
- R_COMM 100 fail1: s2 10/5 → 10/5 [596 → 596]; s3 9/6 → 9/6 [647 → 572]; s4 10/8 → 10/8 [301 → 107]; s5 10/5 → 10/9 [786 → 84]; s6 10/7 → 10/7; s7 10/5 → 10/5 [72 → 72]
- R_COMM 100 relay_loss: s1 10/5 → 10/6 [871 → 597]; s2 10/5 → 10/5 [760 → 600]; s3 8/5 → 9/6 [835 → 561]; s4 10/5 → 10/8 [846 → 78]; s5 10/5 → 10/9 [786 → 84]; s6 10/5 → 10/7 [874 → 69]; s7 10/5 → 10/6 [799 → 95]; s8 10/8 → 10/8 [827 → 80]; s9 9/6 → 9/6 [807 → 55]; s10 10/4 → 10/6 [806 → 62]

Takeovers (v2): drone, entry, ordered → launch, closest airborne neighbour per phase (m, drone, s):
- R_COMM 50 fail1 s5: uav_18 over uav_15's entry 16, ordered 883 s, launch 889 s, join 950 s; takeoff_to_join 25.29 (uav_20, 929), on_entry 36.22 (uav_14, 1055), home_landing 25.04 (uav_1, 1845)
- R_COMM 50 fail1 s9: uav_18 over uav_15's entry 16, ordered 1299 s, launch 1302 s, join 1387 s; takeoff_to_join 25.53 (uav_6, 1341), on_entry 46.65 (uav_14, 1454), home_landing 26.71 (uav_0, 1845)
- R_COMM 50 fail1 s10: uav_18 over uav_14's entry 15, ordered 1307 s, launch 1310 s, join 1405 s; takeoff_to_join 25.44 (uav_6, 1349), on_entry 47.44 (uav_15, 1453), home_landing 25.20 (uav_1, 1893)
- R_COMM 50 relay_loss s4: uav_18 over uav_17's entry 18, ordered 883 s, launch 889 s, join 940 s; takeoff_to_join 25.05 (uav_20, 928), on_entry 36.21 (uav_0, 1617), home_landing 37.00 (uav_13, 1748)
- R_COMM 50 relay_loss s5: uav_18 over uav_16's entry 17, ordered 883 s, launch 889 s, join 945 s; takeoff_to_join 25.05 (uav_2, 924), on_entry 36.24 (uav_15, 1055), home_landing 25.80 (uav_3, 1629)
- R_COMM 50 relay_loss s6: uav_18 over uav_14's entry 15, ordered 877 s, launch 889 s, join 957 s; takeoff_to_join 25.52 (uav_20, 931), on_entry 36.26 (uav_13, 1055), home_landing 25.80 (uav_6, 2289)
- R_COMM 50 relay_loss s7: uav_18 over uav_16's entry 17, ordered 881 s, launch 889 s, join 945 s; takeoff_to_join 25.05 (uav_2, 924), on_entry 36.26 (uav_17, 1055), home_landing 25.80 (uav_3, 1629)
- R_COMM 100 fail1 s2: uav_23 over uav_1's entry 16, ordered 1503 s, launch 1511 s, join 1625 s; takeoff_to_join 35.40 (uav_10, 1511), on_entry 48.88 (uav_2, 1700), home_landing 25.71 (uav_3, 1721)
- R_COMM 100 fail1 s3: uav_23 over uav_2's entry 17, ordered 1499 s, launch 1511 s, join 1620 s; takeoff_to_join 34.85 (uav_10, 1511), on_entry 31.61 (uav_1, 1718), home_landing 29.03 (uav_0, 1876)
- R_COMM 100 fail1 s4: uav_22 over uav_8's entry 9, ordered 683 s, launch 686 s, join 781 s; takeoff_to_join 27.82 (uav_1, 686), on_entry 47.73 (uav_7, 880), home_landing 25.03 (uav_6, 1173)
- R_COMM 100 fail1 s5: uav_22 over uav_13's entry 14, ordered 663 s, launch 674 s, join 726 s; takeoff_to_join 25.87 (uav_1, 681), on_entry 47.73 (uav_0, 1295), home_landing 25.08 (uav_11, 1627)
- R_COMM 100 relay_loss s1: uav_23 over uav_4's entry 19, ordered 1501 s, launch 1511 s, join 1608 s; takeoff_to_join 34.88 (uav_10, 1511), on_entry 36.08 (uav_1, 1724), home_landing 25.68 (uav_0, 2074)
- R_COMM 100 relay_loss s2: uav_23 over uav_3's entry 18, ordered 1503 s, launch 1511 s, join 1614 s; takeoff_to_join 35.40 (uav_10, 1511), on_entry 25.46 (uav_1, 1721), home_landing 25.02 (uav_1, 1991)
- R_COMM 100 relay_loss s3: uav_23 over uav_4's entry 19, ordered 1499 s, launch 1511 s, join 1608 s; takeoff_to_join 34.85 (uav_10, 1511), on_entry 36.08 (uav_1, 1724), home_landing 25.68 (uav_0, 2074)
- R_COMM 100 relay_loss s4: uav_22 over uav_0's entry 15, ordered 683 s, launch 686 s, join 741 s; takeoff_to_join 25.03 (uav_3, 725), on_entry 40.75 (uav_5, 871), home_landing 25.68 (uav_1, 1964)
- R_COMM 100 relay_loss s5: uav_22 over uav_13's entry 14, ordered 663 s, launch 674 s, join 726 s; takeoff_to_join 25.87 (uav_1, 681), on_entry 47.73 (uav_0, 1295), home_landing 25.08 (uav_11, 1627)
- R_COMM 100 relay_loss s6: uav_22 over uav_12's entry 13, ordered 517 s, launch 520 s, join 576 s; takeoff_to_join 25.46 (uav_1, 543), on_entry 47.73 (uav_11, 1296), home_landing 25.70 (uav_16, 1934)
- R_COMM 100 relay_loss s7: uav_22 over uav_13's entry 14, ordered 661 s, launch 674 s, join 726 s; takeoff_to_join 25.89 (uav_1, 681), on_entry 47.72 (uav_12, 1295), home_landing 25.08 (uav_10, 1624)
- R_COMM 100 relay_loss s8: uav_22 over uav_3's entry 18, ordered 967 s, launch 978 s, join 1027 s; takeoff_to_join 25.45 (uav_6, 1008), on_entry 25.46 (uav_1, 1721), home_landing 25.81 (uav_1, 1991)
- R_COMM 100 relay_loss s9: uav_20 over uav_2's entry 17, ordered 899 s, launch 902 s, join 947 s; takeoff_to_join 25.46 (uav_5, 919), on_entry 31.62 (uav_1, 1718), home_landing 36.48 (uav_0, 1876)
- R_COMM 100 relay_loss s10: uav_22 over uav_3's entry 18, ordered 977 s, launch 980 s, join 1029 s; takeoff_to_join 26.84 (uav_6, 1002), on_entry 25.46 (uav_1, 1721), home_landing 25.80 (uav_1, 1991)

closest any takeover drone came to another airborne drone: 25.02 m
raw logs: ref 60/60, v2 36/36; ref codes ['5439ba7'], v2 codes ['d955a9e']
unpaired: [(50.0, 'fail3', 1), (50.0, 'fail3', 2), (50.0, 'fail3', 3), (50.0, 'fail3', 4), (50.0, 'fail3', 5), (50.0, 'fail3', 6), (50.0, 'fail3', 7), (50.0, 'fail3', 8), (50.0, 'fail3', 9), (50.0, 'fail3', 10), (100.0, 'fail1', 1), (100.0, 'fail1', 8), (100.0, 'fail1', 9), (100.0, 'fail1', 10), (100.0, 'fail3', 1), (100.0, 'fail3', 2), (100.0, 'fail3', 3), (100.0, 'fail3', 4), (100.0, 'fail3', 5), (100.0, 'fail3', 6), (100.0, 'fail3', 7), (100.0, 'fail3', 8), (100.0, 'fail3', 9), (100.0, 'fail3', 10)]
