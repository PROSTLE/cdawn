# B10 — the split chain's first flight in the organisers' simulator (`R_COMM` 50, 19 drones), 2026-11-18

Brief [B10](../../docs/briefs/B10_split_chain_flight_in_uavsim.md), plan step W2.9, decisions 07 D137, D138. **Not a result
for the report until a reviewer has re-run H1–H5 from the pose log.** Every figure is from `uavsim` unless it says twin.

**Code flown: `68cbef1`** = `7cf2bf5` (the split chain `7110f51`, item (a) `8b051ae`) plus brief B10 step 1 in the runner
(`cdawn/backends/uavsim/runner.py`: the safety layer's records in `mission_end`, `split` / `design_wall_s` in the schedule
summary). `git diff 7cf2bf5 68cbef1 -- cdawn/autonomy cdawn/twin cdawn/eval cdawn/comms` is empty.

| File | What / command |
|---|---|
| `verify_all_step1.txt`, `verify_all_step2.txt` | `python tools/verify_all.py` after step 1 (350 passed) and step 2 (353 passed), 1 skipped each, every audit passes |
| `fly_twin.py`, `twin_fleet19_r50_tmax20.json`, `twin_fleet19_r50_tmax20_mission_end.json`, `twin_dry_run.log` | Step 3, the twin dry run: `python eval_results/uavsim_split_20261118/fly_twin.py --fleet 19 --rcomm 50 --tmax-min 20 --duration 3600` (seed 1, `baseline`); the `_mission_end` file holds the twin's `mission_end` and its safety layer's list |
| `b10_fleet19_headless.yaml` | The scenario on the machine: B03's `b03_fleet20_headless.yaml` with `name: cdawn_b10_fleet19`, `count: 19` |
| `b10_flight.sh` | Step 4, run detached in the organisers' container (`docker exec -d … bash /workspace/test/b10_flight.sh > cdawn_runs/b10_flight.log`). Parameters: B09's `../uavsim_conveyor2_20261118/b09_params_r50.yaml` (`R_SAFE` 20, `R_COMM` 50, `T_MAX_BATTERY` 20) |
| `step2_flight3/` | Step 2: the three tools and the new `tools/uavsim_split_check.py` on B09's flight-3 archive from this code. `conveyor_check`, `line_check`, `apron_gap` `.txt` / `.json` are byte-identical to `../uavsim_conveyor2_20261118/` (`*.err`: the schedule was rebuilt with `formation._design_classic`). Commands: B09's README, with `--json`/output paths here; split check: `python tools/uavsim_split_check.py A EV --manifest M --params P --conveyor-json step2_flight3/conveyor_check_flight3.json --markers 0,1,6,9` |
