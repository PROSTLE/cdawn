# Fault recovery: single and double switch-offs, measured as the organisers test it (twin)

Every number on this page is from the **twin** (macOS arm64, `.venv`, `uavsim_forest_500`, conveyor, fleet = the
analyser's `fleet_needed` + 1 spare: 20 at `R_COMM` 50, 19 at 100; `R_SAFE` 20 m, `T_MAX_BATTERY` 20 min). Nothing here
has flown in `uavsim`; step 4 names the flight that would show it.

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

(below, when done)
