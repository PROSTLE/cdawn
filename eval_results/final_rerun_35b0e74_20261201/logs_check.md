# Kept-log flights against the same flights with the log off (twin)

`Simulation(..., mission_log=True)` is logging only. Each kept-log record's `metrics` is compared key for key with the same seed and profile flown with the log off: `../final_91f_20261130/rec_1km/` (91f002d; same decisions as 35b0e74 with no emergency mark) for baseline and fail3, and `../emergency_dispatch_20261201/records/ab2a26b/` (same flying code as 35b0e74) for combined, whose emergency mark at 900 s brings the dispatch in. `schedule_flown` is compared too.

| record | compared with | metrics identical | schedule_flown identical | keys that differ |
|---|---|---|---|---|
| `rec_logs/conveyor_baseline_r100_s1_logs.json` | `../final_91f_20261130/rec_1km/conveyor_baseline_r100_s1.json` | yes | yes | — |
| `rec_logs/conveyor_combined_r100_s1_logs.json` | `../emergency_dispatch_20261201/records/ab2a26b/conveyor_combined_r100_s1.json` | yes | yes | — |
| `rec_logs/conveyor_fail3_r100_s1_logs.json` | `../final_91f_20261130/rec_1km/conveyor_fail3_r100_s1.json` | yes | yes | — |
