| R_COMM | profile | seeds | sites found ref → v2 (worse / better on) | inside 10 s ref → v2 (worse / better) | route to the mast ref → v2 | link losses: reconnect ref | reconnect v2 | takeovers | closest pair v2 (m) | longest sortie v2 (s) | hard-constraint events ref / v2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | fail1 | 1–10 (10) | 8.50 → **8.40** (1 / 0) | 5.00 → **5.10** (0 / 1) | 0.771 → 0.792 | 7: 159–850 s (median 566) | 159–850 s (median 337) | 4 | 25.00 | 1174.6 | 0 / 0 |
| 50 | fail3 | 1–10 (10) | 7.80 → **7.80** (0 / 0) | 3.90 → **4.20** (0 / 1) | 0.707 → 0.727 | 20: 159–877 s (median 724) | 159–877 s (median 566) | 1 | 25.00 | 1174.6 | 0 / 0 |
| 50 | relay_loss | 1–10 (10) | 8.50 → **8.40** (2 / 1) | 3.10 → **4.00** (0 / 4) | 0.629 → 0.704 | 10: 872–936 s (median 892) | 238–936 s (median 880) | 4 | 25.00 | 1174.6 | 0 / 0 |
| 100 | fail1 | 1–10 (10) | 9.80 → **9.80** (0 / 0) | 6.30 → **6.70** (0 / 1) | 0.759 → 0.779 | 7: 72–786 s (median 541) | 72–596 s (median 107) | 6 | 22.77 | 1174.6 | 0 / 0 |
| 100 | fail3 | 1–10 (10) | 9.70 → **9.50** (2 / 0) | 5.80 → **6.20** (0 / 3) | 0.730 → 0.754 | 16: 72–1011 s (median 626) | 72–1011 s (median 324) | 10 | 22.77 | 1174.6 | 0 / 0 |
| 100 | relay_loss | 1–10 (10) | 9.70 → **9.80** (0 / 1) | 5.30 → **6.70** (0 / 7) | 0.684 → 0.761 | 10: 760–874 s (median 817) | 55–600 s (median 82) | 10 | 22.77 | 1174.6 | 0 / 0 |

Per seed, found/inside ref → v2, link-loss reconnect s ref → v2:
- R_COMM 50 fail1: s1 8/5 → 8/5; s2 10/3 → 10/3 [736 → 736]; s3 7/3 → 7/3 [850 → 850]; s4 8/5 → 8/5 [337 → 276]; s5 7/1 → 6/2 [811 → 277]; s6 10/7 → 10/7; s7 8/5 → 8/5 [159 → 159]; s8 10/8 → 10/8; s9 9/7 → 9/7 [566 → 414]; s10 8/6 → 8/6 [412 → 337]
- R_COMM 50 fail3: s1 7/4 → 7/4 [812 → 812]; s2 7/3 → 7/3 [736 → 736]; s3 7/3 → 7/3 [776/776 → 776/776]; s4 8/5 → 8/5 [263/263/263 → 263/263/263]; s5 6/1 → 6/1 [811/811/811 → 811/811/811]; s6 8/2 → 8/5 [724/724 → 502/502]; s7 8/5 → 8/5 [159/159 → 159/159]; s8 10/4 → 10/4 [877/877 → 877/877]; s9 9/7 → 9/7 [566/566 → 566/566]; s10 8/5 → 8/5 [412/412 → 412/412]
- R_COMM 50 relay_loss: s1 8/4 → 8/4 [886 → 886]; s2 10/3 → 10/3 [884 → 884]; s3 7/3 → 7/3 [924 → 924]; s4 9/3 → 8/5 [929 → 238]; s5 7/1 → 6/2 [885 → 272]; s6 9/1 → 10/6 [872 → 417]; s7 8/3 → 8/4 [898 → 285]; s8 10/4 → 10/4 [877 → 877]; s9 9/6 → 9/6 [936 → 936]; s10 8/3 → 8/3 [930 → 930]
- R_COMM 100 fail1: s1 10/7 → 10/7; s2 10/5 → 10/5 [596 → 596]; s3 9/6 → 9/6 [647 → 146]; s4 10/8 → 10/8 [301 → 107]; s5 10/5 → 10/9 [786 → 84]; s6 10/7 → 10/7; s7 10/5 → 10/5 [72 → 72]; s8 10/8 → 10/8; s9 9/6 → 9/6 [541 → 79]; s10 10/6 → 10/6 [414 → 109]
- R_COMM 100 fail3: s1 10/7 → 10/7 [598 → 598]; s2 10/5 → 10/7 [596 → 265]; s3 9/6 → 9/6 [653/653 → 647/647]; s4 10/9 → 9/9 [301/301/301 → 301/301/301]; s5 9/6 → 9/7 [786/786 → 212/212]; s6 10/2 → 10/2 [1011 → 1011]; s7 10/6 → 10/6 [72 → 72]; s8 10/7 → 10/7 [748 → 90]; s9 9/6 → 8/7 [541/541 → 347/347]; s10 10/4 → 10/4 [1006/1006 → 1006/1006]
- R_COMM 100 relay_loss: s1 10/5 → 10/6 [871 → 597]; s2 10/5 → 10/5 [760 → 600]; s3 8/5 → 9/6 [835 → 128]; s4 10/5 → 10/8 [846 → 78]; s5 10/5 → 10/9 [786 → 84]; s6 10/5 → 10/7 [874 → 69]; s7 10/5 → 10/6 [799 → 95]; s8 10/8 → 10/8 [827 → 80]; s9 9/6 → 9/6 [807 → 55]; s10 10/4 → 10/6 [806 → 62]

Takeovers (v2): drone, entry, ordered → launch, closest airborne neighbour per phase (m, drone, s):
- R_COMM 50 fail1 s4: uav_20 over uav_9's entry 10, ordered 843 s, launch 853 s, join 942 s; takeoff_to_join 25.46 (uav_5, 873), on_entry 36.21 (uav_10, 1054), home_landing 25.07 (uav_19, 1148)
- R_COMM 50 fail1 s5: uav_20 over uav_15's entry 16, ordered 843 s, launch 853 s, join 914 s; takeoff_to_join 25.17 (uav_2, 887), on_entry 36.26 (uav_14, 1055), home_landing 26.39 (uav_10, 1597)
- R_COMM 50 fail1 s9: uav_18 over uav_15's entry 16, ordered 1219 s, launch 1224 s, join 1300 s; takeoff_to_join 26.83 (uav_10, 1244), on_entry 36.27 (uav_16, 1335), home_landing 26.71 (uav_0, 1845)
- R_COMM 50 fail1 s10: uav_18 over uav_14's entry 15, ordered 1217 s, launch 1224 s, join 1304 s; takeoff_to_join 26.84 (uav_10, 1244), on_entry 36.25 (uav_13, 1335), home_landing 25.20 (uav_1, 1893)
- R_COMM 50 fail3 s6: uav_20 over uav_12's entry 13, ordered 847 s, launch 853 s, join 928 s; takeoff_to_join 25.29 (uav_2, 887), on_entry 36.23 (uav_11, 1055), home_landing 25.04 (uav_3, 1352)
- R_COMM 50 relay_loss s4: uav_20 over uav_17's entry 18, ordered 843 s, launch 853 s, join 904 s; takeoff_to_join 25.02 (uav_1, 892), on_entry 36.21 (uav_0, 1616), home_landing 27.27 (uav_0, 2066)
- R_COMM 50 relay_loss s5: uav_20 over uav_16's entry 17, ordered 843 s, launch 853 s, join 909 s; takeoff_to_join 25.27 (uav_1, 892), on_entry 36.24 (uav_17, 1055), home_landing 25.91 (uav_2, 1626)
- R_COMM 50 relay_loss s6: uav_20 over uav_14's entry 15, ordered 847 s, launch 853 s, join 918 s; takeoff_to_join 25.02 (uav_2, 887), on_entry 36.27 (uav_15, 1335), home_landing 25.20 (uav_1, 1893)
- R_COMM 50 relay_loss s7: uav_20 over uav_16's entry 17, ordered 841 s, launch 853 s, join 909 s; takeoff_to_join 25.27 (uav_1, 892), on_entry 36.26 (uav_17, 1055), home_landing 25.90 (uav_2, 1626)
- R_COMM 100 fail1 s2: uav_23 over uav_1's entry 16, ordered 1503 s, launch 1511 s, join 1625 s; takeoff_to_join 35.40 (uav_10, 1511), on_entry 48.88 (uav_2, 1700), home_landing 25.71 (uav_3, 1721)
- R_COMM 100 fail1 s3: uav_22 over uav_2's entry 17, ordered 1119 s, launch 1128 s, join 1197 s; takeoff_to_join 27.19 (uav_6, 1136), on_entry 31.62 (uav_1, 1718), home_landing 31.20 (uav_0, 1876)
- R_COMM 100 fail1 s4: uav_22 over uav_8's entry 9, ordered 683 s, launch 686 s, join 781 s; takeoff_to_join 27.82 (uav_1, 686), on_entry 47.73 (uav_7, 880), home_landing 25.03 (uav_6, 1173)
- R_COMM 100 fail1 s5: uav_22 over uav_13's entry 14, ordered 663 s, launch 674 s, join 726 s; takeoff_to_join 25.87 (uav_1, 681), on_entry 47.73 (uav_0, 1295), home_landing 25.08 (uav_11, 1627)
- R_COMM 100 fail1 s9: uav_20 over uav_13's entry 14, ordered 899 s, launch 902 s, join 971 s; takeoff_to_join 25.04 (uav_0, 959), on_entry 47.73 (uav_0, 1296), home_landing 26.52 (uav_10, 1624)
- R_COMM 100 fail1 s10: uav_22 over uav_12's entry 13, ordered 977 s, launch 980 s, join 1077 s; takeoff_to_join 25.13 (uav_4, 1018), on_entry 47.72 (uav_11, 1296), home_landing 25.71 (uav_16, 1934)
- R_COMM 100 fail3 s2: uav_22 over uav_1's entry 16, ordered 1223 s, launch 1236 s, join 1297 s; takeoff_to_join 25.80 (uav_15, 1272), on_entry 48.89 (uav_2, 1700), home_landing 25.01 (uav_16, 2256)
- R_COMM 100 fail3 s3: uav_22 over uav_3's entry 18, ordered 1119 s, launch 1128 s, join 1188 s; takeoff_to_join 27.19 (uav_6, 1136), on_entry 25.46 (uav_1, 1721), home_landing 25.81 (uav_1, 1991)
- R_COMM 100 fail3 s4: uav_22 over uav_9's entry 10, ordered 683 s, launch 686 s, join 781 s; takeoff_to_join 25.44 (uav_3, 725), on_entry 47.77 (uav_10, 880), home_landing 25.97 (uav_3, 1830)
- R_COMM 100 fail3 s5: uav_20 over uav_8's entry 9, ordered 775 s, launch 783 s, join 858 s; takeoff_to_join 31.09 (uav_4, 813), on_entry 47.75 (uav_9, 879), home_landing 25.17 (uav_9, 1426)
- R_COMM 100 fail3 s5: uav_22 over uav_13's entry 14, ordered 663 s, launch 674 s, join 726 s; takeoff_to_join 25.87 (uav_1, 681), on_entry 47.73 (uav_0, 1295), home_landing 25.08 (uav_11, 1627)
- R_COMM 100 fail3 s6: uav_22 over uav_9's entry 10, ordered 517 s, launch 520 s, join 605 s; takeoff_to_join 25.46 (uav_1, 543), on_entry 47.72 (uav_10, 879), home_landing 26.09 (uav_3, 1830)
- R_COMM 100 fail3 s8: uav_22 over uav_2's entry 17, ordered 967 s, launch 978 s, join 1037 s; takeoff_to_join 25.00 (uav_3, 1025), on_entry 31.62 (uav_1, 1718), home_landing 31.19 (uav_0, 1876)
- R_COMM 100 fail3 s9: uav_21 over uav_11's entry 12, ordered 1135 s, launch 1145 s, join 1238 s; takeoff_to_join 29.60 (uav_6, 1145), on_entry 47.73 (uav_12, 1295), home_landing 25.04 (uav_12, 1791)
- R_COMM 100 fail3 s9: uav_22 over uav_13's entry 14, ordered 969 s, launch 977 s, join 1064 s; takeoff_to_join 25.29 (uav_4, 1015), on_entry 47.72 (uav_12, 1295), home_landing 25.08 (uav_10, 1624)
- R_COMM 100 fail3 s10: uav_22 over uav_12's entry 13, ordered 977 s, launch 980 s, join 1077 s; takeoff_to_join 25.13 (uav_4, 1018), on_entry 47.72 (uav_11, 1296), home_landing 25.04 (uav_13, 2048)
- R_COMM 100 relay_loss s1: uav_23 over uav_4's entry 19, ordered 1501 s, launch 1511 s, join 1608 s; takeoff_to_join 34.88 (uav_10, 1511), on_entry 36.08 (uav_1, 1724), home_landing 25.68 (uav_0, 2074)
- R_COMM 100 relay_loss s2: uav_23 over uav_3's entry 18, ordered 1503 s, launch 1511 s, join 1614 s; takeoff_to_join 35.40 (uav_10, 1511), on_entry 25.46 (uav_1, 1721), home_landing 25.02 (uav_1, 1991)
- R_COMM 100 relay_loss s3: uav_22 over uav_4's entry 19, ordered 1119 s, launch 1128 s, join 1178 s; takeoff_to_join 27.03 (uav_14, 1160), on_entry 27.11 (uav_10, 1304), home_landing 25.02 (uav_0, 2074)
- R_COMM 100 relay_loss s4: uav_22 over uav_0's entry 15, ordered 683 s, launch 686 s, join 741 s; takeoff_to_join 25.03 (uav_3, 725), on_entry 40.75 (uav_5, 871), home_landing 25.68 (uav_1, 1964)
- R_COMM 100 relay_loss s5: uav_22 over uav_13's entry 14, ordered 663 s, launch 674 s, join 726 s; takeoff_to_join 25.87 (uav_1, 681), on_entry 47.73 (uav_0, 1295), home_landing 25.08 (uav_11, 1627)
- R_COMM 100 relay_loss s6: uav_22 over uav_12's entry 13, ordered 517 s, launch 520 s, join 576 s; takeoff_to_join 25.46 (uav_1, 543), on_entry 47.73 (uav_11, 1296), home_landing 25.70 (uav_16, 1934)
- R_COMM 100 relay_loss s7: uav_22 over uav_13's entry 14, ordered 661 s, launch 674 s, join 726 s; takeoff_to_join 25.89 (uav_1, 681), on_entry 47.72 (uav_12, 1295), home_landing 25.08 (uav_10, 1624)
- R_COMM 100 relay_loss s8: uav_22 over uav_3's entry 18, ordered 967 s, launch 978 s, join 1027 s; takeoff_to_join 25.45 (uav_6, 1008), on_entry 25.46 (uav_1, 1721), home_landing 25.81 (uav_1, 1991)
- R_COMM 100 relay_loss s9: uav_20 over uav_2's entry 17, ordered 899 s, launch 902 s, join 947 s; takeoff_to_join 25.46 (uav_5, 919), on_entry 31.62 (uav_1, 1718), home_landing 36.48 (uav_0, 1876)
- R_COMM 100 relay_loss s10: uav_22 over uav_3's entry 18, ordered 977 s, launch 980 s, join 1029 s; takeoff_to_join 26.84 (uav_6, 1002), on_entry 25.46 (uav_1, 1721), home_landing 25.80 (uav_1, 1991)

closest any takeover drone came to another airborne drone: 25.00 m
raw logs: ref 60/60, v2 60/60; ref codes ['5439ba7'], v2 codes ['9211407']
