# B14 review (2026-11-24): evidence

Twin and analyser only; nothing here is a `uavsim` result. Macbook (macOS arm64), `.venv`.

| file | what it is |
|---|---|
| `recompute.py`, `recompute.txt` | the twin tables recomputed from the records and, for every pivot flight, from the raw `events.jsonl` / `judge.jsonl` with no project code (sites found = first GCS report per marker within 15 m of its site; inside 10 s = that report's image complete within 10 s; longest sortie and overtime from the judge's `sortie` events). 0 disagreements with the records over 60 pivot flights. The band's raw logs were not on disk: its rows are from its records only |
| `refly_210396a/` | two flights re-flown from `210396a` in a clean worktree (R_COMM 100 `baseline` s1, R_COMM 50 `fail1` s5): every metric identical to `eval_results/b14_20261124/twin_210396a/` |
| `geometry.py`, `geometry.txt` | the two chosen lines sampled independently: slot speed against the tip, tip inside the area, a slide flown as the schedule flies it, pairs at rest and during a slide (read the note at the end on check 2) |
| `batch_29d5e8a.log`, records `eval_results/b14_20261124/twin_29d5e8a/` | the 20-flight batch on the merged tree `29d5e8a` (B14 + `main`'s 07 D226/D227 + the review's frame fix) |
| `paired_29d5e8a.txt` | that batch paired by seed against `main`'s band with D226/D227 (`eval_results/km1000_20261123/roll_66f9f91/`, seeds 1–5) |
