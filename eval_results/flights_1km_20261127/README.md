# The 1 km `uavsim` flight queue: twin dry runs of each flight's exact inject (2026-11-27, 07 D245)

**Every number in this folder is the twin's** (`cdawn/twin`, world `uavsim_forest_1000`). Code: `origin/main` `4f860a0`
(W9.2 merged), run from the branch `flights-1km-queue` worktree on the development Mac (macOS arm64, `.venv`). No
`uavsim` flight was started. The queue itself, with settings, pass checks and the fly order, is
[`docs/FLIGHTS_PENDING.md`](../../docs/FLIGHTS_PENDING.md).

## What is here

| File | What |
|---|---|
| `fly_twin_combo.py` | one twin flight on flight A's layout (the 0c flight's manifest: pads and GCS; the ten markers of `--seed 1734979148` at `appear_s - t_start`, `t_start` 38.742 s), fleet 24, conveyor, with an inject file in the `uavsim` runner's JSONL format applied through the twin's own panel methods; `fail_uav` by line entry is resolved at its time and the `uavsim` drone name written out; `--probe-emergency T` prints when the line's footprint is first over a grid of points with and without a turn at T (the GCS's own `_first_over`) |
| `run_one.sh` | starts one dry run in the background (`run_one.sh <tag> <args>`), output `<tag>.out` |
| `summarise.py` → `twin_table.md` | the table below, and per combined flight whether its reactions inside each behaviour's window equal that behaviour's solo run (same kinds, same drones, same decisions, times within 0.5 s) |
| `inject/inject_*.jsonl` | the inject files, as the runner takes them (`--inject`) |
| `params/params_*.yaml` | the start values, in the organisers' `params.yaml` keys (03 S22) |
| `q_flight.sh` | the `uavsim` flight script for every row (the 0c script with params, inject and the judged R_SAFE / T_MAX as arguments, plus `mission_log_check.py`) |
| `twin/twin_<tag>.json`, `twin/probe_probe1300.json` | the dry runs' records (the raw `twin/twin_logs_*` are not committed, 11 MB each) |
| `records/rc100_rs20_tm20_n24_baseline_s1_rsafe24at300.json` | `../w92_params_1km_20261126/fly_w92.py`, R_COMM 100, live R_SAFE 24 at 300 s, seed 1 (varied layout): the phase check against the live R_SAFE |
| `retired_rows.md` | the retired 500 m rows as appended to the queue |

## Results (twin)

| run | R_COMM | inject | sites | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|
| q1_none (undisturbed, Q7's prediction) | 50 | none | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| q1_outage | 50 | outage 600–690 s | 7 | 6 | 0.7935 | 25.0 | 1174.6 | 0 |
| q1_ber | 50 | BER 1e-3 900–1100 s | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| q1_emerg | 50 | new region (−300, −300) at 1300 s | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| **q1_all (Q1)** | 50 | the three above | 7 | 6 | 0.7935 | 25.0 | 1174.6 | 0 |
| **q2_tmax (Q2)** | 50 | T_MAX 10 at 300 s, 20 at 900 s | 4 | 0 | 0.6368 | 25.01 | 574.4 | 0 |
| r100_list (undisturbed at 100) | 100 | none (listing only) | 9 | 9 | 0.7931 | 21.86 | 1174.4 | 0 |
| q3_a | 100 | switch off entry 12 at 900 s | 9 | 9 | 0.7658 | 21.86 | 1174.4 | 0 |
| q3_b | 100 | switch off entry 24 (gate link) at 1500 s | 9 | 6 | 0.6792 | 21.86 | 1174.4 | 0 |
| **q3_ab (Q3)** | 100 | both | 9 | 6 | 0.6490 | 21.86 | 1174.4 | 0 |
| **q4_overlap (Q4)** | 100, R_SAFE 15 | none | 10 | 8 | 0.8282 | 20.05 | 1172.0 | 0 |
| **q5_rise (Q5)** | 50, T_MAX 10 | T_MAX 20 at 300 s | 4 | 3 | 0.8237 | 25.02 | 1174.6 | 0 |
| **q6_rsafe25 (Q6)** | 50, R_SAFE 25 | none | 5 | 5 | 0.8987 | 30.01 | 1177.2 | 0 |
| **q8_rsafe24 (Q8)** | 100 | R_SAFE 24 at 300 s | 6 | 4 | 0.5949 | 21.86 (before 300 s) | 1174.4 | 0 |

Combined against solo (`twin_table.md`): Q1's outage and BER windows are identical to their solo runs (6 and 2 reactions).
Its new-region window has the same 5 reactions and the same decisions (no turn), at 1308.2 / 1322.2 s against
1309.0 / 1323.0 s: the outage shifts the GCS's planning cycle by 0.8 s. Q3's two windows are identical to their solo
runs (47 and 92 reactions).

## Findings (twin, one layout, n = 1 each)

1. **A GCS outage makes the GCS judge drones on their pads lost**: `drone_lost_detected` `silent_on_pad` for `uav_0`,
   `uav_17`, `uav_20`, `uav_21` at 690.2 s, silence 90.2 s, the outage's own length; none in the undisturbed run. With
   the outage: 7 sites against 8, route to the mast 0.7935 against 0.8264. That the alarms cause the loss is likely,
   not shown.
2. **The new-region turn does not go out on 1 km while outer-search drones are out of range**: `sweep_turn` `turn`
   false at 1300.0 s (waiting for `uav_18`, `uav_20`), 1309.0 s (also `uav_12`) and 1323.0 s (no longer sooner:
   60.0 s both ways); the probe at 1300 s had the turn bringing the footprint over (−300, −300) in 37.5 s against 83.0 s.
3. **A live R_SAFE rise to the slider's top (24 m) at R_COMM 100 holds separation** (closest pair after 300 s 25.06 m)
   but ends the line with no successor (W9.2 F4): 6 sites against 9, route to the mast 0.595 against 0.793.
4. **At R_COMM 100 no spare bridges a switch-off** (`bridge_none` every 10 s after each; why no drone qualifies was not traced). A search-slot loss at 900 s recovers in
   454.3 s (07 D121); the gate link at 1500 s never does.

## Reproduce

```bash
cd eval_results/flights_1km_20261127
./run_one.sh q1_all --rcomm 50 --inject inject/inject_q1_all.jsonl        # and every row of the table likewise:
./run_one.sh q4_overlap --rcomm 100 --rsafe 15                            # --tmax 10 for q5, --rsafe 25 for q6
python summarise.py > twin_table.md
```

A first run on a fresh worktree designs each line cold (minutes); later runs read `runs/design_cache/`.
