# w32_20261116 — B01 Part 1 (05 W3.2) evidence batch

- Code: `df9d10e` (every run's provenance), twin, `uavsim_forest_500`, fleet 8, macOS arm64, Python 3.13.4.
- Command: `python -m cdawn.eval.batch --scenario uavsim_forest_500 --seeds 1-5 --profiles baseline,fail1,endurance_drop --rcomm 50,100 --keep-logs --out eval_results/w32_20261116`
- `runs.jsonl`, `summary.md`: per-run metrics and the batch summary. `batch.log`: console output.
- `sortie_duration.txt`: `python tools/sortie_duration.py eval_results/w32_20261116/logs` (exit 0).
- `compare_d40.md`: `python tools/compare_batches.py d40=eval_results/d40_20261114/b500/runs.jsonl w32=eval_results/w32_20261116/runs.jsonl`
- `compare_d40_metrics.md`: `python tools/compare_metrics.py d40=… w32=…` (shared profiles only).
- `logs/` (30 run folders, 150 MB) is not committed; re-run the command to reproduce (07 D39).
