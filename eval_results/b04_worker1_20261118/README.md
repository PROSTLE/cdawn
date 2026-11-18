# Brief B04, first worker session (2026-11-18)

Brief [B04](../../docs/briefs/B04_communication_under_disturbance.md). **Twin only** (calibrated, `uavsim_forest_500`,
macOS arm64, `.venv`); nothing here was flown in `uavsim`. Flown from git worktrees of fixed commits; `runs/` stays
local (`.gitignore`), the committed evidence is in the step folders.

## Scripts

- `fly_vary.py`: B02's flight driver (`../b02_worker5_20261117/fly.py`) with the seed varying the flight (step 0).
- `replay_hash.py`: one run from a given tree, printed as a SHA-256 of its event and truth logs (provenance left out;
  `--strip-new` drops only what step 0 adds to the logs: a loss's slot keys and `mission_end.home`).
- `check_table.py`: B04's check-set table (D121 recovery per loss with its slot, all_home by F10, loss alarms).
- `check_set.sh`: B04's check set (B02's seventeen flights, `fail1` at 50 at 450 / 675 / 900 s, gate item 2 at
  50 / 75 / 100), then `check_table.py`.
- `step0_gate.sh`: step 0's gate runs.

## Step 0 (measures first)

`step0/` (code: the step 0 commit; old: `0f7dc33`, the commit before it):

- `replay_hash.jsonl`: frontier `baseline` and `fail1` at 100 (seed 1), `fail1` at 50 (seed 2), conveyor `baseline`
  at 100 and `fail1` at 50 (seed 1), each on both trees. **Every pair has the same hash**: without `--vary` the
  frontier and the conveyor fly bit for bit as before.
- `replay_vary.jsonl`: conveyor `fail1` at 50, seed 1, varied, flown twice: **same hash**.
- `vary_fail1_r50.md` / `.jsonl`: ten varied seeds of `fail1` at 50 (`fly_vary.py`): ten different loss times
  (506.8–1047.0 s), connectivity 54.0–82.2 % (ten values), 0 collisions, separation violations, fence exits, flat
  batteries and overtime sorties, closest pair 25.00 m, every drone home; D121 recovery 555.8–764.2 s in three
  losses, never in seven.
- `../verify_all_step0.txt`: `python tools/verify_all.py` on the step 0 code.
