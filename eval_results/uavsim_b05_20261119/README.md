# B05, 2026-11-19: the undisturbed flight on B04's step 2 gate code, and the two-flights-at-once retry

Brief [B05](../../docs/briefs/B05_conveyor_on_the_real_fleet.md); 07 D149. Started by the reviewer of B10, before B05's
worker. **Nothing here is checked yet**: B05 step 0 collects the archives and fills the table.

## The undisturbed flight (container `meity_uav_challenge`, host network)

| | |
|---|---|
| Started | 2026-11-18 19:00:34 UTC (2026-11-19 00:30 IST), `docker exec -d meity_uav_challenge bash -c "bash /workspace/test/b04check_flight.sh > /workspace/test/cdawn_runs/b04check_flight.log 2>&1"` |
| Script | [`b04check_flight.sh`](b04check_flight.sh): B10's `b10_flight.sh` with only the code folder, the seed and the output name changed (`diff` in 07 D149) |
| Code | `affc43e` (`main`), a `git archive` copied to `test/cdawn_affc43e` (`COMMIT` file). `git diff c98d04e affc43e -- cdawn/autonomy cdawn/comms cdawn/twin cdawn/eval cdawn/models scenarios` is empty: B04's step 2 gate code (07 D146) |
| Case | `b10_fleet19_headless.yaml` (19 drones), `b09_params_r50.yaml` (`R_COMM` 50, `T_MAX_BATTERY` 20, `R_SAFE` 20), `--policy-mode conveyor --duration 3600`, no `--launch-until` |
| Layout | **`--seed 911854670`**, new (drawn with `secrets.randbelow(2**31-1)` on the Mac, 2026-11-19); not B10's 836204161 |
| Schedule, checked before the launch | offline on the Mac from B10's manifest on `affc43e`: 15 slots, 7 link, split, 87.04 %, 4.8 m/s, period 69.47 s, `fleet_needed` 19, the same as B10's logged `conveyor_schedule`. The script checks it again on the machine before it flies |
| Run folder on the machine | `test/cdawn_runs/b04check_flight_20261118T190034Z/`, log `test/cdawn_runs/b04check_flight.log`; `uavsim up` finished 19:02:14 UTC |
| Estimate | about 6 wall hours (B10: 0.149 of real time) |

## The two-flights-at-once retry (07 D134; container `meity_par2`, bridge network)

How each container runs: [`docker_inspect.txt`](docker_inspect.txt) (home paths shortened to `~`).

- `meity_par2` is new. It was started from the saved image `cdawn/meity-uav-challenge:w1-20261116` with:
  `docker run -d --name meity_par2 --init --network bridge -w /workspace -v ~/pushpak/meity_par:/workspace -v ~/pushpak/meity_grand_challenge/test/cdawn_runs:/main_runs:ro -e GZ_PARTITION=cdawnpar -e GZ_IP=127.0.0.1 -e ROS_DOMAIN_ID=37 -e ROS_LOCALHOST_ONLY=1 cdawn/meity-uav-challenge:w1-20261116 sleep infinity`.
- `~/pushpak/meity_par` is its own copy of the organisers' repository (`d42d39e`), made on 2026-11-16. The 2026-11-17
  attempt (`meity_par1`) already used it. So the "own copy" of 07 D134 was not the difference; the discovery isolation is.
- `meity_par1` (2026-11-17, `theamanansari/meity-uav-challenge:latest`, bridge, no `--init`, about 30 dead processes) was
  stopped with `docker stop`, not removed.
- Watcher: [`par_watch.py`](par_watch.py), `docker exec -d meity_par2 bash -c "python3 /workspace/test/par_watch.py > /workspace/test/cdawn_runs/par_watch.log 2>&1"`,
  from 2026-11-18 19:07 UTC. Every minute it writes `~/pushpak/meity_par/test/cdawn_runs/par_watch.tsv`: wall time, the
  main flight's last runner time, the second flight's, the main flight's 15-minute rate and its lone rate. It writes
  `par_stop` on the stop rule.
- Chain: [`par2_side.sh`](par2_side.sh). It flies 1 drone (`w1_one_drone_headless.yaml`), then 4
  (`b03_fleet4_headless.yaml`), frontier mode, 240 s each. Then the real case: 19 drones, `affc43e`, `--seed 2014416983`
  (a second fresh layout). Each step runs only if the one before passed. Its start and result: below.

**Outcome (07 D150): failed, fly one at a time.** The chain started at 20:26:21 UTC (`docker exec -d meity_par2 bash -c "bash /workspace/test/par2_side.sh > /workspace/test/cdawn_runs/par2_side.log 2>&1"`) and stopped itself after the 1-drone step at 20:38:24.
- That step took off, flew 238 s and reported marker 1, and its runner exited 0. There was no start-up freeze.
- It logged one lockstep warning (`Drained n packets: 1`).
- The undisturbed flight's rate was 0.205 alone, 0.171 beside it (−16.6 %), and 0.203 alone again.

Files: `side_step_rate.txt` (per-minute rates and the three means) and `side_step_raw.txt` (the watcher's TSV, the chain log and the warning lines).
