# Brief B02, fourth session (2026-11-17, Windows 11 x86-64, `.venv`, Python 3.13)

Clock slots for the conveyor line: the protocol harness in metres (step 1), clock slots (step 2), the
agent flying them in the calibrated twin (step 3), and the repair ideation (step 4). Everything here
was run in this session; the commands are below each heading.

## Step 1: the harness in metres, and the committed protocol (07 D81) measured against it

`cdawn/eval/conveyor_harness.py` (physics, cases, scoring), `tools/conveyor_gate.py` (the matrix).
The D81 protocol runs through `d81_pilot.py`, which uses `d81_conveyor.py` (the committed module at
`744e419`, copied) and the old test's on-board logic and launch rule; only the movement in metres is
added (the same two-phase step, entry and exit the clock pilot flies).

    python tools/conveyor_gate.py --fleet eval_results/b02_worker4_20261117/d81_pilot.py:make_fleet \
        --rcomm 50 --seeds 1 --out eval_results/b02_worker4_20261117/step1_baseline_d81_rcomm50_seed1

- `step1_baseline_d81_rcomm50_seed1.{md,jsonl,log}`: every case at 0, 30, 60 and 100 % loss, **seed 1
  only** (96 runs). The full five-seed matrix was started (`step1_baseline_d81_rcomm50_full_partial.log`,
  42 runs, every one failed) and stopped: about 250 s per run, some 6.5 h for 384 runs.
- Why it fails: in metres the entrant waiting near the apron and the drone in slot 2 are out of
  radio range of each other during a step; the silence becomes a LEAVE, the chain restarts, and drones
  fly into each other's slots. At 400 s of a fill with no loss it held one drone, on its fifth launch.

## Step 2: clock slots (`cdawn/autonomy/conveyor.py`, 07 D92)

    python tools/conveyor_gate.py --fleet cdawn.eval.conveyor_harness:clock_fleet --rcomm 50 \
        --out eval_results/b02_worker4_20261117/step2_attempt<k>_rcomm50

| attempt | what | runs passed at 0 / 30 / 60 / 100 % | closest pair | file |
|---|---|---|---|---|
| 1 | clock slots, a drone holds when a heard drone is predicted within `R_SAFE` + buffer of its next setpoint (rule 2) | 17/17, 75/85, 52/80, 80/80 (**partial**: 262 of 384 runs, stopped when the session's background jobs were) | 21.73 m | `step2_attempt1_rcomm50_partial.log` |
| 2 | no hold (07 D93); legs at constant speed | 24/24, 120/120, 120/120, 120/120 | 25.01 m | `step2_attempt2_rcomm50.md` |
| 3 | legs start and stop at `vehicle.a_max_mps2`, slides follow a smoothstep (07 D92) | all 384 | 25.04 m | `step2_attempt3_rcomm50.md` |
| 3b | the same; case driver samples "the drone at slot k" after the slide (a loss at slot 16 killed nobody in 3) | all 384 | 25.04 m | `step2_attempt3b_rcomm50.md` |
| 3c | the same; case driver also waits for the entrant to reach the gate (a loss at slot 1 killed nobody in 3b) | all 384: **the gate result** | 25.04 m | `step2_attempt3c_rcomm50.md` |

The matrix has 384 runs: 24 cases × (1 + 3 × 5). Attempt 1 completed 262 of them.

The "chain whole again" column of attempt 2 is wrong (it asked for every slot held for a whole
period, which no step allows) and was fixed before attempt 3 (`Harness.full_since`). Separation is
unaffected. "Whole again" is reported, not asserted (gate item 2). With no repair the hole rides out
one slot per step, and a lost drone's next turn on the roster opens a new hole `fleet_needed` steps
after its last entry; "never" for two losses and the 300 s case is that.

## Step 3: the agent on clock slots in the calibrated twin

    python eval_results/b02_worker4_20261117/fly_step3.py --profile baseline --rcomm 100 --seed 1 --out eval_results/b02_worker4_20261117/step3_twin
    python eval_results/b02_worker4_20261117/fly_step3.py --profile fail1    --rcomm 100 --seed 1 --out eval_results/b02_worker4_20261117/step3_twin

**`step3_twin_final/`** holds the result: `baseline_s1_r100.json`, `fail1_s1_r100.json` and their logs, flown
on the committed code. `step3_twin/` is the same pair flown earlier on the same behaviour (identical
metrics; it lacks the count of interventions that changed a command). In both, the per-phase fields
`interventions_by_state` / `acting_by_state` are **unreliable**: they label each intervention with the
drone's entry step at the end of the run, not at the time. Use `step3_interventions_trace.txt` (the
first 1400 s, labelled live) instead. Metrics by `cdawn.eval.metrics` from the logs, as the batch computes them; recovery = seconds from the loss until
every slot is held again (1 s state log). `step3_twin/logs_run1_driver_crashed/`: the first pair, flown
before 07 D94 (its driver crashed after the flight reading the log; `metrics_from_logs.py` reads it):
the `fail1` run there has the one separation violation that D94 fixes.

Logs are gzipped (`events.jsonl.gz`, `judge.jsonl.gz`; the `run_dir` in each JSON names the folder);
`python eval_results/b02_worker4_20261117/metrics_from_logs.py <run folder>` reads them. The earlier
pair's logs (`step3_twin/logs/`, 36 MB, the same metrics as the final pair) were moved outside the
repository, to `../b02_worker4_logs_duplicate/` on the development machine.

`frontier_hash_before.txt`, `frontier_hash_after.txt`: `tests/test_truth_checks._state_hash` for seeds 7
(900 steps), 1 and 4 (3000 steps) in frontier mode before the agent changed and after: identical.

| `R_COMM` 100, seed 1, fleet 18 (14 slots) | `baseline` | `fail1` (uav_0 lost at 600 s) | Part 1 baseline, old planner, fleet 8 (`w33cal_20261116`, seed 1): `baseline` / `fail1` |
|---|---|---|---|
| connectivity | 98.2 % | 96.4 % | 32.2 % / 37.1 % |
| reports inside 10 s | 10 of 10 | 10 of 10 | 3 / 3 |
| markers found | 10 of 10 | 10 of 10 | 9 of 10 / 9 of 10 |
| appearance → detection, mean | 382.9 s | 382.9 s | 229.5 s / 335.4 s |
| closest pair (judge) | 25.0 m | 25.0 m | 12.65 m / 17.98 m |
| separation violations, collisions, fence exits, flat batteries, overtime sorties | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 | 62, 0, 0, 0, 0 / 3, 0, 0, 0, 0 |
| longest sortie | 1165.4 s | 1165.4 s | 1114.2 s / 1121.0 s |
| safety-layer conflicts flagged / changing a command | 4354 / 3218 | 4016 / 2959 | not logged |
| every drone home at 2400 s | **no** (18 still flying: nothing unwinds the chain yet) | **no** (17) | |
| chain first full | 986 s | 1060 s | |
| recovery, no repair (every slot held again) | | 460 s | |

Appearance → detection: sites appearing after the chain is full are found 0–18 s later; those
appearing during the fill wait 339–948 s (per site, the first baseline flight's logs). The fill takes 14
steps at the 69.9 s fill period.

## Step 4: repair by ideation

No repair built (07 D97). Options in docs/08 §7, I15–I18; the floor (I15) stays in force.
