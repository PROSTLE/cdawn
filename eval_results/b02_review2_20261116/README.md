# Review of brief B02, second worker session (2026-11-16)

Checks made by the reviewer on commits `e71494e` … `1fdb6b2`, development Mac (macOS arm64, `.venv`).
The findings are in `docs/briefs/B02_calibrated_twin_and_conveyor_line.md`, "Review, second session".
Everything here is the twin or a test harness: nothing ran in the organisers' simulator.

| File | What it is | How to reproduce |
|---|---|---|
| `breach_pairs.py`, `breach_pairs.txt` | Where the separation breaches of one 1d baseline run come from (seed 4, baseline, `R_COMM` 100): 97 of 97 are two drones in CONFIRM on the same task | re-fly with the command in the script's header, then run the script on the log folder |
| `seed4_rcomm100_baseline/` | That re-flight's `runs.jsonl` row and `judge.jsonl` (the breaches). Its 5 MB `events.jsonl` is not committed; the re-flight regenerates it | same |
| `protocol_every_tick.py`, `protocol_every_tick.txt` | The slot protocol's own test harness, checked at every beacon tick for two drones flying one slot; 0 %, 30 % and 50 % of beacons lost, 20 seeds | `PYTHONPATH=. python eval_results/b02_review2_20261116/protocol_every_tick.py` (about 15 minutes) |
| `approach_margin.py`, `approach_margin.txt` | Lone landing with the agents planning for a 0.55 s dead time while the twin's airframe has 0.55 to 1.5 s | `python eval_results/b02_review2_20261116/approach_margin.py` |
| `compare_w31_by_world.md` | The table `eval_results/w33cal_20261116/compare_w31.md` should hold (that file is empty: the tool takes `name=path` arguments) | `python tools/compare_batches.py w31=eval_results/w31_20261116/runs.jsonl w33cal=eval_results/w33cal_20261116/runs.jsonl --by-world` |
