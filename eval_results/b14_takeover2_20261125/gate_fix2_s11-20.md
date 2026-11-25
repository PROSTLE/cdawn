| R_COMM | profile | seeds | sites found ref → v2 (worse / better on) | inside 10 s ref → v2 (worse / better) | route to the mast ref → v2 | link losses: reconnect ref | reconnect v2 | takeovers | closest pair v2 (m) | longest sortie v2 (s) | hard-constraint events ref / v2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | fail1 | 11–20 (10) | 8.00 → **8.00** (0 / 0) | 5.10 → **5.10** (0 / 0) | 0.768 → 0.774 | 7: 113–915 s (median 360) | 99–915 s (median 210) | 3 | 25.00 | 1174.4 | 0 / 0 |
| 50 | relay_loss | 11–20 (10) | 8.90 → **7.60** (5 / 0) | 4.10 → **4.60** (0 / 3) | 0.662 → 0.720 | 10: 866–927 s (median 894) | 61–915 s (median 644) | 5 | 25.00 | 1174.4 | 0 / 0 |
| 100 | relay_loss | 11–20 (10) | 9.20 → **9.30** (0 / 1) | 4.90 → **6.30** (0 / 7) | 0.682 → 0.757 | 10: 770–880 s (median 845) | 50–606 s (median 148) | 10 | 22.71 | 1174.6 | 0 / 0 |

Per seed, found/inside ref → v2, link-loss reconnect s ref → v2:
- R_COMM 50 fail1: s11 9/3 → 9/3; s12 7/7 → 7/7 [113 → 113]; s13 7/3 → 7/3; s14 7/7 → 7/7 [303 → 303]; s15 8/5 → 8/5 [467 → 210]; s16 5/2 → 5/2 [475 → 475]; s17 10/7 → 10/7 [915 → 915]; s18 9/7 → 9/7 [356 → 99]; s19 9/4 → 9/4; s20 9/6 → 9/6 [360 → 102]
- R_COMM 50 relay_loss: s11 9/3 → 4/3 [872 → 217]; s12 9/5 → 7/7 [927 → 193]; s13 7/2 → 7/2 [894 → 894]; s14 9/5 → 9/5 [895 → 895]; s15 8/4 → 7/5 [911 → 177]; s16 9/2 → 5/2 [919 → 422]; s17 10/7 → 10/7 [915 → 915]; s18 9/5 → 8/7 [874 → 61]; s19 9/4 → 9/4 [866 → 866]; s20 10/4 → 10/4 [878 → 878]
- R_COMM 100 relay_loss: s11 10/3 → 10/5 [880 → 203]; s12 10/5 → 10/9 [770 → 170]; s13 10/3 → 10/6 [844 → 97]; s14 8/4 → 8/4 [880 → 606]; s15 10/4 → 10/5 [845 → 168]; s16 8/3 → 9/3 [847 → 61]; s17 9/7 → 9/8 [786 → 128]; s18 10/7 → 10/9 [819 → 50]; s19 9/6 → 9/6 [851 → 577]; s20 8/7 → 8/8 [828 → 81]

Takeovers (v2): drone, entry, ordered → launch, closest airborne neighbour per phase (m, drone, s):
- R_COMM 50 fail1 s15: uav_18 over uav_12's entry 13, ordered 885 s, launch 889 s, join 969 s; takeoff_to_join 26.13 (uav_20, 937), on_entry 36.26 (uav_13, 1055), home_landing 25.60 (uav_3, 1352)
- R_COMM 50 fail1 s18: uav_18 over uav_12's entry 13, ordered 885 s, launch 889 s, join 969 s; takeoff_to_join 26.13 (uav_20, 937), on_entry 36.25 (uav_13, 1055), home_landing 25.60 (uav_3, 1352)
- R_COMM 50 fail1 s20: uav_18 over uav_13's entry 14, ordered 967 s, launch 980 s, join 1049 s; takeoff_to_join 26.02 (uav_7, 1012), on_entry 36.27 (uav_14, 1335), home_landing 27.27 (uav_14, 1770)
- R_COMM 50 relay_loss s11: uav_18 over uav_17's entry 18, ordered 879 s, launch 889 s, join 940 s; takeoff_to_join 25.08 (uav_20, 928), on_entry 36.20 (uav_0, 1616), home_landing 37.00 (uav_13, 1748)
- R_COMM 50 relay_loss s12: uav_18 over uav_0's entry 19, ordered 879 s, launch 889 s, join 935 s; takeoff_to_join 25.03 (uav_20, 927), on_entry 36.26 (uav_1, 1335), home_landing 26.95 (uav_14, 1823)
- R_COMM 50 relay_loss s15: uav_18 over uav_0's entry 19, ordered 885 s, launch 889 s, join 935 s; takeoff_to_join 25.03 (uav_20, 927), on_entry 36.23 (uav_1, 1616), home_landing 26.95 (uav_14, 1823)
- R_COMM 50 relay_loss s16: uav_18 over uav_15's entry 16, ordered 885 s, launch 889 s, join 950 s; takeoff_to_join 25.29 (uav_20, 929), on_entry 36.27 (uav_16, 1336), home_landing 25.04 (uav_1, 1845)
- R_COMM 50 relay_loss s18: uav_18 over uav_1's entry 20, ordered 885 s, launch 889 s, join 931 s; takeoff_to_join 25.00 (uav_20, 927), on_entry 28.12 (uav_8, 1069), home_landing 26.38 (uav_16, 1896)
- R_COMM 100 relay_loss s11: uav_20 over uav_1's entry 16, ordered 869 s, launch 879 s, join 938 s; takeoff_to_join 25.46 (uav_5, 902), on_entry 47.74 (uav_2, 1295), home_landing 26.01 (uav_3, 1721)
- R_COMM 100 relay_loss s12: uav_20 over uav_0's entry 15, ordered 869 s, launch 873 s, join 927 s; takeoff_to_join 25.17 (uav_5, 901), on_entry 47.74 (uav_13, 1295), home_landing 25.30 (uav_23, 2240)
- R_COMM 100 relay_loss s13: uav_22 over uav_3's entry 18, ordered 971 s, launch 978 s, join 1027 s; takeoff_to_join 25.52 (uav_6, 1008), on_entry 25.46 (uav_1, 1721), home_landing 25.81 (uav_1, 1991)
- R_COMM 100 relay_loss s14: uav_23 over uav_4's entry 19, ordered 1503 s, launch 1511 s, join 1608 s; takeoff_to_join 34.88 (uav_10, 1511), on_entry 36.08 (uav_1, 1724), home_landing 25.68 (uav_0, 2074)
- R_COMM 100 relay_loss s15: uav_20 over uav_1's entry 16, ordered 875 s, launch 879 s, join 938 s; takeoff_to_join 25.46 (uav_5, 902), on_entry 47.75 (uav_2, 1296), home_landing 26.01 (uav_3, 1721)
- R_COMM 100 relay_loss s16: uav_22 over uav_12's entry 13, ordered 545 s, launch 548 s, join 597 s; takeoff_to_join 25.46 (uav_1, 561), on_entry 47.72 (uav_13, 1296), home_landing 25.71 (uav_16, 1934)
- R_COMM 100 relay_loss s17: uav_22 over uav_2's entry 17, ordered 969 s, launch 978 s, join 1037 s; takeoff_to_join 25.00 (uav_3, 1025), on_entry 31.61 (uav_1, 1718), home_landing 31.16 (uav_0, 1876)
- R_COMM 100 relay_loss s18: uav_20 over uav_2's entry 17, ordered 885 s, launch 888 s, join 932 s; takeoff_to_join 25.46 (uav_5, 910), on_entry 31.61 (uav_1, 1718), home_landing 36.35 (uav_0, 1876)
- R_COMM 100 relay_loss s19: uav_23 over uav_4's entry 19, ordered 1501 s, launch 1511 s, join 1608 s; takeoff_to_join 35.79 (uav_10, 1511), on_entry 36.08 (uav_1, 1724), home_landing 25.68 (uav_0, 2074)
- R_COMM 100 relay_loss s20: uav_22 over uav_3's entry 18, ordered 967 s, launch 978 s, join 1027 s; takeoff_to_join 25.47 (uav_6, 1008), on_entry 25.46 (uav_1, 1721), home_landing 25.80 (uav_1, 1991)

closest any takeover drone came to another airborne drone: 25.00 m
raw logs: ref 60/60, v2 30/30; ref codes ['5439ba7'], v2 codes ['d955a9e']
unpaired: [(50.0, 'fail3', 11), (50.0, 'fail3', 12), (50.0, 'fail3', 13), (50.0, 'fail3', 14), (50.0, 'fail3', 15), (50.0, 'fail3', 16), (50.0, 'fail3', 17), (50.0, 'fail3', 18), (50.0, 'fail3', 19), (50.0, 'fail3', 20), (100.0, 'fail1', 11), (100.0, 'fail1', 12), (100.0, 'fail1', 13), (100.0, 'fail1', 14), (100.0, 'fail1', 15), (100.0, 'fail1', 16), (100.0, 'fail1', 17), (100.0, 'fail1', 18), (100.0, 'fail1', 19), (100.0, 'fail1', 20), (100.0, 'fail3', 11), (100.0, 'fail3', 12), (100.0, 'fail3', 13), (100.0, 'fail3', 14), (100.0, 'fail3', 15), (100.0, 'fail3', 16), (100.0, 'fail3', 17), (100.0, 'fail3', 18), (100.0, 'fail3', 19), (100.0, 'fail3', 20)]
