# B05 review F2 (and F3): the combined flight again on `50982ac`, `uavsim`, 2026-11-20/21

The combined flight (`../../uavsim_b05_20261119/combined/`, `9c1bffc`) flown again on the code with 07 D181 (the drop
computed once), D182 (the successor flies a pass) and D183 (brake before the home leg). Container `meity_uav_challenge`,
[`b05drop_flight.sh`](b05drop_flight.sh): the same case, `--seed 1734979148`, 20 drones, `R_COMM` 50, `T_MAX_BATTERY`
20 → 15 min at mission time 1250 s, `R_SAFE` 20, the same panel commands (radio off `gimbal_13` 460–700 s, emergency
mark at 630 s, bit-error rate 1e-3 850–1000 s), `--duration 4200`. Started 15:22:41 UTC 2026-11-20, `ALL_DONE`
23:34:57 UTC. Archive `../uavsim_runs/cdawn_20261120T152241Z.tar.gz`, **SHA-256
`43416a8de064d9ab85fd5efaee893e9ffdcb83eb9a191a72a19cc85bb1f73e0a`** (the same on the machine and on the Mac).

**The code flown predates 07 D192 and D193** (twin, 2026-11-21): its GCS still raised the 12 false battery faults at the
drop, and drones that landed out kept their turns. Mission time = runner time − 21.351 s.

Folder [`flight_50982ac/`](flight_50982ac/): flight log, manifest, schedule, `bag_check.json`, `pad_check.json`,
`tracks.png`, `events.jsonl.gz`. Run on the Mac from this repository's tools (`f6fcda4`) with step 0's commands
(`P=../../uavsim_conveyor2_20261118/b09_params_r50.yaml`): `bag_check_flight.txt`, `conveyor_check_flight.txt`,
`split_check_flight.txt`, `apron_gap_flight.txt`, `tools/uavsim_drop_track.py` → `drop_track_flight.txt`,
[`stall_check.py`](stall_check.py) → `stall_check.txt`, the combined flight's `combined_checks.py` →
`combined_checks.txt`, and `sortie_tmax.txt` (every sortie against the limit in force, from `conveyor_check_flight.json`).

| Check (`uavsim`) | Combined flight on `9c1bffc` (2026-11-19) | This flight on `50982ac` | File |
|---|---|---|---|
| **F2: runner after the drop** | no `state` for 2.0 and 2.64 s at the drop | **largest gap 1.25 s, none over 1.5 s: PASS**; 2 `runner_slow_step` (GCS and `gimbal_11` at the drop, ≤ 1.29 s wall, ≤ 0.33 s of simulation) | `stall_check.txt` |
| **F2: flying home after the drop** | `gimbal_0` 20.4 m behind its schedule, 29.6 m past (FAIL) | first line's home legs replayed: **home ≤ 1.56 m, descend ≤ 1.01 m, climb ≤ 3.59 m**: PASS for those. The successor's sorties (from 2064 s) are not replayed by the tool: its "pad 427 m" and "1936 s landings" are successor flights compared with the first line, not errors; the successor's home legs are **not judged** | `drop_track_flight.txt` |
| H1 closest airborne pair | 24.94 m (11 s after the drop) | **24.96 m** (`gimbal_13` / `gimbal_19`, pose time 881.6 s) | `bag_check_flight.txt` |
| H2 sorties | longest 1070.5 s; 5 over the dropped 900 s, tolerated (07 D50) | **longest 1070.3 s; none over 1200 s at take-off; 5 over the dropped 900 s** (`gimbal_11`–`15`, 923–1070 s), each airborne 845–985 s at the drop: the same five the twin judges tolerated; **the 12 sorties started after the drop ≤ 859.94 s of 900** | `combined_checks.txt`, `sortie_tmax.txt` |
| H3 fence | west 9.29 m | **every pose inside; west 17.28 m** (E 26.21, S 23.33, N 22.94) | `combined_checks.txt` |
| H4 home | 16 of 16 within 0.04 m; 4 land-outs ≤ 0.019 m off | **16 of 16 within 0.05 m; 4 land-outs (`gimbal_13`–`16`) ≤ 0.024 m off their spots**, 25.0 m apart | `combined_checks.txt` |
| H5 landings | the spare's recalled landing 41.86 s ≤ 47.0 s (07 D180) | **the spare's recalled landing 39.14 s ≤ 47.0 s; every other landing from pose ≤ 28.0 s** (41). The tool's overall FAIL line times conveyor landings after the drop against the schedule before it (as for the first flight) | `apron_gap_flight.txt`, `combined_checks.txt` |
| The drop | recall agreed; 4 land-outs | recall agreed (entry 14, clear, pad descent); 4 land-outs; successor from runner 2064.0 s (`t_max_unwind`) | `stall_check.txt`, `combined_checks.txt` |
| Battery faults at the drop | 12 (false) | **12 (false)**; 07 D192 removes them (twin) | `stall_check.txt` |
| Loss alarms | 11 | 23: the radio-off drone at 488 s, `gimbal_17` at 614 s and `gimbal_16` at 1306.8 s on its way to its land-out spot (`chain_neighbours_lost_it`); **20 `silent_on_pad` for the four land-out drones on open ground**, judged again every ~195 s from 1543 s; 07 D193 skips land-out drones before the silence test (twin) | `events.jsonl.gz` |
| Safety layer acting | 1319 | 1173 (station 942, bridge 171, land-out 59, home 1); none where the schedule is under 25 m | `split_check_flight.json` |
| Route to the mast | 94.4 % | **94.4 %** of airborne time | `bag_check_flight.txt` |
| **Sites reported** | **5 of 10** (five appear after the drop; no line flew) | **9 of 10** (0, 1, 2, 4, 5, 6, 7, 8, 9): **4 of the 5 that appear after the drop** (2, 5, 6, 7; not 3); twin dry run 10 of 10 | `stall_check.txt` |
| Reports inside 10 s | 2 of 5 | 6 of 9; 0, 4, 8 at 100–195 s, held behind the radio-off drone as before | `stall_check.txt` |
| Report latency sign | −0.052 s once | **4 negative** (−0.061 to −0.161 s; markers 2, 5, 6, 7, all in the successor); none positive-large | `stall_check.txt` |

**F2's gate:** the runner item passes (1.25 s against 1.5 s), H1–H5 pass, and the home legs after the drop that the
tool replays pass with 1.56 m against 10 m; the successor's own home legs are not judged yet (the tool replays only the
line the drop cut). **F3 in `uavsim`:** the successor flew and found 4 of the 5 sites that appear after the drop (2, 3, 5, 6, 7 at
mission 1383–1800 s; 3 was not found): 9 of 10 against 5 of 10. Open: the negative latencies (drone and GCS clocks a tick apart); the land-out loss alarms
and the false battery faults are fixed in the twin only (07 D192, D193).
