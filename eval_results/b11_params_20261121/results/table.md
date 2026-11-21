| case | start R_COMM/R_SAFE/T_MAX | mid-run change | status | fleet | sites found | connectivity | hard events | min sep m | longest sortie s | launches | launches after change | new line starts s | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1_base_50_20_20 | 50/20/20 | - | flown | 20 | 10/? | 0.937 | 0 | 25.0 | - | 37 | - | - |  |
| A2_rsafe15 | 50/15/20 | - | flown | 20 | 10/10 | 0.966 | 0 | 20.0 | 1172 | 36 | - | - |  |
| A5_rc100 | 100/20/20 | - | flown | 19 | 10/10 | 0.978 | 0 | 25.0 | 1174 | 35 | - | - |  |
| A6_tmax10 | 50/20/10 | - | REFUSED | - | - | - | - | - | - | - | - | - | ValueError: no conveyor line fits at R_COMM 50 m (apron) |
| B1_tmax20to15 | 50/20/20 | t_max_battery_min->15 @300s | flown | 20 | 5/? | 0.959 | 0 | 25.01 | - | 34 | 21 | - |  |
| B2_tmax20to10 | 50/20/20 | t_max_battery_min->10 @300s | flown | 20 | 4/? | 0.612 | 0 | 25.03 | - | 13 | 0 | - |  |
| B3_rsafe20to15 | 50/20/20 | r_safe->15 @300s | flown | 20 | 9/? | 0.558 | 0 | 20.09 | - | 23 | 10 | 1814 |  |
| B5_rcomm50to100 | 50/20/20 | r_comm->100 @300s | flown | 20 | 9/? | 0.669 | 0 | 25.0 | - | 23 | 10 | 1816 |  |
| B6_rcomm50to30 | 50/20/20 | r_comm->30 @300s | flown | 20 | 9/? | 0.154 | 0 | 25.0 | - | 19 | 6 | none |  |
| B7_rcomm100to50 | 100/20/20 | r_comm->50 @300s | flown | 19 | 9/? | 0.197 | 0 | 25.01 | - | 20 | 6 | 1867 |  |
