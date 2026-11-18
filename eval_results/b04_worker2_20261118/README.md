# B04 worker, second session (2026-11-18): step 2 (a), the hole

Brief [B04](../../docs/briefs/B04_communication_under_disturbance.md) step 2 (a). **Twin only** (calibrated,
`uavsim_forest_500`, `policy.mode: conveyor`), macOS arm64, `.venv`. Nothing here was flown in `uavsim`.

## The design (07 D144, `cdawn/autonomy/bridge.py`)

A spare drone flies the lost drone's own scheduled point one separation (`R_SAFE` + buffer = 25 m) above the search
layer. If the silent drone is still there (radio failed, or the link to it is cut) the spare is straight above it, one
separation away; if it fell or landed, it is below. From there both neighbours of the hole are in radio range (at
`R_COMM` 50: hop 40 m, 25 m up, 47.2 m), so the chain routes again. Rule 3 holds: nothing on the line moves. It cruises
at two separations up (70 m, above every returning drone), relays at 45 m at 50 (70 m at 100), and climbs out of the
way of a returning drone. The route is checked every 0.5 s against every scheduled drone, every other bridge and
switched-off drone, with scheduled take-offs and landings as columns over their pads for their whole apron time. The
GCS orders it for (i) a drone judged lost that was on station, once silent 10 s while the drone inboard of it is heard
steadily, and (ii) each of a lost drone's launch turns too close to hand over (`T_eff`), on which nobody launches.
The slot stays empty: 07 D121's recovery is unchanged by design.

## Options (cdawn-ideate; 08 I28-I31)

| option | mechanism | estimate before flying | kept rule 3? | result |
|---|---|---|---|---|
| I31 do nothing (08 I15) | the hole rides out | — | yes | the "before" column |
| I29 close up | drones outboard of the hole step inward on a silence | hole at the far end at once | **no**: the silent drone may still be there; a self-eviction rule cascades on one cut link | not flown |
| I30 denser chain at 100 | hops short enough to reach across one hole | 2-connected line | yes | not flown: more slots, the analyser's geometry re-verified, past the time box |
| **I28 bridge** | a spare one separation above the hole | offline, schedule only: a clear route in 22 of 40 loss cases at 50, 32 of 40 at 100 (`bridge_offline` in the session scratchpad; estimate) | yes | **adopted** |

## Flights (seed 1, B02's eight loss times `fail1_t<s>`, `../b02_review7_20261118/fly_failtimes.py` via
`fly_fleet.py`; `baseline` at 50 / 75 / 100; fleet = analyser's + spares)

`fly_hole.sh` flew them; `hole_table.py <before> <after>` writes each `table.md` (it reads the flights' event logs,
kept locally). `flights.jsonl` is every flight's JSON.

| folder | code | spares | what |
|---|---|---|---|
| `before_s1/`, `before_s2/` | `d4395e5` (`origin/main`) | 1, 2 | today's behaviour with the same fleet |
| `try1_s1/` | `801bcce` (local) | 1 | first try: **12.0 m pair** in `fail1_t900` at 100 (the spare launched beside a lander still over its pad: the planner took a lander as gone once its planned descent ended); a false alarm on the waiting entrant launched a needless bridge |
| `try3_s1/`, `try3_s2/` | `ec47bb8` (local; the commit pushed squashes it) | 1, 2 | apron traffic as columns for its whole apron time; bridges also for a lost drone's turns it cannot hand over; ordered only for drones last seen on station |

**Try 3, one spare (`try3_s1/table.md`), the adopted form:**

- `R_COMM` 50, the eight losses: connectivity higher in 7, the same in 1, lower in 0 (mean 77.7 % → 80.2 %); per loss
  +2.0 to +6.3 points (none at 900 s, where no clear route came before the hole left); the bridge over the hole 275-875 s after the loss (the first clear launch gap on the apron:
  sequential at 50, busy most of each 69.5 s period).
- `R_COMM` 100: higher in 6, the same in 1, lower in 1 (mean 96.2 % → 97.5 %); the one lower is `fail1_t1050`,
  98.00 % → 97.99 % (a loss on the search line, whose neighbours 49.7 m apart reach across it at 100: the bridge adds
  airborne time, not a route); over the hole 67-366 s after the loss.
- `baseline`: 93.4 → 93.4 % (50), 96.5 → 96.6 % (75, a false alarm flew a bridge), 98.0 → 98.0 % (100): not lower.
- Hard-constraint events: none new. `fail1_t450` at 100 has one pair at 19.18 m **before and after** (the falling wreck
  passing a line drone, B02 review's F13; step 2 (b) replaces the fall by a landing). Every drone home in every flight.
- Sites found and reports inside 10 s: unchanged in every flight. 07 D121 recovery: unchanged in every flight (the slot
  stays empty; the reported target of 30 s at 50 and 15 s at 100 is missed).
- Two spares (`try3_s2/`): the same but `fail1_t900` at 50 (80.7 → 82.7 %); the second spare adds little because the
  first spare's apron gaps, not the spares, set the delay. One spare is adopted.

**Adoption rule** (brief step 2 (a)): connectivity under a loss rises over the eight loss times at 50 and at 100 (mean
and count above), `baseline` does not fall at any range, no hard-constraint event appears. **Met.**

## Step 2 (b) and (c), and step 2's gate (07 D145, D146)

| folder | code | what |
|---|---|---|
| `step2c_probe/` | the working tree between `7c337cf`'s parts (local) | first flights of switch off (`fail1_t450`, `fail1_t900` at 100) and of the chain judgement (`baseline` 50 / 100, `interference` 100, `fail1_t750` 50), seed 1, fleet + 1 |
| `gate_step2/` | `7c337cf` (single losses, `baseline`) and `b8f3d2d` (`fail2`, `fail3`), local, squashed into the step's commit | step 2's gate: 50 varied flights, fleet + 1; `table.md` from `gate_table.py` |
| `check_step2bc/` | `b8f3d2d` | B04's check set |

`fly_gate.py` flies a varied seed with the fleet at `fleet_needed` + SPARES. `gate_table.py <worktree>/runs/<dir> ...` writes the table
from the flights' JSON and logs (kept locally): hard-constraint counts with pairs involving a switched-off drone apart.
The first gate batch's `fail2` / `fail3` drew an already switched-off drone again (it is still airborne): fixed in `b8f3d2d`
and those 20 flights re-flown; the single-loss flights cannot draw twice and stand.
