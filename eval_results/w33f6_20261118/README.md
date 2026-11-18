# B02 gate item 4 again, on F6's split chain (2026-11-18)

Brief [B02](../../docs/briefs/B02_calibrated_twin_and_conveyor_line.md), seventh session, F6 (07 D135): "If you adopt
one, fly gate item 4's batch again on its commit". **Twin** (calibrated, `uavsim_forest_500`, `policy.mode: conveyor`,
macOS arm64, `.venv`), code at `b4176e8` (`commit.txt`; on `main` as `7110f51`, the same code), flown from a git
worktree of that commit. The same batch as [`../w33_20261118/`](../w33_20261118/README.md) (its `run_batch.sh` with
another output folder; its `gate4.py`, `to_runs_jsonl.py`), so the two compare row by row. Nothing here was flown in
`uavsim`.

- `run_batch.sh`: seeds 1–10 × `baseline, ber_1e-4, fail1, fail3, combined, endurance_drop` × `R_COMM` 100, 75, 50, fleet
  from the analyser (18, 18, **19**: at 50 the split chain, 15 slots); plus seed 1 `baseline` at 50 and 100 with
  `uavsim`'s take-off delays (`extra/delayed/`) and `T_MAX_BATTERY` to 15 min at 900 s and 1200 s (`extra/drops/`);
  `extra/table.md`. `batch.log`: no failed run. `runs/` stays local (`.gitignore`); `runs.jsonl` is every run.
- `../w33_20261118/gate4.py runs.jsonl` → `gate4.md`: **PASS** as 07 D126 reads it.
- `../../tools/sortie_duration.py runs/logs` → `sortie_duration.txt`: exit 0, longest sortie 19.59 min, none over.
- `../b02_worker5_20261117/step4_gate.py runs` → `detection.md`; `detection_summary.py` → `detection_summary.txt`
  (means per range and profile).
- `runs_paired.jsonl` (seeds 1–5, Part 1's profiles, 50 and 100); `tools/compare_batches.py` against
  `../w33cal_20261116/runs.jsonl` → `compare_part1_paired.md`; the sixth review's `recompute_kill.py` →
  `recompute_kill.txt`.
