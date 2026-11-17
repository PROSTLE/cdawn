# B02 sixth session (worker), 2026-11-18

Brief [B02](../../docs/briefs/B02_calibrated_twin_and_conveyor_line.md), "Next task, sixth session"; Progress in
the brief. All flights are in the **twin** (calibrated, `uavsim_forest_500`, `policy.mode: conveyor`, macOS arm64,
`.venv`). Nothing here was flown in `uavsim`.

- `check_set.sh`: the check set after every step: the fifth session's eleven flights plus `baseline` at `R_COMM`
  100 and 50 with `uavsim`'s take-off delays in the twin's physics only (first launch 20.25 s, later 7.3 s; via
  `../b02_review5_20261118/fly_extra.py`), seed 1. `bash eval_results/b02_worker6_20261118/check_set.sh <out> [jobs]`.
- `check_f1/`: the check set on F1 (07 D127); `table.md`. The run logs stay local, not committed: they replay from seed and commit (07 D39).
- `try2/`: F1's first full flight of the delayed case at 100, after the roster fix (the first try, which lost a held
  turn to a GCS roster, flew uncommitted code and was not kept; Progress gives its chain-whole time).
- `gate2_f1_rcomm{50,75,100}.md`, `.jsonl`, `.log`: gate item 2 (`tools/conveyor_gate.py`).
- `verify_all_f1.txt`: `python tools/verify_all.py` on F1.

## F3 and the analyser's apron rule (07 D128, D129)

- `landing_times.py` → twin landings, scheduled descent start → touchdown, from `check_f1`'s logs: 23.1–25.7 s at
  `R_COMM` 100, 23.7–26.4 s at 75, 31.0–31.4 s at 50 (printed in the brief's Progress).
- `budget_gate2_probe.py` → `budget_gate2_probe.txt`: gate item 2's `rotations` case at budgets 45/40/38/36 s and
  `R_COMM` 50/75/100, **on `1d771bc` (before D128)**: a planned hold over the pad of 51–54 s breaks `R_SAFE`.
- `hold_sweep.py [budget]`: the analyser's planned hold over the pad for `R_COMM` 40–120 and `T_MAX_BATTERY` 10–20
  min. `hold_sweep_38_before.txt` and `hold_sweep_45.txt`: before D128; `hold_sweep_45_after.txt`: after.
- `hold_gate2.py b:r:t ...` → `hold_gate2_45.txt` (before D128: 11.43 m at 45 s, `R_COMM` 80, 20 min) and
  `hold_gate2_after.txt` (after: every point ≥ 25.02 m).
- `budget_f3.py [budgets]` → `budget_f3.txt`: the analyser's line for budgets 34–45 s **after D128**.
- A check set flown with 38 s while D128 was being written was set aside (some of its flights started on the old
  analyser, some on the new); it is not evidence.

## F2: a live `T_MAX_BATTERY` drop at any time (07 D130)

Flown from a worktree on branch `b02-f2` while the gate batch flew `8d8df0a` from the main checkout. Each flight
`../b02_review5_20261118/fly_extra.py --profile drop_rot900|drop_rot1200` (15 min) or `fly.py --profile
endurance_drop`, seed 1; run logs local only.

- `f2_before/`: the four drops on `8d8df0a` (before F2).
- `f2_try1/`: attempt 1 (first exit at once, latest-departure order, the pad drone's late rebuild fixed): worse.
- `f2_try2/`: attempt 2 (+ a drone late anyway goes last and holds its slot): 0 separation violations in all four.
- `f2_bound.py` → `f2_bound.txt`: the best count of flat batteries by arithmetic, from `f2_before`'s states at the drop.
- `check_f2/`: the thirteen-flight check set on attempt 2 (two edits that change only the analyser's `fleet` label
  and a comment were made while it flew). `gate2_f2_rcomm{50,75,100}.*`: gate item 2. `verify_all_f2.txt`.
