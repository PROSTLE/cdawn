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
