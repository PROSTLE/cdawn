# B02 fifth review (2026-11-18): evidence

Review of brief B02's fifth worker session (`d2c4d97` to `59930d6`), done on the Mac (macOS arm64, `.venv`,
Python 3.13) from `f374eeb` (`commit.txt`). **Every flight here is in the twin**; nothing was flown in `uavsim`.
The review is `## Review, fifth session` in `docs/briefs/B02_calibrated_twin_and_conveyor_line.md`; decisions
07 D123–D126.

| File | What |
|---|---|
| `verify_all.txt` | `python tools/verify_all.py` on `f374eeb`: 251 passed, 1 skipped, exit 0 |
| `check_head/`, `check_head.log` | the worker's check set (`../b02_worker5_20261117/check_set.sh`), eleven flights, seed 1, re-flown; identical to `../b02_worker5_20261117/check_step8/` |
| `recompute_raw.py`, `recompute_raw_baseline.txt` | `baseline` at `R_COMM` 50 and 100 recomputed from `events.jsonl` and `judge.jsonl` with no `cdawn` code: connectivity, closest airborne pair (1 s samples), each marker's appearance, detection and report, the line's reach in x, longest sortie |
| `gate2_rcomm50.md`, `gate2_rcomm100.md` (+ `.jsonl`, `.log`) | gate item 2 re-run: 0 failed of 368 and 336 runs |
| `shifted_check.py`, `shifted_check.txt` | `Schedule.shifted(dt)` (what the `uavsim` runner flies) against the twin's schedule, and the longest planned sortie, at 50, 75, 100 and B08's and B09's fleets |
| `fly_extra.py` | runs the worker's `fly.py` with extra profiles (`drop_rot900`, `drop_rot1200`: `T_MAX_BATTERY` to 15 min at 900 s or 1200 s) and, through `REVIEW_FIRST_ARM_S` / `REVIEW_ARM_S`, `uavsim`'s take-off delays in the twin's physics only (the schedule still plans the scenario's 9 s) |
| `slow_takeoff/` | `baseline`, first launch of the run 13.25–20.25 s and later launches 7.3 s (B03 review `takeoff_delay.txt`), and every launch 20.25 s; on `f374eeb`. 19.5 s → 17.64 m, 20.25 s → 12.38 m at `R_COMM` 100 |
| `slow_takeoff_3348fde/` | the 20.25 s case on `3348fde` (the code B09 flight 1 flew; fill 69.7 s): 25.0 m. Flown from a worktree of `3348fde` with `fly.py` copied in (two lines patched for the older API: `last_landing_s`, `policy.change_effect_s`) |
| `drop_rotation/` | `drop_rot1200` at 100 and 50, `drop_rot900` at 100, on `f374eeb`: 8, 15 and 9 flat batteries; 1 separation violation (12.78 m) at 900 s |
| `drop_rotation_pre5/` | the same drops at 100 on `7f08087` (before the fifth session), with `../b02_worker4_20261117/fly_step3.py`: 6 violations each (1.03 m, 12.49 m), 7 and 8 flat |
| `analyser_fleets.py`, `analyser_fleets.txt` | `relay.conveyor_feasibility` for fleets 8–24 at 50, 75, 100 (estimate) |
| `budget_sweep.py`, `budget_sweep.txt` | the same for `apron.landing_budget_s` 30–45 s (estimate) |

Re-run any flight: `python eval_results/b02_review5_20261118/fly_extra.py --profile <p> --rcomm <r> --seed 1 --out <dir>`
(with the two environment variables for the take-off cases). Run logs are under each folder's `logs/`.

**Run logs kept** (gzipped): the two `baseline` flights recomputed from raw logs, every flight that broke a
hard constraint (`slow_takeoff/first19.5_later7`, `slow_takeoff/first20_later7` at 100, `drop_rotation/`,
`drop_rotation_pre5/`) and the `3348fde` comparison. The other flights' logs were not kept: each replays bit for
bit from its seed and commit (07 D39), and their summaries (`*.json`, `*.out`) are here.

The logs of `check_head/` `baseline` at 50 and 100 and of `slow_takeoff/first19.5_later7` and `first20_later7` at 100
were flown a second time on `f374eeb` after the first copies were removed by mistake: each flight's summary was
identical to the first in every field but the run folder and wall time, so the flights replay bit for bit.
`recompute_raw.py` reads the gzipped logs.
