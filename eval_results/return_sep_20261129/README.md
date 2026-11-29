# Returning drones meet at the line's end: `uavsim` Q4's 12.79 m and its fix (07 D262)

**Twin numbers unless a line says `uavsim`.** Code: `main` `0792b41` against branch `return-sep` (D262), run on the
development Mac (macOS arm64, `.venv`), 2026-11-29. Twin flights on flight A's layout with
`../flights_1km_20261127/fly_twin_combo.py`, fleet 24, **`--duration 3500`**.

## What happened in `uavsim` Q4

Q4 (`eval_results/uavsim_q4_20261129/`, R_COMM 100, R_SAFE 15, overlap apron, `1547526`): closest pair 12.79 m,
`gimbal_0` / `gimbal_10`, 3150 s sim (mission 3107.6 s). From the pose log (archive
`../uavsim_runs/hackatoons_20261128T172832Z.tar.gz`): `gimbal_0` climbed to the 40 m return layer at
(−440, 86) at 3045–3050 s and hovered there until 3140 s. `gimbal_10` climbed out at (−514, 43) at 3125–3135 s and
hovered there. At 3140 s `gimbal_0` set off on a straight leg to its pad (−606, −15), which passes through
(−509, 44). The safety layer moved `gimbal_10` off from 3147 s, too late: 12.79 m at 3150 s. `gimbal_10` then went
back to (−514, 43) and waited there until 3230 s before going home.

## Why (the code)

The end rule (07 D114, `Schedule.with_line_end`) empties the line from the far end, one drone a step, on pause
steps. A drone leaving from an inner slot climbs on its slot and **waits over its exit point on the return layer**,
then sets off so that it arrives over its pad `Chain.time_home_s` after its step (`Schedule._home_departs`). The next
drone leaves one step later from one slot nearer the mast, a point on the earlier drone's way home. When
`time_home_s` is longer than a step, the earlier drone is still waiting as the next one climbs out. It then flies home
through the waiting drone's point, both on the return layer. Nothing checked return-layer traffic against
itself. 07 D117 had met the same flaw ("a first version that kept D111's waiting over the exit point broke 25 m")
and fixed it for a T_MAX drop's unwind only.

**The schedule itself plans it** (`sched_pairs.py`, every line entry's `Schedule.where` sampled every 0.5 s, no
flight; `sched/base_*.txt`):

| R_COMM / R_SAFE / T_MAX (min) | step (s) | `time_home_s` | closest planned pair, `main` | D262 |
|---|---|---|---|---|
| 100 / 15 / 20 (Q4) | 82.9 | 120.7 | **3.07 m** (entries 33/34, 3107.5 s) | ≥ 20 m |
| 100 / 20 / 20 (Q3, R2) | 90.9 | 117.9 | 20.74 m (inside the 25 m buffer) | ≥ 25 m |
| 50 / 25 / 20 (Q6) | 62.2 | 92.9 | **3.14 m** (entries 40/41, 2965.5 s) | ≥ 30 m |
| 75 / 20 / 20 | 62.2 | 122.5 | **2.04 m** (entries 42/43, 3085.5 s) | ≥ 25 m |
| 50 / 20 / 20 (Q7, the hand-in) | 74.0 | 81.7 | ≥ 25 m | the same (end unchanged) |
| 50 / 15 / 20; 50 / 20 / 10 (Q5's start); 100 / 20 / 10 | | | ≥ min_sep | the same (end unchanged) |
| 500 m forest, fleet 20, 50 / 20 (Q9) | 69.5 | 74.1 | ≥ 25 m | the same (end unchanged) |

**Why the twin dry run showed 18.97 m:** the queue's dry runs stop at mission 2400 s (`fly_twin_combo.py`
`--duration` default), and the end rule's unwind runs from about 2230 s to about 3450 s. Flown to 3500 s, the twin
gives **1.85 m for the same pair at the same time** (`uav_0` / `uav_10`, 3107.6 s; `records/base_q4_long.out`).

## The fix (07 D262)

`with_line_end` checks the waits (`Schedule._end_waits_meet`). For each pair of leavers, toward every apron pad,
sampled every 0.25 s with a margin of half the distance flown in that time, it tests whether the earlier one's way
home passes within `min_sep_m` (R_SAFE + buffer, read from the inputs) of the later one climbing out or waiting. If
they meet, the end is D117's unwind (`_space_unwind`): each leaver flies home at once and descends on arrival, and
each step comes as soon as the apron takes the lander, never later than the clock's step. Ends with no meeting fly
as before. The check is made again after a skip (07 D205/D242) or a sweep turn, which move the leavers
(`_decide_end`). A drop's replan clears it (`end_step`). The check costs at most 0.08 s on these lines.

## Twin check: paired, to 3500 s (`table.md`, `records/`)

`python summarise.py <main flights dir> <fix flights dir> fixD`; route to the mast as `metrics.py` computes it
(connected share of airborne drone-samples), over the whole run and over 0–2400 s.

| run | sites `main` → D262 | inside 10 s | route to the mast, to 2400 s | route to the mast, whole run | closest pair (m) | hard-constraint events |
|---|---|---|---|---|---|---|
| Q4 (100, R_SAFE 15) | 10 → 10 | 7 → 7 | 0.8285 → 0.8284 | 0.7945 → 0.7818 | 1.85 → 18.97 (take-off, 134 s) | **1 → 0** |
| R_COMM 100 undisturbed | 9 → 9 | 8 → 8 | 0.8027 → 0.8033 | 0.7853 → 0.7726 | 20.64 → 25.0 | 0 → 0 |
| Q3 (100, two switch-offs) | 9 → 9 | 6 → 6 | 0.6997 → 0.6998 | 0.7046 → 0.6817 | 20.64 → 25.0 | 0 → 0 |
| R_COMM 50 (Q7's settings) | 10 → 10 | 6 → 6 | identical | identical | 25.0 → 25.0 | 0 → 0 (event-identical) |
| Q1 (outage, BER, region) | 10 → 10 | 6 → 6 | identical | identical | 25.0 → 25.0 | 0 → 0 (event-identical) |
| Q5 (T_MAX 10 → 20 at 300 s) | 8 → 8 | 4 → 4 | 0.7931 → 0.8149 | 0.7287 → 0.7375 | 22.82 → 25.0 | 0 → 0 |
| Q6 (50, R_SAFE 25) | 5 → 5 | 5 → 5 | 0.8987 → 0.8997 | 0.8924 → 0.9017 | 2.35 → 30.01 | **2 → 0** |
| R_COMM 75 | 10 → 10 | 7 → 7 | 0.9244 → 0.9250 | 0.9063 → 0.9155 | 1.53 → 25.0 | **2 → 0** |

**Gate (brief: 0 hard-constraint events, sites and route to the mast not worse than `main`):** 0 events in 8 of 8
(`main` 5). Sites and inside 10 s are equal in 8 of 8. Route to the mast to 2400 s is equal or higher in 8 of 8 (Q4
−0.0001). **Missed on the whole run in the three R_COMM 100 cases** (−0.013, −0.013, −0.023): the fast end brings
line drones home sooner, so outer-search drones still out lose the chain earlier, after 2400 s. Q5's end changes
only on the successor line's end (entries 22/23 planned 22.2 m apart at 2903.6 s; `main`'s twin run shows that
pair at 22.82 m).

A first version that took D117's unwind for every end failed the gate. Q5's route to the mast fell 0.79 → 0.60 to
2400 s, and it refused every D205/D242 skip, because `_with_skip` reads any `fast` step as a drop in force. Those
runs are not kept. The present version re-decides the end after a skip or turn and refuses skips only for a drop's
own fast steps.

**After rebasing onto `main` `d75bec0` (D259 + D261 merged; `records/baseR_*`, `fixR_*`, to 3500 s):**

| run | code | sites | inside 10 s | route to the mast, whole run / to 2400 s | closest pair (m) | D121 recovery (s) | hard-constraint events |
|---|---|---|---|---|---|---|---|
| Q3 | `main` `d75bec0` | 9 | 6 | 0.7513 / 0.7610 | 20.64 | 726.8, 0.0 | 0 |
| Q3 | D262 rebased | 9 | 6 | 0.7306 / 0.7612 | 25.0 | 726.8, 0.0 | 0 |
| R_COMM 50 (Q7) | `main` `d75bec0` / D262 rebased | 10 / 10 | 6 / 6 | 0.7818 / 0.8021 both | 25.0 | — | 0 / 0 (event-identical) |
| Q4 | D262 rebased | 10 | 7 | 0.7818 / 0.8284 | 18.97 (take-off, 134 s) | — | 0 |

Tests: `tests/test_end_rule_return_layer.py` (fails on `main`: entries 33/34 planned 1.97 m apart at R_COMM 100 /
R_SAFE 15, 40/41 2.35 m at R_COMM 50 / R_SAFE 25; passes on D262). `test_conveyor_protocol.py`'s end-rule test now
asks for no longer sortie and no later step instead of equal ones. 23 conveyor test files: 131 passed, 1 skipped.

## Which `uavsim` flight proves it

Q4 again (`params_r100_rs15.yaml`, R_SAFE 15 at R_COMM 100) on a commit with D262: pass is no airborne pair below
15 m after the line's end (`uavsim_bag_check.py --r-safe 15`), plus the end's leavers flying home at once (no hover
over an exit point on the return layer in the pose log). Q6 (R_SAFE 25) flies the same end and would show it at
R_SAFE 25. On `main` as it stands, Q6 is planned 3.14 m apart (twin 2.35 m, 2 events) and would fail like Q4.
