# Kept-log flights against the same flights with the log off (twin)

`Simulation(..., mission_log=True)` is logging only. Each kept-log record's `metrics` is compared key for key with the same seed and profile flown with the log off on the same code: `../climbout_fix_20261201/gate34_747332d/rec_1km/` (747332d's final batch). `schedule_flown` is compared too.

| record | compared with | metrics identical | schedule_flown identical | keys that differ |
|---|---|---|---|---|
| `rec_logs/conveyor_baseline_r100_s1_logs.json` | `../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_baseline_r100_s1.json` | yes | yes | — |
| `rec_logs/conveyor_combined_r100_s1_logs.json` | `../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_combined_r100_s1.json` | yes | yes | — |
| `rec_logs/conveyor_fail3_r100_s1_logs.json` | `../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_fail3_r100_s1.json` | yes | yes | — |
