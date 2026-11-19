# B04 worker, third session (2026-11-19): S7 and S5 (07 D152, 08 I34)

Twin and offline analysis on the Mac (macOS arm64, `.venv`). `A` = `../uavsim_runs/cdawn_20261118T121354Z.tar.gz`
(B10's flight), `U` = `eval_results/uavsim_split_20261118`, `P` = `eval_results/uavsim_conveyor2_20261118/b09_params_r50.yaml`.

| File | Command (from the repo root) | What it gives |
|---|---|---|
| `s7_replay.py`, `s7_replay.txt` | `python eval_results/b04_worker3_20261119/s7_replay.py A U/flight/events.jsonl.gz U/b10_flight_20261118T121354Z_manifest.json P U/conveyor_check_flight.json` | uavsim tracking on the schedule by phase (offset and its rate); the safety layer's trigger replayed on the poses, today's rule against 07 D152's: 94 -> 18 trigger ticks |
| `s7_fly.py`, `s7/`, `s7_table.py`, `s7/table.md` | `python eval_results/b04_worker3_20261119/s7_fly.py --sigma 0.33 --rate 0.17 --seed S --out runs/s7/noise_sS` from worktrees of `5d96b44` (before) and `a6e25fe` (after); table: `s7_table.py s7/before_5d96b44 s7/after_a6e25fe` | B10's case in the twin with uavsim-sized beacon tracking error: acting interventions 3 / 15 / 7 -> 0 / 0 / 0, all else identical |
| `check_s7/table_b04.md` | `bash eval_results/b04_worker1_20261118/check_set.sh runs/check_s7 5` from a worktree of `a6e25fe` | B04's check set: identical to step 3's in every row |
| `verify_all_s7.txt` | `python tools/verify_all.py` on `a6e25fe` | 381 passed, 1 skipped; audits pass; no upstream drift |
| `s5_accel.py`, `s5_accel.txt` | `python eval_results/b04_worker3_20261119/s5_accel.py A U/flight/events.jsonl.gz U/b10_flight_20261118T121354Z_manifest.json P U/conveyor_check_flight.json` | the scheduled station point's acceleration and turn rate per entry, and drones 9 and 10 scheduled vs flown on the slide 7 -> 8 |
| `s5_twin_track.py`, `s5_twin_track.txt` | `python eval_results/b04_worker3_20261119/s5_twin_track.py --until 1300` | the twin airframe's offset from the schedule on B10's case: 4.4 m worst on the same slide (uavsim 10.3 m) |

## Step 5 (07 D153, D154)

| File | Command (from the repo root of a worktree of the commit) | What it gives |
|---|---|---|
| `step5/before_noturn/`, `step5/after_f88a86a/`, `step5/table.md` | `SPARES=1 python eval_results/b04_worker2_20261118/fly_gate.py --profile P --rcomm R --seed S --out runs/e1` for `emergency`, `combined` × 50, 100 × seeds 1-3, on `f88a86a` with `step5/before_noturn.patch` (turn off) and without (turn on); `step5_table.py <before> <after>` | response per 02 logged in 24 of 24, 0 hard-constraint events; `emergency` at 100 77.6 -> 69.6 s |
| `step5/after_770c7a2/`, `step5/table_770c7a2.md` | the same 12 flights on `770c7a2` (07 D154) | `all_home` True in all 12 (was False in `combined` seed 2) |
| `check_step5/table_b04.md` | `bash eval_results/b04_worker1_20261118/check_set.sh runs/check_s5 5` on `f88a86a` | identical to S7's in every row |
| `verify_all_step5.txt` | `python tools/verify_all.py` on `822c8d0` | see file |
