# B02 seventh review: evidence (2026-11-18)

Reviewer of brief [B02](../../docs/briefs/B02_calibrated_twin_and_conveyor_line.md), seventh session (F6's split chain,
07 D133, D135), on the Mac (macOS arm64, `.venv`), a fresh session. **Every flight here is in the twin** (calibrated,
`uavsim_forest_500`, `policy.mode: conveyor`, seed 1), flown from clean git worktrees of `487ddea` (the 16-slot line,
B09's flight 3) and `9a769af` (the split chain, = `7110f51` + item (a)). Nothing here was flown in `uavsim`.

| File | What |
|---|---|
| `recompute_tables.py` → `recompute_tables.txt` | `pair50.txt` and gate item 4 (`w33f6_20261118/gate4.md`, read as 07 D126) recomputed from the `runs.jsonl` files alone, no `cdawn` import; and recovery both ways (the driver's `recovery_whole_again_s`, which `gate4.md` prints, and the batch metric `conveyor_recovery_s`, 07 D121) |
| `recompute_raw.py` → `recompute_raw.txt` | two batch runs at `R_COMM` 50 (`fail1` seed 1, `combined` seed 4) from their raw `events.jsonl` / `judge.jsonl` (no `cdawn` import): connectivity, closest pair, finds, reports inside 10 s, longest sortie, D121 recovery, against `runs.jsonl` |
| `compare_refly.py` → `compare_refly.txt` | three re-flown runs on `9a769af` (`baseline` and `fail1` at 50 from the check set, `combined` at 50 from the batch) against the worker's, field by field |
| `fly_failtimes.py`, `run_flights.sh` → `flights_487ddea/`, `flights_9a769af/`; `failtimes_table.py` → `failtimes_table.md` | `fail1` (one drone lost, role any) at 450, 525, 600, 675, 750, 825, 900, 1050 s, `R_COMM` 50, both commits: the batch's ten `fail1` seeds are one flight, so this is the first spread of the trade-off |
| `fly_fleet.py`, `run_spares.sh` → `spares_9a769af/`; `spares_table.md` | the split chain with one or two drones above the analyser's fleet on their pads: do hand-overs shorten recovery? |
| `spare_r100_pair.txt` | the 20.67 m closest pair of `fail1` at 100 with a spare: the failed drone's wreck falling from the return layer past a slot |
| `conn_windows.py` → `conn_windows_batch.txt` | connectivity by 300 s window, 16-slot line against split chain, the batch's seed 1 at 50 |
| `unrouted_by_state.py` → `unrouted_by_state.txt` | airborne drone-seconds with no route to the mast by drone state (B09 follow-up (d): the waiting entrant) |
| `waiting_point.py` → `waiting_point.txt` | the analyser's waiting point against the mast and the gate at `R_COMM` 50 / 60 / 75 / 100 on both commits (estimate) |
| `same_at_75_100.txt` | which gate-batch runs at 75 and 100 differ between `w33_20261118/` and `w33f6_20261118/` (only `endurance_drop`) |
| `verify_all_9a769af.txt` | `python tools/verify_all.py` on `9a769af` |

Logs (`logs/` folders) stay local (`.gitignore`).
