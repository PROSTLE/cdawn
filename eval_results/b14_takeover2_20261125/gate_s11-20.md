| R_COMM | profile | seeds | sites found ref → v2 (worse / better on) | inside 10 s ref → v2 (worse / better) | route to the mast ref → v2 | link losses: reconnect ref | reconnect v2 | takeovers | closest pair v2 (m) | longest sortie v2 (s) | hard-constraint events ref / v2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | fail1 | 11–20 (10) | 8.00 → **7.90** (1 / 0) | 5.10 → **5.10** (0 / 0) | 0.768 → 0.792 | 7: 113–915 s (median 360) | 99–915 s (median 169) | 5 | 25.00 | 1174.4 | 0 / 0 |
| 50 | fail3 | 11–20 (10) | 6.60 → **6.60** (0 / 0) | 4.90 → **4.90** (0 / 0) | 0.756 → 0.765 | 19: 335–940 s (median 724) | 99–940 s (median 453) | 4 | 25.00 | 1174.4 | 0 / 0 |
| 50 | relay_loss | 11–20 (10) | 8.90 → **7.60** (5 / 0) | 4.10 → **4.60** (0 / 3) | 0.662 → 0.734 | 10: 866–927 s (median 894) | 61–915 s (median 626) | 5 | 25.00 | 1174.4 | 0 / 0 |
| 100 | fail1 | 11–20 (10) | 9.20 → **9.30** (0 / 1) | 6.40 → **6.80** (0 / 3) | 0.753 → 0.774 | 8: 44–851 s (median 483) | 44–577 s (median 116) | 6 | 22.71 | 1174.6 | 0 / 0 |
| 100 | fail3 | 11–20 (10) | 9.00 → **9.00** (0 / 0) | 5.90 → **6.60** (0 / 3) | 0.738 → 0.772 | 19: 280–880 s (median 664) | 90–851 s (median 315) | 11 | 22.71 | 1174.6 | 0 / 0 |
| 100 | relay_loss | 11–20 (10) | 9.20 → **9.30** (0 / 1) | 4.90 → **6.30** (0 / 7) | 0.682 → 0.757 | 10: 770–880 s (median 845) | 50–606 s (median 148) | 10 | 22.71 | 1174.6 | 0 / 0 |

Per seed, found/inside ref → v2, link-loss reconnect s ref → v2:
- R_COMM 50 fail1: s11 9/3 → 9/3; s12 7/7 → 7/7 [113 → 113]; s13 7/3 → 7/3; s14 7/7 → 7/7 [303 → 303]; s15 8/5 → 7/5 [467 → 169]; s16 5/2 → 5/2 [475 → 414]; s17 10/7 → 10/7 [915 → 915]; s18 9/7 → 9/7 [356 → 99]; s19 9/4 → 9/4; s20 9/6 → 9/6 [360 → 102]
- R_COMM 50 fail3: s11 3/3 → 3/3 [724 → 219]; s12 7/7 → 7/7 [335/335 → 229/229]; s13 5/3 → 5/3 [450 → 450]; s14 7/7 → 7/7 [451/451/451 → 451/451/451]; s15 7/4 → 7/4 [911/911/911 → 911/911/911]; s16 5/2 → 5/2 [475/475 → 453/453]; s17 8/7 → 8/7 [915/915 → 915/915]; s18 8/7 → 8/7 [356 → 99]; s19 7/4 → 7/4 [940/940 → 940/940]; s20 9/5 → 9/5 [804/804 → 804/804]
- R_COMM 50 relay_loss: s11 9/3 → 4/3 [872 → 181]; s12 9/5 → 7/7 [927 → 157]; s13 7/2 → 7/2 [894 → 894]; s14 9/5 → 9/5 [895 → 895]; s15 8/4 → 7/5 [911 → 141]; s16 9/2 → 5/2 [919 → 385]; s17 10/7 → 10/7 [915 → 915]; s18 9/5 → 8/7 [874 → 61]; s19 9/4 → 9/4 [866 → 866]; s20 10/4 → 10/4 [878 → 878]
- R_COMM 100 fail1: s11 10/5 → 10/5; s12 10/10 → 10/10 [44 → 44]; s13 10/6 → 10/6; s14 8/6 → 8/6 [335 → 335]; s15 9/5 → 10/7 [617 → 72]; s16 9/3 → 9/3 [530 → 90]; s17 9/7 → 9/8 [786 → 128]; s18 10/9 → 10/9 [280 → 104]; s19 9/6 → 9/6 [851 → 577]; s20 8/7 → 8/8 [436 → 127]
- R_COMM 100 fail3: s11 10/3 → 10/8 [880 → 203]; s12 10/9 → 10/9 [316/316 → 101/101]; s13 10/5 → 10/5 [499 → 134]; s14 8/6 → 8/6 [335/335 → 335/335]; s15 9/4 → 9/5 [754/754/754 → 466/466/466]; s16 7/3 → 7/3 [530/530 → 90/90]; s17 9/7 → 9/7 [786/786 → 315/315]; s18 10/9 → 10/9 [280 → 104]; s19 9/7 → 9/7 [851/851/851 → 851/851/851]; s20 8/6 → 8/7 [664/664 → 283/283]
- R_COMM 100 relay_loss: s11 10/3 → 10/5 [880 → 203]; s12 10/5 → 10/9 [770 → 170]; s13 10/3 → 10/6 [844 → 97]; s14 8/4 → 8/4 [880 → 606]; s15 10/4 → 10/5 [845 → 168]; s16 8/3 → 9/3 [847 → 61]; s17 9/7 → 9/8 [786 → 128]; s18 10/7 → 10/9 [819 → 50]; s19 9/6 → 9/6 [851 → 577]; s20 8/7 → 8/8 [828 → 81]

Takeovers (v2): drone, entry, ordered → launch, closest airborne neighbour per phase (m, drone, s):
- R_COMM 50 fail1 s14: uav_18 over uav_13's entry 14, ordered 1213 s, launch 1224 s, join 1307 s; takeoff_to_join 26.83 (uav_10, 1244), on_entry 36.25 (uav_14, 1334), home_landing 26.60 (uav_12, 1697)
- R_COMM 50 fail1 s15: uav_20 over uav_12's entry 13, ordered 845 s, launch 853 s, join 928 s; takeoff_to_join 25.28 (uav_2, 887), on_entry 36.27 (uav_11, 1055), home_landing 25.04 (uav_3, 1352)
- R_COMM 50 fail1 s16: uav_20 over uav_9's entry 10, ordered 845 s, launch 853 s, join 942 s; takeoff_to_join 25.46 (uav_5, 873), on_entry 36.25 (uav_10, 1055), home_landing 25.07 (uav_19, 1148)
- R_COMM 50 fail1 s18: uav_18 over uav_12's entry 13, ordered 885 s, launch 889 s, join 969 s; takeoff_to_join 26.13 (uav_20, 937), on_entry 36.25 (uav_13, 1055), home_landing 25.60 (uav_3, 1352)
- R_COMM 50 fail1 s20: uav_18 over uav_13's entry 14, ordered 967 s, launch 980 s, join 1049 s; takeoff_to_join 26.02 (uav_7, 1012), on_entry 36.27 (uav_14, 1335), home_landing 27.27 (uav_14, 1770)
- R_COMM 50 fail3 s11: uav_18 over uav_15's entry 16, ordered 879 s, launch 882 s, join 943 s; takeoff_to_join 26.75 (uav_2, 917), on_entry 36.26 (uav_16, 1055), home_landing 28.05 (uav_11, 1601)
- R_COMM 50 fail3 s12: uav_18 over uav_10's entry 11, ordered 879 s, launch 882 s, join 971 s; takeoff_to_join 29.11 (uav_2, 916), on_entry 36.28 (uav_11, 1054), home_landing 25.60 (uav_0, 1702)
- R_COMM 50 fail3 s16: uav_18 over uav_9's entry 10, ordered 885 s, launch 888 s, join 982 s; takeoff_to_join 32.16 (uav_2, 922), on_entry 36.19 (uav_10, 1054), home_landing 25.11 (uav_12, 1372)
- R_COMM 50 fail3 s18: uav_18 over uav_12's entry 13, ordered 885 s, launch 889 s, join 969 s; takeoff_to_join 26.13 (uav_20, 937), on_entry 36.25 (uav_13, 1055), home_landing 25.60 (uav_3, 1352)
- R_COMM 50 relay_loss s11: uav_20 over uav_17's entry 18, ordered 849 s, launch 853 s, join 904 s; takeoff_to_join 25.02 (uav_1, 892), on_entry 36.15 (uav_0, 1615), home_landing 27.40 (uav_0, 2066)
- R_COMM 50 relay_loss s12: uav_20 over uav_0's entry 19, ordered 849 s, launch 853 s, join 899 s; takeoff_to_join 25.02 (uav_1, 892), on_entry 36.24 (uav_17, 1616), home_landing 25.02 (uav_14, 1823)
- R_COMM 50 relay_loss s15: uav_20 over uav_0's entry 19, ordered 845 s, launch 853 s, join 899 s; takeoff_to_join 25.01 (uav_1, 892), on_entry 36.23 (uav_17, 1616), home_landing 25.02 (uav_14, 1823)
- R_COMM 50 relay_loss s16: uav_20 over uav_15's entry 16, ordered 845 s, launch 853 s, join 914 s; takeoff_to_join 25.17 (uav_2, 887), on_entry 36.26 (uav_14, 1055), home_landing 26.39 (uav_10, 1597)
- R_COMM 50 relay_loss s18: uav_18 over uav_1's entry 20, ordered 885 s, launch 889 s, join 931 s; takeoff_to_join 25.00 (uav_20, 927), on_entry 28.12 (uav_8, 1069), home_landing 26.38 (uav_16, 1896)
- R_COMM 100 fail1 s15: uav_20 over uav_12's entry 13, ordered 775 s, launch 783 s, join 841 s; takeoff_to_join 26.80 (uav_4, 814), on_entry 47.73 (uav_11, 1295), home_landing 25.90 (uav_16, 1934)
- R_COMM 100 fail1 s16: uav_22 over uav_9's entry 10, ordered 545 s, launch 548 s, join 626 s; takeoff_to_join 25.17 (uav_12, 594), on_entry 47.72 (uav_10, 879), home_landing 25.70 (uav_12, 1934)
- R_COMM 100 fail1 s17: uav_22 over uav_2's entry 17, ordered 969 s, launch 978 s, join 1037 s; takeoff_to_join 25.00 (uav_3, 1025), on_entry 31.61 (uav_1, 1718), home_landing 31.16 (uav_0, 1876)
- R_COMM 100 fail1 s18: uav_20 over uav_10's entry 11, ordered 885 s, launch 888 s, join 985 s; takeoff_to_join 25.45 (uav_1, 936), on_entry 33.60 (uav_15, 1040), home_landing 25.89 (uav_12, 1934)
- R_COMM 100 fail1 s19: uav_23 over uav_4's entry 19, ordered 1501 s, launch 1511 s, join 1608 s; takeoff_to_join 35.79 (uav_10, 1511), on_entry 36.08 (uav_1, 1724), home_landing 25.68 (uav_0, 2074)
- R_COMM 100 fail1 s20: uav_22 over uav_12's entry 13, ordered 967 s, launch 976 s, join 1073 s; takeoff_to_join 25.02 (uav_4, 1014), on_entry 47.75 (uav_11, 1295), home_landing 25.70 (uav_16, 1934)
- R_COMM 100 fail3 s11: uav_20 over uav_1's entry 16, ordered 869 s, launch 879 s, join 938 s; takeoff_to_join 25.46 (uav_5, 902), on_entry 47.74 (uav_2, 1295), home_landing 26.01 (uav_3, 1721)
- R_COMM 100 fail3 s12: uav_21 over uav_9's entry 10, ordered 769 s, launch 782 s, join 854 s; takeoff_to_join 28.75 (uav_4, 813), on_entry 47.71 (uav_8, 880), home_landing 25.15 (uav_3, 1829)
- R_COMM 100 fail3 s13: uav_22 over uav_13's entry 14, ordered 971 s, launch 977 s, join 1064 s; takeoff_to_join 25.27 (uav_4, 1015), on_entry 47.73 (uav_0, 1296), home_landing 25.08 (uav_11, 1627)
- R_COMM 100 fail3 s15: uav_21 over uav_12's entry 13, ordered 1135 s, launch 1145 s, join 1233 s; takeoff_to_join 28.61 (uav_8, 1176), on_entry 47.74 (uav_13, 1296), home_landing 25.13 (uav_16, 2132)
- R_COMM 100 fail3 s15: uav_22 over uav_0's entry 15, ordered 965 s, launch 978 s, join 1056 s; takeoff_to_join 26.05 (uav_6, 1008), on_entry 47.74 (uav_13, 1296), home_landing 26.13 (uav_10, 1699)
- R_COMM 100 fail3 s16: uav_22 over uav_9's entry 10, ordered 545 s, launch 548 s, join 626 s; takeoff_to_join 25.17 (uav_12, 594), on_entry 47.72 (uav_10, 879), home_landing 25.36 (uav_0, 1972)
- R_COMM 100 fail3 s17: uav_16 over uav_13's entry 14, ordered 1137 s, launch 1143 s, join 1226 s; takeoff_to_join 30.44 (uav_6, 1146), on_entry 47.73 (uav_12, 1295), home_landing 25.13 (uav_11, 1627)
- R_COMM 100 fail3 s17: uav_22 over uav_2's entry 17, ordered 969 s, launch 978 s, join 1037 s; takeoff_to_join 25.00 (uav_3, 1025), on_entry 31.61 (uav_1, 1718), home_landing 27.83 (uav_21, 2122)
- R_COMM 100 fail3 s18: uav_20 over uav_10's entry 11, ordered 885 s, launch 888 s, join 985 s; takeoff_to_join 25.45 (uav_1, 936), on_entry 33.60 (uav_15, 1040), home_landing 26.14 (uav_11, 1608)
- R_COMM 100 fail3 s20: uav_16 over uav_12's entry 13, ordered 1137 s, launch 1143 s, join 1231 s; takeoff_to_join 30.46 (uav_6, 1146), on_entry 47.75 (uav_13, 1295), home_landing 25.44 (uav_13, 1790)
- R_COMM 100 fail3 s20: uav_22 over uav_1's entry 16, ordered 967 s, launch 978 s, join 1046 s; takeoff_to_join 25.50 (uav_3, 1025), on_entry 47.74 (uav_0, 1295), home_landing 25.80 (uav_3, 1721)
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
raw logs: ref 60/60, v2 60/60; ref codes ['5439ba7'], v2 codes ['9211407']
