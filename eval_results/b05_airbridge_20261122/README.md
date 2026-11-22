# B05: move an airborne bridge inboard of a newer hole? Step 1 shows no gain (07 D201)

The proposal: extend 07 D198 rule 3 to an airborne bridge. When a newer lost slot opens inboard of a spare that is flying
a bridge, the GCS re-plans the spare from where it is onto the newer hole, and the agent takes the order in the air.
The task said to stop at any step that shows no gain. Step 1 shows none, so nothing was built.

Code: `a727c86` (origin/main, 2026-11-22), unchanged. Twin runs: macOS arm64, `.venv`.

## Step 1a: Flight 1's layout in the twin

[`fly_layout_flight1.py`](fly_layout_flight1.py) flies Flight 1's twin case, as `../uavsim_b05_20261121/flight1/fly_twin_flight1.py` does,
with these inputs:
- fleet 20, `R_COMM` 50, `T_MAX_BATTERY` 20 min, conveyor, 3600 s;
- Flight 1's own inject file;
- the flight's own layout: the pads and GCS from its manifest (checked identical to the twin's `uavsim_forest_500`), and its
  ten markers at their positions and appearance times. These come from its `ground_truth.json`, read after the run
  ([`flight1_sites.json`](flight1_sites.json)).

The twin's trees and ground are left as they are (seed 1). Result: [`twin_layout_main.json`](twin_layout_main.json).

| | twin, Flight 1's layout | `uavsim`, Flight 1 |
|---|---|---|
| missed turns in the blackout | entries 8–11 (4) | entries 8–13 (6) |
| the spare at the switch-off | **on its pad** (`PAD_READY`, no order) | airborne on entry 10's bridge (launch 371 s) |
| bridge for entry 17 | **yes**: ordered at 711 s, launch 766 s, down 1297.8 s | none |
| connectivity | 0.801 | 0.7147 |
| hard-constraint events | 0 (closest pair 25.0 m, longest sortie 1174.6 s, all home) | 0 (H1–H5 pass) |

The sites do not change the blackout's mechanics. The twin misses 4 turns here, as it did on its own seed-1 layout, so the
spare stays free and D198 rule 3 is never needed. The case the proposal is for does not occur in the twin.

## Step 1b: could a GCS order have reached the spare in Flight 1?

[`reach_check.py`](reach_check.py) reads every `topology` event. Its `connected` list is the radio model's own
reachability from the GCS. Results for `uavsim`: [`reach_uavsim_flight1.txt`](reach_uavsim_flight1.txt). Results for the
twin: [`reach_twin_layout.txt`](reach_twin_layout.txt).

**`uavsim`, Flight 1: the spare (`gimbal_19`, entry-10 bridge) had no route to the mast from 405.3 s to 863.3 s.** That covers the
switch-off at 721.6 s and runs past its planned leave at 808.1 s. It was reachable again only on its way home. The two
rejoins outboard of entry 13 were cut off the same way:
- `gimbal_10` (entry 11): 485–1202 s;
- `gimbal_11` (entry 12): 412–1240 s.

Why: entry 13 was missed at 318.8 s. That was 8 s after entries 10–12 were ordered at 310.6 s, so the inside-out rule
(07 D195) could not see it. Its rejoin was ordered at 332.6 s but could not launch before 789 s (apron), so entries 10–12
flew outboard of an empty slot for 6–13 minutes. The switch-off of entry 17 came on top of that.

**The proposal can almost never act, because of the team's radio-only rule.** A bridge "outboard of an empty slot" has,
by that very fact, no route to the mast: the chain is the only route at `R_COMM` 50. So the GCS's new order cannot reach the
spare until the hole it would fill is bridged, or until the spare flies home. The twin shows the same thing. After the
switch-off at 700 s the two rejoins outboard of entry 17 (`uav_9`, `uav_10`) had no route from 701 s to 835 s, until the
spare's bridge over 17 joined.

The only ways around it break a rule or cost more than the freeze allows:
- The spare decides for itself from what it hears (the break would have to be gossiped along the cut-off segment). The GCS
  would then not know the new route, and its separation checks for every other bridge and rejoin would miss it.
- A conditional order sent ahead of time.

## What would have helped Flight 1 (not built; for the user to decide)

At 318.8 s, when entry 13 became a missed entry, the spare's entry-10 order was still pending on its pad: launch 371 s,
and the GCS could reach it. Moving a pending bridge inboard to a newer missed entry is rule 3 applied to missed entries
as well as to lost drones' slots (rule 3 today needs `f.lost`). That move could have happened while the spare was in
radio reach. Not built and not flown in either simulator. The twin needs a 6-miss case to test it: the twin misses 4.
