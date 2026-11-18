| flight | beacon error sigma, rate | acting before / after | connectivity before / after | sites_found before / after | in_deadline before / after | min_sep_m before / after | separation_violations before / after | collisions before / after | geofence_exits before / after | out_of_charge before / after | sortie_overtime before / after | longest_sortie_s before / after | turns_missed before / after | wall_s before / after |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base_s1 | [0.0, 0.0] | 0 / 0 | 0.9341 / 0.9341 | 10 / 10 | 10 / 10 | 25.0 / 25.0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1174.6 / 1174.6 | 0 / 0 | 131.2 / 140.5 |
| noise_s1 | [0.33, 0.17] | 3 / 0 | 0.9341 / 0.9341 | 10 / 10 | 10 / 10 | 25.0 / 25.0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1174.6 / 1174.6 | 0 / 0 | 133.1 / 144.3 |
| noise_s2 | [0.33, 0.17] | 15 / 0 | 0.9341 / 0.9341 | 9 / 9 | 9 / 9 | 25.0 / 25.0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1174.6 / 1174.6 | 0 / 0 | 132.1 / 143.4 |
| noise_s3 | [0.33, 0.17] | 7 / 0 | 0.9341 / 0.9341 | 10 / 10 | 10 / 10 | 25.0 / 25.0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1174.6 / 1174.6 | 0 / 0 | 132.5 / 144.3 |

acting interventions before, by kind:
  base_s1: {}  by tag {}
  noise_s1: {'neighbours, one off station': 3}  by tag {'station': 3}
    t  1697.6 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [0.0, 0.0, -2.0] cpa 25.53
    t  1697.8 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [0.66, 0.4, -2.0] cpa 25.11
    t  1698.0 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [0.79, -2.45, -0.0] cpa 33.39
  noise_s2: {'neighbours, one off station': 15}  by tag {'station': 11, 'enter': 4}
    t  1072.6 uav_4 <- uav_5 entries [24, 25] phases ['station', 'enter'] dv [0.5, 0.34, -2.0] cpa 25.32
    t  1072.8 uav_4 <- uav_5 entries [24, 25] phases ['station', 'enter'] dv [0.66, -2.49, -0.0] cpa 31.07
    t  1073.0 uav_4 <- uav_5 entries [24, 25] phases ['station', 'enter'] dv [0.67, -2.47, -0.0] cpa 29.64
    t  1073.2 uav_4 <- uav_5 entries [24, 25] phases ['station', 'enter'] dv [0.75, -2.41, 0.0] cpa 28.71
    t  1697.6 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [0.0, 0.0, -2.0] cpa 25.67
    t  1697.8 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [0.8, -2.45, -0.0] cpa 35.24
    t  1698.0 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [0.79, -2.45, -0.0] cpa 32.68
    t  1698.2 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [0.78, -2.45, 0.0] cpa 30.41
    t  1698.4 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [0.0, 0.0, 2.46] cpa 27.72
    t  1698.6 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [0.14, -0.49, 2.83] cpa 25.02
    t  1698.8 uav_13 <- uav_14 entries [33, 34] phases ['station', 'enter'] dv [-0.61, -3.53, 0.0] cpa 26.57
    t  1699.8 uav_14 <- uav_13 entries [34, 33] phases ['enter', 'station'] dv [0.0, 0.0, -1.0] cpa 25.53
    t  1700.0 uav_14 <- uav_13 entries [34, 33] phases ['enter', 'station'] dv [0.39, 0.96, -0.0] cpa 32.02
    t  1700.2 uav_14 <- uav_13 entries [34, 33] phases ['enter', 'station'] dv [0.5, 0.57, -0.0] cpa 25.16
    t  1700.4 uav_14 <- uav_13 entries [34, 33] phases ['enter', 'station'] dv [-0.32, 1.19, 0.0] cpa 32.28
  noise_s3: {'neighbours, one off station': 7}  by tag {'station': 7}
    t   516.6 uav_15 <- uav_16 entries [16, 17] phases ['station', 'enter'] dv [0.0, 0.0, -2.0] cpa 25.62
    t   516.8 uav_15 <- uav_16 entries [16, 17] phases ['station', 'enter'] dv [0.93, 0.51, -2.0] cpa 25.54
    t   517.0 uav_15 <- uav_16 entries [16, 17] phases ['station', 'enter'] dv [1.06, -2.33, -0.0] cpa 34.74
    t  1076.0 uav_4 <- uav_5 entries [24, 25] phases ['station', 'enter'] dv [0.77, 0.47, 1.5] cpa 25.88
    t  1076.2 uav_4 <- uav_5 entries [24, 25] phases ['station', 'enter'] dv [0.79, 0.46, 1.5] cpa 25.89
    t  1076.4 uav_4 <- uav_5 entries [24, 25] phases ['station', 'enter'] dv [0.0, 0.0, 1.5] cpa 25.04
    t  1076.6 uav_4 <- uav_5 entries [24, 25] phases ['station', 'enter'] dv [0.0, 0.0, -0.87] cpa 25.26
