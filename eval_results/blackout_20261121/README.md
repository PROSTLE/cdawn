# Blackout gaps: a drone that missed its turn flies it late (07 D195, branch `blackout`, twin only)

Started 2026-11-21 from the user's twin console run (seed 688060743, conveyor, fleet 20, `R_COMM` 50 from params.yaml).
Reviewed and merged by B05 on 2026-11-21 with two fixes: `../b05_blackout_20261121/README.md`. (Written before that: nothing here is reviewed; nothing is on `main`.) B05 owns `cdawn/autonomy` and has asked for the diff when it is ready.

## The problem (twin, reproduced exactly)

`replay.py` flies the user's bit-error sequence (1e-5 at 86.2 s, **1 at 127.6 s**, 1e-2 at 256.6 s, 0 at 298.8 s) and the
same seed undisturbed. `before.txt` (code `f6fcda4`):

| | blackout | baseline |
|---|---|---|
| sites found / reported inside 10 s | 9 / 6 | 9 / 9 |
| route to the GCS (connectivity) | 85.0 % | 93.7 % |
| longest outage | 710.2 s | 58.0 s |
| airborne fleet fully connected again after the radio returns (298.8 s) | 907.0 s (608 s later) | at once |
| hard constraints | 0 events, closest pair 25.0 m, longest sortie 1174.4 s | same |

Mechanism (events of the replay): at bit-error rate 1 the four pad drones due next (uav_7 to uav_10, entries 8 to 11)
hear no beacons, so `_conv_clock_held` (07 D149, rule 3 of D88) holds them on their pads; each misses its turn
(`conveyor_turn_missed`). The four empty entries are four consecutive holes in the chain until their slots leave the
line, so every drone outboard of them has no route to the GCS (the console's ⦸) and reports wait in store-and-forward
(sites 9, 7, 8: 160, 74, 235 s). The GCS's bridge logic (07 D144) only treats a **lost** drone's slot as a hole; these
owners are alive and heard again from 262 s, so nobody is sent. The 240 `bridge_none` are for uav_4/uav_5, alive but
cut off beyond the holes and taken for lost.

## First attempt (kept): missed turns reported, but no bridge could be planned

`after.txt` (code before commit `a13e942`): the drone records the turns it missed and reports them in its telemetry; the
GCS treats them as holes and lets the owner be a candidate. The holes were seen (`bridge_none` 240 -> 545) but **no
bridge was planned; the run was unchanged.**

## Why no bridge is planned (`why_no_bridge.py`, a planner trace)

At 330 s, for each hole: the one spare (uav_19) already holds uav_4's turn 24 (hand-over at 258.8 s) before any bridge
would end; each owner's `bridge.plan` returns None. Trace for entry 11 / uav_10: reach OK at the 45 m relay layer,
take-off column clear at 29 of 720 start times, join and follow clear, **descent column never clear (563 of 563)**. A
bridge comes home on `z_hi` = 70 m and needs 49.0 s over its pad (landing budget 36.5 s + 25 m at 2 m/s); in the
middle of the pad grid (18 pads within `R_SAFE` + buffer, 6 m apart) the apron's scheduled columns leave gaps of at most
32–56 s between 1050 and 1520 s, at times the planner's grid and the landing window never line up.

## What is built (commit `a13e942`, 07 D195)

- `agent.py`: a drone records each turn it missed (`conv_missed`) and reports the ones whose slot is still on station
  in its telemetry (fixed-size packet, no radio change). When it takes a rejoin order it drops that entry.
- `bridge.py` `plan` -> `_plan_rejoin` when the drone ordered is the entry's own owner (a **rejoin**, `Route.rejoin`):
  take-off and way out at a cruise layer, then straight down onto its slot on the slot's own track, then
  `Schedule.where(t, e, own pad)` to its landing (`route_pos`). Cruise layer: the return layer (45 m at `R_COMM` 50)
  if the check clears it, else `z_hi` (70 m); the lower one is a 26.7 s climb instead of 35 s. **The whole route is
  checked**, the scheduled part included (every other scheduled drone from every pad it may fly from, every other
  bridge and land-out route), so a route that is not clear is not flown; only the entry itself is left out of the
  traffic (it is the route). `Route.ready_s`: a rejoin is ready again at `Schedule.ready_at(e)`. `recall` (a
  `T_MAX_BATTERY` drop): a rejoined drone keeps the new schedule's entry if that lands inside its battery limit from its
  own launch, else goes home as a bridge does.
- `gcs.py` `_conveyor_bridges`: a reported missed turn is a hole once its owner has been heard steadily for
  `bridge_wait_s`; the owner is tried first, then the spares. **Inside out**: the youngest missed entry first, and an
  older one only once every younger missed entry has its bridge.
- `_Check` skips only the bridged entry when its owner flies it (the earlier self-skip of every entry of the drone is
  dropped).
- `tests/test_bridge_rejoin.py`: the route is clear of every other scheduled drone at every 0.25 s sample (an
  independent check), inside the battery limit, on the entry's schedule from the descent on; a spare still plans an
  ordinary bridge; recall.

## Results (twin, seed 688060743, `R_COMM` 50, fleet 20)

`replay.py` with this tree. `after2_outward.txt` is an earlier build of the rejoin with the GCS's old order (oldest hole
first, no wait) and the 70 m cruise layer only; `after2.txt` is the commit. Slot times from `take_off_windows.txt`.

| blackout run | before (`f6fcda4`) | rejoin, oldest first | **rejoin, inside out (`a13e942`)** |
|---|---|---|---|
| holes refilled (entry: launch, down on its slot) | none | 9: 351.0 s, 433.5 s; 8: 419.0 s, 508.4 s | **11: 352.0 s, 409.8 s; 10: 421.0 s, 488.3 s** |
| sites found / reported inside 10 s | 9 / 6 | 9 / 6 | **9 / 7** |
| detection to GCS, 95th percentile | 205.4 s | 205.4 s | **126.2 s** |
| route to the GCS (connectivity) | 85.0 % | 81.0 % | 84.5 % |
| connected airborne drone-seconds | 26 980 | 26 788 | **28 169** |
| route to the GCS, 298.8 s to 907 s | 61.6 % | 54.8 % | **66.0 %** |
| airborne fleet fully connected again | 907.0 s | 1037.0 s | 907.0 s |
| longest outage | 710.2 s | 710.2 s | 710.2 s |
| hard constraints | 0, closest 25.0 m, longest sortie 1174.4 s | same | **same** |

The baseline (no blackout) is unchanged in both (`after2*.txt`, second block).

**Target missed: fully connected again within one or two line steps of 298.8 s.** Still 907.0 s. Four consecutive
turns were missed (entries 8–11, pads 8–11, 6 m apart in the middle of the apron) and only **two** late take-offs fit
before the line's first landings (`take_off_windows.txt`): the take-off column over a middle pad is clear once a period, between
one entrant's climb and out-leg (they cross pads 8–11 at 20 m on the way to the waiting point) and the next take-off,
about 350–400 s and 420–470 s; from about 490 s landings take the remaining gaps. Two drones climbing from pads 6 m
apart cannot share a window. So whichever two holes are refilled, two remain and the drones outboard of them stay cut
off until those leave the line. Filled oldest first (the GCS's order for lost drones) the refilled drones sat outboard
of the two empty slots: cut off themselves, and connectivity fell (85.0 -> 81.0 %, fully connected 907 -> 1037 s);
hence inside out. The headline connectivity share is 0.5 point lower than before because two more drones are airborne;
connected drone-seconds rise by 1189 (4.4 %).

`take_off_windows.py` (the replay flown to 262 s, then the planner): each of the four alone launches at 350–352 s; in
any order the second launches at 420–421 s and the third and fourth find no clear route before their slots leave the
line. What blocked the take-off columns (planner traces at 265 s, scratch, not kept): neighbours' take-off columns
(6–19 m away), entrants at 20 m crossing the column on their way out (19–24 m), landings from about 500 s.

What would refill all four in time is not a planner change: either fewer missed turns (a held drone's turn is
missed, 07 D149, deliberately kept) or launch room on the apron (pads further apart, or spares on the edge of it).

## Gates (twin)

Flown on 2026-11-21, two flights at a time per tree, on a clean detached worktree of `f6fcda4` and one of `a13e942`
(`gates/trees.txt`). Commands: `bash eval_results/b05_recall_20261119/fly_b05gate.sh runs/gate 2` (B04's 50 gate
flights) and `bash eval_results/b02_worker7_20261118/check_set.sh runs/checkset 2` (B02's check set, 17 flights).

| gate | `f6fcda4` | `a13e942` |
|---|---|---|
| hard-constraint events (collisions, separation violations, fence exits, flat batteries, overtime sorties), B04's 50 gate flights | 0 | **0** |
| the same, B02's check set (17 flights) | 0 | **0** |
| closest pair, gate / check set | 23.89 / 23.38 m | 23.89 / 23.38 m |
| longest sortie, gate (`sortie_duration_gate_*.txt`) | 19.59 min, 0 over the limit | 19.59 min, 0 over the limit |
| logs event-identical (`diff_runs.py`, provenance dropped) | | **100 of 100 gate logs, 34 of 34 check-set logs** |
| missed turns (`conveyor_turn_missed`) in any flight | 0 | 0 |

Every flight is identical, so there is none to explain: no gate or check-set flight misses a turn (`missed_turns.txt`;
`conveyor_launch_held` occurs in all 50 gate flights and 2 check-set flights, but every held drone launched in time),
so no missed turn is reported and the new code never plans. The check-set tables are byte-identical
(`checkset_table_*.md`). `python -m pytest -q` on `a13e942`: 514 passed, 1 skipped.

The decision was numbered D192 while it was built; B05 committed D191-D194 on `b05` the same day (D194: the image-acknowledgement fix), so it is **D195**
(renumbered D194 in the commit after `a13e942`, then D195 when B05 merged it; comments only).

Still owed: a `uavsim` flight (B05's). The twin shows no separation or timing result that counts (CLAUDE.md §3 rule 1);
the late take-off from a middle pad and the descent onto a moving slot are what `uavsim` must show.

## The step proposed before this work (built above, kept for the record)

Let a drone that bridges **its own** missed entry rejoin that entry's schedule: late take-off and the way out on the
high layer as the planner already checks, then from the join point fly the entry's own scheduled slot, exit, home leg
and landing (`Schedule.where(t, e, own pad)`), which the schedule keeps clear of every neighbour by construction (gate
items 1 and 2). Only the take-off column and the way out need the planner's check. Gates before handing to B05:
the replay's fleet fully connected again within one or two steps of the radio returning; 0 hard-constraint events on
B04's 50 gate flights (`eval_results/b05_recall_20261119/fly_b05gate.sh`) and B02's check set
(`eval_results/b02_worker7_20261118/check_set.sh`); flights with no missed turn event-identical before and after
(`eval_results/b05_stall_20261120/diff_runs.py`). Run them two flights at a time per tree: the Mac is shared with B05.
Then `uavsim` (B05 flies it).
