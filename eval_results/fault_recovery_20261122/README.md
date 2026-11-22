# Fault recovery: single and double switch-offs, measured as the organisers test it (twin)

Every number on this page is from the **twin** (macOS arm64, `.venv`, `uavsim_forest_500`, conveyor, fleet = the
analyser's `fleet_needed` + 1 spare: 20 at `R_COMM` 50, 19 at 100; `R_SAFE` 20 m, `T_MAX_BATTERY` 20 min). Nothing here
has flown in `uavsim`; step 4 names the flight that would show it.

**Commits.** Flown from worktrees pinned to `19ff025` (main), `302ea8a` (+ 07 D204) and `e6d9d0b` (+ 07 D205). On 2026-11-22 the branch
was rebased onto `a727c86` (B05's Flight 1 record, docs only). The same code is now `ed014cd` (D204) and `75e2b3e` (D205):
`git diff 302ea8a ed014cd -- cdawn tests` and `git diff e6d9d0b 75e2b3e -- cdawn tests` are empty.

**How the organisers test it** (QA Q32): an evaluator picks one UAV on the control panel and switches it off mid-mission,
then watches how the rest of the fleet responds. Scored by recovery time, communication downtime, relay reallocations and
performance after the failure (problem statement metrics; FAQ Q5).

**How it is flown here**: `fly_switchoff.py` calls `Simulation.fail_uav`, the method the console's **Switch off** button
calls (`cdawn/server/app.py`, command `fail_uav`; the `uavsim` runner's `inject.py` calls the same `gcs.switch_off`, 07
D145). The drone is picked by its role at the moment of the switch-off:

| role | drone switched off |
|---|---|
| `link_mast` | on station in a link slot nearest the mast (slot 1, the gate, or the lowest link slot) |
| `link_far` | on station in the link slot farthest out |
| `search` | on station in a search slot (the median one) |
| `pad` | on its pad with a turn still to fly, the one whose next take-off is soonest |

at mission time 500 s (early: the line is first whole at about 390 s at 50, 316 s at 100), 1000 s (middle) and 1500 s
(late: the line ends at 1898 s at 50, 1879 s at 100), `R_COMM` 50 and 100, seeds 1–3 (the seed varies the flight, 07
D139), each paired with the same seed's undisturbed flight (`none_t0_*`).

Measures (`step_table.py`, from the per-flight `.json`; the undisturbed flight's from its raw `events.jsonl`):
- **recovery (07 D121)**: seconds from the switch-off until every slot is held again (`conveyor_recovery_s`), or
  *never* before the line ends. A bridge (07 D144) does not hold a slot, so it does not change this measure.
- **extra downtime**: drone-seconds airborne with no route to the mast after the switch-off, minus the undisturbed
  flight's over the same window (the switched-off drone itself excluded). This is the communication downtime the loss
  causes.
- **relay reallocations**: conveyor steps flown (the batch's `relay_reallocations`), and turn hand-overs.
- **sites found** of 10, connectivity (share of airborne time with a route to the mast), hard-constraint events
  (collisions, separation below `R_SAFE`, fence exits, flat batteries, sorties over `T_MAX_BATTERY`).

## Step 1: single switch-offs on `main` (`19ff025`, twin)

78 flights (`step1_19ff025/`, `run_step1.sh`), from a worktree pinned to `19ff025`. On `R_SAFE` 20 m `875c1fa` (07 D200)
flies identically (its identity check, `../rsafe_loose_20261122/identity/`). Full table, every flight: `step1_table.md`.

| role | t (s) | `R_COMM` | recovery, 07 D121 (s) | extra downtime (drone-s) | connectivity (undisturbed) | sites (undisturbed) | bridged | hard |
|---|---|---|---|---|---|---|---|---|
| link_mast | 500 | 50 | 972.6 | 4159 | 0.823 (0.933) | 10 (10) | 3 of 3, launch 766 s | 0 |
| link_mast | 1000 | 50 | never | 3654 | 0.838 (0.933) | 9.67 (10) | 3 of 3, launch 1252 s | 0 |
| **link_mast** | **1500** | **50** | **never** | **6019** | **0.774 (0.933)** | 10 (10) | 3 of 3, **launch 2067 s** | 0 |
| link_far | 500 | 50 | 694.7 | 2773 | 0.860 (0.933) | 10 (10) | 3 of 3, launch 766 s | 0 |
| link_far | 1000 | 50 | 625.2 | 2334 | 0.870 (0.933) | 9.67 (10) | 0 of 3 | 0 |
| link_far | 1500 | 50 | never | 2737 | 0.859 (0.933) | 9.67 (10) | 0 of 3 | 0 |
| search | 500 | 50 | 347.4 | 626 | 0.916 (0.933) | 9.67 (10) | 0 of 3 | 0 |
| search | 1000 | 50 | 277.9 | 323 | 0.924 (0.933) | 10 (10) | 0 of 3 | 0 |
| search | 1500 | 50 | 277.9 | 488 | 0.920 (0.933) | 9.67 (10) | 0 of 3 | 0 |
| pad | 500 | 50 | 1111.5 | 3973 | 0.827 (0.933) | 9.67 (10) | 3 of 3, launch 766 s | 0 |
| pad | 1000 | 50 | never | 3338 | 0.845 (0.933) | 9.67 (10) | 3 of 3, launch 1252 s | 0 |
| **pad** | **1500** | **50** | **never** | **5725** | **0.781 (0.933)** | 10 (10) | 3 of 3, launch 2067 s | 0 |
| link_mast | 500 | 100 | 964.0 | 943 | 0.953 (0.980) | 10 (10) | 3 of 3 | 0 |
| link_mast | 1000 | 100 | never | 490 | 0.966 (0.980) | 10 (10) | 3 of 3 | 0 |
| link_mast | 1500 | 100 | never | 736 | 0.959 (0.980) | 10 (10) | 3 of 3 | 0 |
| link_far | 500 | 100 | 667.4 | 220 | 0.974 (0.980) | 10 (10) | 3 of 3 | 0 |
| link_far | 1000 | 100 | 741.6 | 23 | 0.979 (0.980) | 10 (10) | 3 of 3 | 0 |
| link_far | 1500 | 100 | never | 93 | 0.977 (0.980) | 10 (10) | 3 of 3 | 0 |
| search | 500 / 1000 / 1500 | 100 | 296.6 / 370.8 / 296.6 | −3 / −21 / −22 | 0.980 (0.980) | 10 (10) | 0 of 3 | 0 |
| pad | 500 | 100 | 1038.2 | 177 | 0.975 (0.980) | 10 (10) | 3 of 3 | 0 |
| pad | 1000 | 100 | never | 267 | 0.972 (0.980) | 9.67 (10) | 3 of 3 | 0 |
| pad | 1500 | 100 | never | 683 | 0.961 (0.980) | 10 (10) | 3 of 3 | 0 |

Values are the mean of seeds 1–3; the three seeds gave the same recovery in every case and connectivity within 0.0005,
so each row is in effect one flight per role and time (the seed moves the take-off delays only slightly here). Relay
reallocations: 37 steps flown at 50 and 35 at 100 in every flight, as undisturbed, except `pad` (36 and 34: the switched-off
drone's next turn took off empty). 0 hard-constraint events in all 78 flights.

**Against the numbers in STATUS** (B02 gate batch, 07 D138: "no single or triple loss recovered before the line ends";
"a lost drone cuts the chain outboard of it for 695–1320 s at 50; a spare does not shorten it"): by 07 D121 a loss early
or in the middle is now recovered in 278–1112 s at both ranges (still *never* when the hole is still on the line at its end,
from about 1000 s on). The bridge (07 D144, D196, D198) restores the route over the hole in 48 of the 72 link and pad
flights, but only from the spare's next clear launch: **766, 1252 or 2067 s whatever the switch-off time** at `R_COMM` 50.
At 100 a loss costs little (≤ 943 drone-s, connectivity −0.03 at worst). At 50 a link or pad loss costs 2334–6019
drone-seconds of downtime and up to 0.16 of connectivity; a search-slot loss costs 323–626.

**Why the spare launches so late** (`takeoff_windows.py`, `takeoff_block.py`, schedule only, `R_COMM` 50, seed 1): the
take-off column over the spare's pad (launch to the 70 m cruise layer, 35.0 s, checked against every scheduled drone as
`bridge.plan` checks it) is clear only at 419–435, 766–782, 834–852, 1252–1268 and from 2067 s. In between, each 69.5 s
period has a take-off column (12 s plus slack), a landing column (36.5 s) and returning drones at the 45 m return layer,
all within one separation (25 m) of the spare's pad: the pads are 6 m apart, and every pad has 13–19 others within 25 m.

## Step 2: the worst single failure

**The worst case** is the gate link drone (slot 1) switched off late, 1500 s, at `R_COMM` 50: 6019 drone-seconds of extra
downtime, connectivity 0.774 against 0.933, never recovered by 07 D121. **Its cause is the apron, not a bug in the
code:** the hole rides out from slot 1 and cuts every drone beyond it off the mast, and the spare cannot take off
between 1268 and 2067 s. Each 69.5 s period has a take-off column, a 36.5 s landing column and returning drones at
45 m within 25 m of its pad (`takeoff_block_r50.txt`: 614 of 790 launch seconds blocked by an apron column, 135 by a
returning drone), so `bridge.plan` finds its first clear 35 s climb at 2067 s and the bridge relays only from 2134 s.

**Missed, with numbers.** Neither attempt could pass its gates, so neither was built:
1. *Bridge from any idle pad drone, not only the spare* (acts only after a loss). The schedule shows its best case
   (`idle_pads.py`, `idle_pads_r50.txt`): from 1500 s every drone but the spare is airborne or launches again about
   50 s after it is charged. The only extra clear take-off is drone 19's at 1998 s against the spare's 2067 s, a gain of
   69 s on 567. Not worth a second bridge search per drone, each about 2 s per GCS step (the stall 07 D178 removed).
2. *An airborne standby spare* (launch it in a clear window before a long gap, keep it at the cruise layer). It acts in
   every flight with a spare, so B04's gate set cannot stay identical where the fix does not act. And after the spare's
   1252 s launch it must land before 1252 + 1200 s, while no landing over its pad is clear from 1268 to 2067 s. Recorded
   for B05 / B06 (estimate, not flown): it would cut the late gate loss's outage from about 630 s to about 60 s at 50.

**The worst case whose cause is in the code, fixed (07 D204): a drone switched off on its pad.** It comes second at
`R_COMM` 50 (5725 drone-seconds at 1500 s, 3973 at 500 s) and is one of the four roles an evaluator can pick on the
panel. Cause: `TurnKeeper.update` changes a turn's owner only if its take-off is at least `T_eff` (360 s) away (07 D99:
the old owner may still launch on an old roster). A drone switched off on its pad has its next turn less than a period
ahead, so the turn took off empty and its hole rode out from the gate. A drone the GCS itself switched off never
launches again, so only the new owner's half of D99 is needed, and the new owner launches only on a fresh roster
(`Schedule.may_launch`). Fix: the GCS hands a switched-off drone's turns inside `T_eff` to a fit drone free by the take-off
that holds no turn of its own before it is ready again, until `bridge_order_lead_s` before the take-off
(`conveyor.TurnKeeper.update(gone=, lead_s=)`, `gcs._conveyor_turns`; no new constant).

Re-flown on the fix (`302ea8a`, seed 1: the three seeds gave identical results in step 1; `step2_302ea8a/`,
`step2_table.md`), twin:

| pad drone switched off at | `R_COMM` | extra downtime (drone-s) before → after | connectivity before → after (undisturbed) | 07 D121 recovery before → after | steps flown |
|---|---|---|---|---|---|
| 500 s | 50 | 3973 → **58** | 0.827 → **0.932** (0.933) | 1111.5 s → **0** | 36 → 37 (37) |
| 1000 s | 50 | 3338 → **132** | 0.845 → **0.930** (0.933) | never → **0** | 36 → 37 (37) |
| 1500 s | 50 | 5725 → **0** | 0.781 → **0.933** (0.933) | never → **0** | 36 → 37 (37) |
| 500 s | 100 | 177 → **1** | 0.975 → **0.980** (0.980) | 1038.2 s → **0** | 34 → 35 (35) |
| 1000 s | 100 | 267 → **−21** | 0.972 → **0.980** (0.980) | never → **0** | 34 → 35 (35) |
| 1500 s | 100 | 683 → **0** | 0.961 → **0.980** (0.980) | never → **0** | 34 → 35 (35) |

The spare flies the switched-off drone's turn as a normal entry, so the line is never short. The 20 link and search
flights are identical in every result field to their seed-1 flights on `19ff025` (the fix does not act there). 0 hard-constraint
events in all 26 flights.

**Gates (all pass, twin):**
- 0 hard-constraint events in every flight above and in both sets below.
- B04's gate set (`fly_b05gate.sh`, 50 flights, fleet + 1): **identical** on `19ff025` and `302ea8a`, 50 of 50 result
  files; `sortie_duration.py` 0 over the limit, 46 tolerated, both (`gate_compare_d201.txt`).
- B02's check set (`check_set.sh`, 17 flights): **identical**, 17 of 17, and its `table.md` with timestamps stripped
  (`check_compare_d201.txt`; the base is the D199 session's run on `19ff025`, `../cdawn_rsafe_start/runs/check`).
- `python -m pytest -q`: 570 passed, 1 skipped (`pytest_fix.txt`).
- New test `tests/test_gcs_switched_off_turns.py` (2 tests): both fail on `19ff025`, one on the behaviour ("uav_8 switched
  off on its pad at 150 s: its turn 9 (take-off 189.1 s) was flown by nobody"; `newtests_d201_on_19ff025.txt`).

## Step 3: no spare left (twin)

Two ways the spare is gone (`run_step3.sh`, `fly_switchoff.py`): **(a)** a second drone is switched off at 900 s after the
spare is used: the first is the gate link drone at 500 s (the spare bridges it from 766 s) or a pad drone at 500 s (07
D204: the spare flies its turn). **(b)** The spare is switched off on its pad at 5 s ("grounded"), then one drone by role at
500 / 1000 / 1500 s. Before: `302ea8a` (with 07 D204), seeds 1–3 at `R_COMM` 50 and seed 1 at 100 (84 flights,
`step3_302ea8a/`, `step3_before_table.md`). The seeds again gave identical recovery, and connectivity within 0.0005.

**The chain stays cut.** At `R_COMM` 50 a no-spare loss costs 2737–14170 drone-seconds of downtime (connectivity
0.538–0.860 against 0.933). Two causes:
1. **The hole of a drone lost on station rides out to the far end.** The drones beyond it cannot hear the GCS, so nothing
   can tell them to close up. With no spare there is no bridge.
2. **Every later turn of the switched-off drone takes off empty** when no drone is free to take it. That hole rides out
   from the gate and cuts every drone beyond it. With the spare grounded, a pad switch-off at 500 s left 2 of 37 steps
   empty (14170 drone-seconds, connectivity 0.538).

**Built for cause 2 (07 D205): the line holds at a turn nobody can fly, and re-forms one slot shorter, unbroken.** When a
switched-off drone's turn has no taker (07 D204 found none), the GCS makes that step a pause step
(`Schedule.with_skip`). Nobody launches and nobody slides. The drone due to leave leaves, taking that step's landing
window as on the end rule's pause steps. Every drone on the line then holds a slot one nearer the mast, the far slot stays
empty (search reach shrinks by one slot), and each drone leaves at the step and landing window it would have had. The
line is one slot shorter until those drones are out, then whole again as later launches reach the far end.
- *Clear of `R_SAFE` the way the line is.* Every point flown is a slot of the line. The moves are the pause step and the
  exit from an inner slot that a `T_MAX_BATTERY` drop and the end rule already fly. The harness flies every drone on the
  clock with the skip at 30 % beacon loss, `R_COMM` 50 and 100: 0 breach ticks, closest pair ≥ `R_SAFE` + buffer, every
  drone home, no sortie longer (`tests/test_conveyor_skip.py`).
- *Who must hear it.* It changes the schedule every drone flies, so it follows the sweep turn's rule (07 D164). It goes out
  only while every drone on the line at that step (the drones it moves) is heard and none is cut off before it takes effect,
  at least `sweep_turn_lead_s` ahead, and every roster repeats it. Before a skip it waits until no hand-over can still reach
  a pad drone (`bridge_order_lead_s` before the take-off).
- *Refused* while a bridge, a replaced bridge order, a switched-off drone's landing route or a land-out is planned or
  flying (their routes were checked against the schedule without it). Also refused during the fill, after a
  `T_MAX_BATTERY` drop, within `n_slots` steps of another skip, and for a drone only judged lost (it may still launch).
- *First try* (`0d7d4d8`, `step3_after_0d7d4d8_table.md`): with 07 D164's whole-fleet test, a drone flying home out of
  everyone's range at `R_COMM` 50 blocked most skips (spare grounded: a search drone switched off at 500 s got none).
  Since a skip moves only the drones on the line, the test now covers them alone (`e6d9d0b`, amended before pushing).

After (`e6d9d0b`, code-identical to `75e2b3e` on the rebased branch; seed 1, 42 flights, `step3_e6d9d0b/`,
`step3_after_table.md`). Full table: `step3_compare.md`. Twin, `R_COMM` 50:

| case (no spare left) | extra downtime before → after (drone-s) | connectivity before → after (undisturbed 0.933) | skips |
|---|---|---|---|
| spare grounded, pad drone off at 500 s | 14170 → **−279** | 0.538 → **0.936** | 2 |
| spare grounded, pad drone off at 1000 / 1500 s | 6957 / 6858 → **14 / −197** | 0.745 / 0.748 → **0.931 / 0.936** | 1 / 1 |
| spare grounded, search drone off at 500 / 1000 s | 7250 / 7181 → **507 / 126** | 0.734 / 0.737 → **0.916 / 0.927** | 1 / 1 |
| spare grounded, far link drone off at 500 / 1000 s | 10102 / 9591 → **3158 / 2231** | 0.654 / 0.669 → **0.843 / 0.869** | 1 / 1 |
| spare grounded, gate drone off at 500 s | 13335 → **6012** | 0.562 → **0.764** | 1 |
| pad at 500 s, then a pad / search drone at 900 s | 6787 / 7512 → **−64 / 592** | 0.749 / 0.727 → **0.932 / 0.914** | 1 / 1 |
| gate drone at 500 s, then far link / search at 900 s | 13268 / 10975 → **5942 / 4031** | 0.561 / 0.620 → **0.764 / 0.810** | 1 / 1 |
| pad at 500 s, then far link drone at 900 s | 9840 → **2514** | 0.661 → **0.860** | 1 |
| **missed:** spare grounded, gate drone off at 1000 / 1500 s | 5826 / 6728 → 5826 / 6728 | 0.776 / 0.752 unchanged | 0 |
| **missed:** gate drone at 500 s, then the gate / a pad drone at 900 s | 9742 / 9985 → unchanged | 0.663 / 0.653 | 0 |
| **missed:** pad at 500 s, then the gate drone at 900 s | 6388 → unchanged | 0.759 | 0 |

At `R_COMM` 100 the same pattern holds at smaller sizes: the pad and search cases go to −161 to −9 drone-seconds,
connectivity at the undisturbed 0.980 (`step3_compare.md`). 0 hard-constraint events in all 126 step-3 flights (and the first try's 42). One
late hearing of a skip, by the drone *leaving* at that step (`uav_14`, cut off, heard on its way home 54.7 s later):
its exit and landing are the same with or without the skip, which is why the guard does not wait for it. 07 D121's
recovery is *unchanged by the skip* in all 23 flights it acts in (*never* in 17; finite for at least one loss in 6, the
same before and after): the far slot is empty by design until the held drones are out, and D121 counts it. *(Corrected
by the reviewer; the text said "stays never". `review_d121_skip.txt`.)*

**Missed, and why (the cases above).** (1) *A drone lost on station with no spare*: its own hole rides out. The drones
beyond it are cut off from the GCS, so no order can reach them to close up, and any order they cannot hear must not
move the drones inboard of them (two drones would end on one slot if the outboard ones held and the inboard ones did
not). Closing it needs a decision passed drone to drone along the line (a beacon field, a timed decision from the gate
outward). That touches the beacons in `cdawn/twin/sim.py` and the `uavsim` runner, which other briefs own, two days
before the freeze, so it was not built. (2) *A skip while the spare's bridge flies*: the bridge's route was checked
against the schedule without the skip, so it is refused. Re-planning the bridge with the skip is B05's `bridge.py`.

**Gates (twin):** 0 hard-constraint events in every step-3 flight. pytest: 577 passed, 1 skipped (`pytest_skip.txt`). New
tests `tests/test_conveyor_skip.py` (7) fail on `302ea8a`: 6 on the missing `with_skip`, 1 on the behaviour, "turn 18
of uav_17 not skipped" (`newtests_d202_on_302ea8a.txt`).
- **B04's gate set** (50 flights, fleet + 1) on `e6d9d0b` against `19ff025`: 45 identical. The 5 that differ are exactly the 5 in
  which the GCS sent a skip (all `combined`: a relay loss, then a search loss with the spare busy), with no late hearing:
  connectivity 0.934 → 0.964, 0.950 → 0.972, 0.684 → 0.872, 0.908 → 0.961, 0.658 → 0.851; reports inside 10 s 6 → 9 and
  7 → 9. **Cost: one site lost** in `combined` s4 at `R_COMM` 100 (10 → 9). The site at (176, −2) appeared at 1629 s in the far
  lane, the far slot was empty after the skip at 1473 s, and the line ended at 1879 s before a drone reached that lane
  (found at 1655.8 s before). This is the reach the skip gives up by design. `sortie_duration.py`: 0 over the limit.
  (`gate_compare_d202.txt`)
- **B02's check set** (17 flights, no spare): 13 identical. The 4 that differ are exactly the 4 with a skip: `fail1` at 50
  connectivity 0.750 → 0.936 and reports inside 10 s 9 → 10; `fail1`, `fail3`, `combined` at 100 +0.024 to +0.044. No site
  lost, 0 hard-constraint events (`check_compare_d202.txt`).

## Step 4: the one `uavsim` flight that would prove it

**One flight, both fixes: two drones switched off on their pads, the second while the spare is busy.**
- *Case:* B05's switch-off case, so B05's undisturbed flight on `9907dca` is the baseline in the same world. Fleet 20 (the
  analyser's 19 + 1 spare), `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min, `--seed 1734979148`, full mission, the
  schedule check as in `b05flight1.sh` (15 slots, `fleet_needed` 19, split chain).
- *Code:* the branch head with 07 D204 and D205 after B05 has merged it into `main`, on the frozen line.
- *Injections, through the panel's own path* (`inject.py` `fail_uav`, as B05's switch-off flights):
  1. at mission time 500 s, the drone on its pad whose turn takes off next. In the twin (seed 1) that is entry 18,
     take-off 539.3 s. 07 D204: the GCS hands that turn to the spare at once, and the spare launches in the turn's own
     scheduled apron window.
  2. at 900 s, the drone on its pad whose turn takes off next. In the twin that is entry 24, take-off 956.1 s, while the
     spare is still out on entry 18 (back about 1700 s). 07 D205: no drone can take the turn, so the GCS skips it, every
     drone on the line holds one slot, and drones leave from slot 14.

  The `uavsim` drone names come from a twin dry run of that same inject file (B05's `fly_twin_flight1.py` maps a drone to
  the entry it flies).
- *Twin prediction* (`step3_e6d9d0b/pad_second-padat900_t500_s1_r50.json`): hand-over of steps 18 and 37 to the spare
  (`uav_19`) at 500.8 s, skip of step 24 sent at 955.0 s (28.4 s before the step at 983.44 s; heard at once by every
  drone on the line but `uav_7`, at 969.4 s) *(corrected by the reviewer from the raw log, `review_step4_events.txt`; the
  text said "step 18" only and "971.0 s (12.4 s before the step)")*, route to the mast 0.932 against 0.933 undisturbed (0.749
  with 07 D204 alone), closest pair 25.01 m, every drone not
  switched off home, 10 of 10 sites, all inside 10 s. In twin flights the same two switch-offs cost −64 drone-seconds
  with both fixes and 6787 with D204 alone.

**Why this flight must be the one.** It is the only part of this work that moves drones in a new way: a pause step in the
middle of the line, then exits from an inner slot, with ArduCopter following the setpoints. Separation and flight times
are proven only in `uavsim` (CLAUDE.md §3.1, 07 D72). The hand-over (D204) also has to show in `uavsim` that the spare's
take-off in another drone's apron window is clear. The worst case (a link drone lost late, a structural miss) would show
only that the miss is real, and B05's Flight 1 already flew a link loss.

**What it must show, from the pose log and the runner's events:**
- H1–H5 as B05 judges them: closest airborne pair ≥ 20 m, through the pause step and the inner exits in particular; every
  sortie ≤ 1200 s; every pose inside the fence; every drone not switched off home; every landing inside its window
  (`tools/uavsim_bag_check.py`, `uavsim_apron_gap.py`).
- In the runner's `events.jsonl`: `turn_handover` (step 18 to the spare) at the first switch-off, the spare's
  `conveyor_entry` for 18, `conveyor_skip` for 24, a `conveyor_skip_heard` from every drone on the line before step 24,
  and no `conveyor_entry` for 24.
- Route to the mast against B05's undisturbed 93.3 % on `9907dca` (twin: 93.2 % against 93.3 %), reports inside 10 s, and
  sites found.
- A miss on any of these is written down, not re-flown.

## Review

**Reviewed 2026-11-22 by a fresh session (CLAUDE.md §8), twin only. Verdict: accepted with follow-ups.** Rebased by the
reviewer onto `main` at `cd7c265` (the commits between are docs and evidence only). The flown code is unchanged by the
rebase: `git diff ed014cd 28ca0b4 -- cdawn tests` and `git diff 75e2b3e 68cf2d6 -- cdawn tests` are empty (`28ca0b4` and
`68cf2d6` are the two code commits on `main`); the review commit changes only comments there.

**Decision numbers renamed by the reviewer.** `main` took 07 D201 (`e4f1c63`), D202 and D203 (`71a6a76`, `cd7c265`)
while this branch waited, so the branch's own D201 (hand-over of a switched-off drone's turns) is now **07 D204** and its
own D202 (pause step) is **07 D205**, in the code comments, tests, docs/06, docs/07, STATUS and this page. The branch's
commit messages and the committed evidence outputs keep the branch's numbers: in `*_d201*` files and in "07 D201" on
their first lines read D204, in `*_d202*` files and "07 D202" read D205 (eval_results/ is append-only).

**Checks re-run or recomputed by the reviewer:**

| Check | Result | Evidence |
|---|---|---|
| B04's gate set (`fly_b05gate.sh`, 50 flights, fleet + 1) re-flown on the base `a727c86` (code = `e4f1c63`) and the head `1b4ef2e` (code = the merged branch), every result field compared | **PASS.** 45 identical; the 5 that differ are exactly the 5 head flights with a `conveyor_skip` event (`combined` s2, s4, s5 at 100; s4, s5 at 50), with the values of step 3's table (one site lost in s4 at 100); 0 hard-constraint events on the head; `sortie_duration.py` 0 over the limit, 46 tolerated, both | `review_gate_compare.txt`, `review_cmp.py` |
| B02's check set (`check_set.sh`, 17 flights) re-flown the same way | **PASS.** 13 identical; the 4 that differ are exactly the 4 with a skip (`fail1` 50 and 100, `fail3` 100, `combined` 100: connectivity 0.750 → 0.936, 0.958 → 0.982, 0.830 → 0.864, 0.928 → 0.971); 0 hard-constraint events | `review_check_compare.txt` |
| `python -m pytest -q` on the head; the audits and both new test files on the renamed tree | 577 passed, 1 skipped; 22 passed | `review_pytest.txt` |
| New tests fail on the code before | as the page says (6 + 1 on `302ea8a`, 2 on `19ff025`) | `newtests_d202_on_302ea8a.txt`, `newtests_d201_on_19ff025.txt` |
| Hard constraints over every committed flight `.json` (230), no project code | 0 events, every drone not switched off home, closest pair 23.22 m (`R_SAFE` 20), longest sortie 1174.6 s (limit 1200) | `review_recompute.txt` |
| 15 headline downtime rows recomputed from the raw `events.jsonl` with an independent integration | all within 2 drone-s of the page (14170 → 14168, −279 → −281, 6787 → 6785, −64 → −66) | `review_recompute.txt` |
| Fair play (CLAUDE.md §3.2), from the diff | the diff of `agent.py`, `conveyor.py`, `gcs.py` adds no import; nothing under `cdawn/autonomy`, `cdawn/comms`, `cdawn/backends` imports `cdawn.twin`; the GCS uses its own switched-off set and telemetry; the skips reach the drones in `RosterMsg` over the radio | diff `e4f1c63..a1df502 -- cdawn` |
| No hardcoding (CLAUDE.md §3.3), from the diff | values from `T_eff`, `bridge_order_lead_s`, `sweep_turn_lead_s`, `n_slots`, `plan_period`; the only literals are structural: the window slack (`n - 4`), a margin of two planning periods (`2.0 * plan_period`) and 1e-6; the hardcode audit passes | same |

**Two corrections made by the reviewer on this page** (marked in place):
1. Step 4, twin prediction: the skip of step 24 was sent at **955.0 s, 28.4 s before the step** (983.44 s), not 971.0 s and
   12.4 s; and the hand-over at 500.8 s gave the spare steps 18 **and 37** (`review_step4_events.txt`, from the raw log).
2. Step 3: 07 D121's recovery is **unchanged by the skip** in all 23 flights it acts in, not "*never*": it is finite for
   at least one loss in 6 of them (`pad` at 500 s with the spare grounded at 50 and 100, `link_mast` at 500 s grounded at
   100, `link_far` at 1000 s grounded at 50, and the far link drone's loss at 900 s after a pad or gate loss at 50, 625.2 s)
   (`review_d121_skip.txt`).

**Follow-ups:**
- **F1 (B05): the `uavsim` proof flight of step 4 is owed** and nothing here is proven in `uavsim` until it flies
  (CLAUDE.md §3.1: separation through the pause step and the inner exits, the spare's take-off in another drone's apron
  window). Fleet 20, `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min, `--seed 1734979148`, on `main` with this merge;
  pad drones switched off at 500 s and 900 s through `inject.py`, the drone names from a twin dry run of the same inject
  file. Fly it before the freeze (Wed 2026-11-25) in a free slot: the simulator machine is booked for B06's proof flight
  on 23–24 Nov, and B05 may re-fly the airborne bridge on Monday night, so B05 picks the slot. A miss is written down,
  not re-flown.
- **F2 (B06 / Known Limitations):** the three misses on this page stay misses: the gate drone switched off late at
  `R_COMM` 50 (no clear take-off for the spare 1268–2067 s), an on-station loss's own hole with no spare, and a skip
  while the spare's bridge flies (refused).
