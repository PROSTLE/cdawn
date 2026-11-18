# B02 sixth review (2026-11-18)

Reviewer of brief [B02](../../docs/briefs/B02_calibrated_twin_and_conveyor_line.md), sixth session (`f374eeb`..`487ddea`),
on the Mac (macOS arm64, `.venv`). **Every figure here is from the twin** (calibrated, `uavsim_forest_500`); nothing was
flown in `uavsim`. Flights were flown from a clean worktree of `487ddea` (`flights_commit.txt`), seed 1.

| File | What |
|---|---|
| `recompute_gate4.py` → `recompute_gate4.txt` | gate item 4 from `../w33_20261118/runs.jsonl` alone (no `gate4.py`, no `cdawn` import); per-seed spread |
| `recompute_kill.py` → `recompute_kill.txt` | the kill criterion's comparison, paired, from the two `runs.jsonl` files alone |
| `recompute_raw_batch.txt`, `recompute_raw_flights.txt` | two batch runs and two review flights from their raw logs, no `cdawn` code (`../b02_review5_20261118/recompute_raw.py`, 1 s samples) |
| `run_flights.sh`, `fly_review.py` | the nine review flights (adds drops at 600 s and 1500 s to the fifth review's `fly_extra.py`) |
| `flights/*.json`, `table.py` → `table.md` | each review flight beside the worker's flight of the same case (`w33_20261118` = `8d8df0a`, `b02_worker6_20261118` = `487ddea`) |
| `fly_dump.py` → `r85_interventions.jsonl` | `baseline` at `R_COMM` 85 again, with the safety layer's acting command changes dumped |
| `apron_slack.py` → `apron_slack.txt` | analyser estimate: hold over the pad before descent, D128's slack, and how far a landing may overrun the budget before the next take-off |
| `verify_all.txt` | `python tools/verify_all.py` on `487ddea` |

Logs of the flights are under `runs/` (local only, `.gitignore`); they replay from the commit and the seed.
