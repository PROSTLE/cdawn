# 08 I35: a spare bridges after a lost link drone (twin only)

Diff for B05, who owns `cdawn/autonomy` (07 D160). It is based on `ed63bd4`, the same code as `2d0062b`. Every number on this page is from the **twin**. Nothing here has flown in `uavsim`.

## Why no spare bridged (B05's switch-off case)

The case: seed 1, fleet 20, `R_COMM` 50, `T_MAX_BATTERY` 20 min, conveyor. The drone on entry 17 (link slot 3) is switched off at 700 s. This is the same job as `../uavsim_b05_20261119/switchoff/bridge_probe.py`.

`apron_gaps.py` flies the case to 712 s. It then asks the planner's own separation check (`bridge._Check`) when the spare's pad (-374, -9) is clear. Output: `apron_gaps.txt`.

- **Take-off:** the take-off column is clear for launches at 766–782 s, 834–852 s, 1252–1268 s and from 2067 s.
- **Descent:** the 49 s descent column is clear only for descents at **767–768 s, 836–837 s, 1253–1254 s**, then not again until **2067 s**. Pads 6 m apart sit inside one separation (25 m), and the line launches and lands beside the spare's pad all the time.
- **The planner's leaves:** `bridge.plan` tries leaving the hole only at its end (1469.7 s) or up to 1.5 periods before it. From those leaves the first clear descent is 2067 s.
- **The result:** its only route is a launch at 1252 s with landing at 2116 s. The spare holds the lost drone's turn 36 (07 D118), which takes off at 1789.8 s. So the GCS refuses the route and logs `bridge_none`, 79 times in `uavsim`.

A bridge launched at 766 s that relays until about 1206 s and lands in the 1254 s gap is clear and down in time for turn 36. The search never tried it.

## The change

- **`bridge.plan(..., land_by=inf)` runs in two passes.**
  1. The search exactly as before (07 D144, D178). Its route is kept when it is down by `land_by`.
  2. Only otherwise, the same search with the deadline. When the leaves near the hole's end find no landing, it also tries leaving early, for the latest clear descent before the deadline (`early_leave`).
  - Pass 2 takes a route only if it relays at least as long as it flies to and from the hole (`worth`). Connectivity counts every airborne drone, and the spare is often out of reach on its way out and home. Without this rule, `fail1` seed 4 at 100 got a 21 s relay for 214 s airborne, and connectivity fell from 97.93 % to 97.83 %.
  - Every route is checked by the same `_Check` samples as before. The two passes share the take-off, descent and relay-layer caches, so pass 1 costs what the old search did (8.7 s on both trees for the slowest case in `tests/test_bridge.py`, on a loaded Mac).
- **`gcs._conveyor_bridges`** passes `land_by = min(last landing - landing budget, the spare's next turn's take-off - landing budget - swap)`. These are the two refusals it already applies afterwards; they stay in place.
- **Tests (`tests/test_bridge.py`):**
  - the route check is moved into a helper, `_assert_clear_stacked_in_reach`, unchanged;
  - `test_a_deadline_gives_a_shorter_bridge_that_is_down_in_time`: B05's case with the deadline set by the lost drone's next turn;
  - `test_a_deadline_keeps_a_route_that_meets_it_and_refuses_a_bridge_not_worth_flying`.

  Both fail on the code before, which has no `land_by` argument.

## Results (twin)

**B05's switch-off case**, run with `../uavsim_b05_20261119/switchoff/fly_twin_switchoff.py --entry 17 --t 700`; files `twin_switchoff_main.json` and `twin_switchoff_fix.json`:

| | main | fix |
|---|---|---|
| bridge | none | launch 766 s, relays 824–1206 s, down 1303 s |
| spare's turn 36 | flown at 1790 s | flown at 1790 s (same sortie, 1174.4 s) |
| connectivity | 80.86 % | **87.65 %** |
| sites, inside 10 s | 10, 10 | 10, 10 |
| closest pair; hard-constraint events | 25.0 m; 0 | 25.0 m; 0 |
| all home | yes | yes |

**B05's bridge gate** (`../b05_recall_20261119/fly_b05gate.sh`: `fail1`, `relay_loss`, `drop_rot900`, `drop_rot1200`, `combined` × `R_COMM` 50 and 100 × seeds 1–5, fleet `fleet_needed` + 1). Both trees were flown with `run_checks.sh`. Each result file was compared whole, apart from `run_dir` and `wall_s` (`compare_i35.py`, output in `gate_compare.txt`).

**42 of 50 are identical.** All 8 that differ are flights where the old code ordered no bridge. **0 hard-constraint events in any flight.** Longest sortie 19.59 min on both trees, none over the limit.

| profile, R_COMM | flights | connectivity main | fix | reports inside 10 s main | fix |
|---|---|---|---|---|---|
| combined, 100 | 5 | 90.20 % | 92.82 % | 10.0 | 10.0 |
| combined, 50 | 5 | 63.32 % | 64.52 % | 6.8 | 7.2 |
| relay_loss, 100 | 5 | 96.59 % | 97.13 % | 10.0 | 10.0 |
| relay_loss, 50 | 5 | 82.99 % | 85.96 % | 8.4 | 9.2 |
| fail1, drop_rot900, drop_rot1200 (50 and 100) | 30 | identical | identical | identical | identical |
| all | 50 | 90.33 % | 91.06 % | 8.92 | 9.04 |

**Two flights to look at:**

- **`combined` seed 5 at 100: 91.11 % → 90.81 %.**
  - The bridge closed the first hole: 9–10 drones were cut off from the mast from 752 to 1026 s on main, none on the fix.
  - But the spare was airborne from 677 s and down at 1321.8 s. At 1068.8 s the second loss's turn 31 came up for hand-over, and only drones on their pads are fit (07 D118), so nobody took it. Its hole then crossed the line from 1603 to 2580 s.
  - The spare was ready again (down plus landing budget plus swap) by about 1453 s, and turn 31 entered at 1549.8 s.
  - **Possible follow-up, not in this diff:** the turn keeper could count a bridging spare as fit from its bridge's ready time, so it can still take such a turn.
- **`combined` seed 4 at 100:** closest pair 24.34 m → 24.27 m. `R_SAFE` is 20 m and there are 0 violations; main is already below the planned 25 m in this flight.

**B02's check set** (`../b02_worker7_20261118/check_set.sh`: 13 plain, 2 with `uavsim`'s take-off delays, 4 drops; seed 1). Both trees were flown and compared the same way (`check_compare.txt`): **17 of 17 identical**, 0 hard-constraint events.

**Tests:** `python -m pytest -q` on the fix: 517 passed, 3 skipped.

## What `uavsim` must show

B05's switch-off flight (`../uavsim_b05_20261120/switchoff_8815fa2/`) re-flown on the fix should show:

- `bridge_ordered` for entry 17 soon after the loss instead of 79 `bridge_none`;
- the spare's landing inside its apron gap, judged by `tools/uavsim_apron_gap.py`;
- turn 36 flown;
- H1–H5 passing.

## B05 review and merge (2026-11-21, 07 D196)

Applied on `origin/main` `84525cb` (with 07 D195, the blackout rejoin). One conflict in `gcs._conveyor_bridges`:
D195's `ready = r.ready_s(s)` kept, the spare's next turn computed once before `bridge.plan`. Review: fair play and no
hardcoding pass; every new route is sampled by the same `_Check` as before, and its landing is inside
`T_MAX_BATTERY - landing_reserve` (the deadline is never later than `t0 + limit`).

**Found with D195 (`b05_merge/blackout_compare.md`):** on D195's blackout set (bit-error rate 1 over the fill period,
20 flights, `../b05_blackout_20261121/fly_blackout.py`) I35 as sent made things worse than main: reports inside 10 s
149 → 137, connectivity 0.888 → 0.862, fully connected again after the radio returns 253.5 → 349.2 s (means),
0 hard-constraint events. Two mechanisms, each now guarded in `gcs.py`:

1. **Just after a blackout no drone is heard steadily, and every drone the GCS could not hear is "lost".** A drone
   last heard on its pad just before its launch leaves a "hole" on the turn it is in fact flying; I35's search found a
   spare a route over it 0.8 s after the radio returned (`blk_late` seed 1 at 100: uav_9, entry 10;
   `steady_at_330.py`: 8 drones heard, 0 steady). The spare took the apron's take-off windows and three rejoins
   slipped 5-7 min. **Guard:** no lost-drone hole while no drone is heard steadily; the drone is heard again by then.
   At `R_COMM` 100 this alone gave main's figures back.
2. **A drone cut off beyond empty missed slots is taken for lost** (`R_COMM` 50: uav_6, uav_9), and a spare was sent
   over its slot before the rejoins that reconnect it. **Guard:** D195's inside-out rule now holds back every hole,
   lost drone's or missed, while a younger missed entry is still empty (outboard of an empty slot a bridge has no
   route to the mast).

Both guards act only when no drone is steady or a drone has reported a missed turn.

| check (twin) | result |
|---|---|
| D195's blackout set, 20 flights | **identical to main** in every flight (55 of 70 refilled, 149 inside 10 s, connectivity 0.888); I35 alone 137 / 0.862; with guard 1 only 142 / 0.880 (`blackout_merged_only/`, `blackout_guard1/`, `blackout_final/`) |
| B05's bridge gate, 50 flights | **identical to I35's own fix flights** (50 of 50, `gate_vs_i35_fix.txt`; the first 32 flown before guard 2, which cannot act in them: no flight misses a turn), 0 hard-constraint events |
| B02's check set, 17 flights (with `gcs_outage`) | **identical to I35's own fix flights** (17 of 17, `check_vs_i35_fix.txt`), 0 hard-constraint events |
| B05's switch-off case | identical to I35's fix: bridge launched 766 s, connectivity 87.65 %, 10 of 10 inside 10 s, 25.0 m (`../twin_switchoff_b05merge.json`, `twin_switchoff_guard1.json`) |
| full suite | merged, before the guards: 524 passed, 3 skipped (`../pytest_b05merge.txt`); final code: 524 passed, 3 skipped (`b05_merge/pytest_final.txt`) |

**Known issue, being fixed (B05): no bridge for the switch-off at 700 s in Flight 1's case.** Flight 1's twin dry run
(`../uavsim_b05_20261121/flight1/`: the user's console blackout, bit-error rate 1 from 127.6 to 256.6 s, then entry 17
switched off at 700 s) shows the rejoins but no bridge. The rejoin routes do not block the spare's descent column (the
same clear descents with and without them: `apron_gaps_flight1.txt`). The spare is taken: during the blackout the GCS
took uav_4 (alive, cut off on station) for lost at 132.8 s and handed its next turn 24 to the spare at 258.8 s; uav_4
was heard again only at 755 s, when it got another turn (29), while the spare kept turn 24 (take-off 956.1 s), which
leaves no bridge that lands in time. Fix in progress: a turn handed over because its owner was taken for lost goes back
to the owner once it is heard steadily again, if its take-off is still at least `T_eff` away (07 D99).

**Update (07 D198, B05):** the known issue above is fixed in the twin for switch-offs at 550-800 s and remains at 900 s
(the apron leaves no bridge then). The proposed hand-back was not the cause: see `../b05_handback_20261121/README.md`.
