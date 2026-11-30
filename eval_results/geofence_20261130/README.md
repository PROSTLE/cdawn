# The organisers' geofence (07 D263, 03 S72): fix and gates (2026-11-30)

**Every number here is twin (our simulator on the Mac) unless it says `uavsim`.** Safety and timing are proven only in
`uavsim`; the twin shows the planning change carries over.

## The rule

The organisers' e-mail of 2026-11-30 (03 S72): the geofence is the forest, the GCS site and the corridor. On the 1 km
world: forest x, y in [−500, 500]; corridor x in [−600, −500] across the forest's full width; apron x in [−630, −600],
y in [−21, 21]. An L: west of x = −600 only the apron's 42 m is inside.

## What broke it (`uavsim` Q3 on the hand-in code `81beeb5`, R_COMM 100, flight A's layout)

`python tools/uavsim_fence_check.py ~/Desktop/iitb/uavsim_runs/hackatoons_20261129T160219Z.tar.gz` (`uavsim`, every
pose): **15 drones outside, 1660 drone-s, deepest 24.08 m** at (−624.1, ±75.1, 68–70 m): the open-ground spots beside the
apron that `land_out.candidate_spots` found inside our own box fence (x −743.5 … 505), used as outer-search climb
points and land-out spots. Also corner cuts (4–8 m, routes from the pads to the corridor across the apron's front
corner) and edge touches (≤ 2 m).

## The fix (`cdawn/autonomy/geofence.py`)

- **The shape, derived, not typed:** forest = the manifest's mission extent; apron = the manifest's spawn pads' bounding
  box + half the pad spacing + `world.gcs.pads.apron_margin_m` (3.0, `uavsim` `site.py`); corridor = from the apron's
  front edge to the forest edge, the forest's full width, on whichever side the apron lies. Held as two overlapping
  boxes: `main` (forest + corridor, convex) and the apron (reaching into `main`).
- **Planned points on open ground:** land-out / switch-off spots, climb points and report points must lie in `main`,
  `policy.geofence_margin_m` (2.0 m) inside. A straight leg between two such points cannot leave the fence.
- **Legs from over the apron:** a climb point is used by a pad only if the straight leg from that pad stays the margin
  inside (`land_out.climb_points`); a land-out / bridge / recall spot only if the leg from where the drone starts does
  (`land_out.reachable`). No detour is planned: the leg flown is the leg the separation check sampled. With no such
  point the existing fallbacks apply (no excursion from that pad / no route, keep the schedule).
- **The safety layer** (every setpoint) keeps the stopping point 1 m inside the shape instead of the box (`Airspace.shape`,
  `in_fence`, `clamp`); **the twin's** `geofence_exit` event and the console's fence light count against the shape.
- Separation, battery, line geometry and schedule numbers are unchanged; `formation.py` is untouched (the design cache
  and `--schedule-only` values stay: `n_slots`, `fleet_needed`, `covered_fraction` are computed there).

## Tools

- `tools/uavsim_fence_check.py <archive>`: a `uavsim` run against the shape, every pose, built from the manifest and
  scenario with its own code (not `geofence.py`). Exit 1 if any pose is outside.
- `fence_watch.py`: runs a twin harness unchanged and judges every twin pose of every drone with the tool's shape.
- `run_q3r.sh` (gate 2), `run_batch.sh` (gate 1), `summarise.py` (gate 1 table).

## Gate 2 (twin): the Q3 re-fly's inject on flight A's layout, R_COMM 100, 3500 s — **passes**

`bash run_q3r.sh <tree of 9561fa7's code> q3r`, then `python3 compare_q3r.py q3r > q3r/compare.txt`. The eight runs of
`../q3r_combined_20261130/` (none, each disturbance alone, both switch-offs, all together), every pose judged by
`fence_watch.py`, compared with the same runs on the hand-in code `81beeb5` (`../q3r_combined_20261130/twin/`).

| run | sites 81beeb5 → fix | inside 10 s | route to the mast | closest pair (m) | outer launches | recovery (s) | drones outside the geofence | hard-constraint events |
|---|---|---|---|---|---|---|---|---|
| none | 9 → 9 | 8 → 7 | 0.7726 → 0.7552 | 25.0 → 24.34 | 31 → 29 | — | 0 | 0 |
| outage | 9 → 9 | 7 → 7 | 0.7443 → 0.7282 | 25.0 → 24.34 | 31 → 29 | — | 0 | 0 |
| a (search drone off at 900 s) | 9 → 9 | 8 → 8 | 0.7595 → 0.7315 | 25.0 → 24.34 | 31 → 28 | 181.7 → 454.3 | 0 | 0 |
| b (gate link off at 1500 s) | 9 → 9 | 8 → 7 | 0.7613 → 0.7480 | 25.0 → 22.57 | 31 → 28 | 0.0 → 0.0 | 0 | 0 |
| ab (as Q3 flies) | 9 → 9 | 6 → 7 | 0.7306 → 0.7205 | 25.0 → 22.57 | 31 → 28 | 726.8, 0.0 → 454.3, 0.0 | 0 | 0 |
| loss | 9 → 9 | 8 → 7 | 0.7726 → 0.7552 | 25.0 → 24.34 | 31 → 29 | — | 0 | 0 |
| emerg | 9 → 9 | 8 → 7 | 0.7726 → 0.7552 | 25.0 → 24.34 | 31 → 29 | — | 0 | 0 |
| all | 9 → 9 | 6 → 7 | 0.6900 → 0.7020 | 25.0 → 22.57 | 32 → 25 | 726.8, 0.0 → 454.3, 0.0 | 0 | 0 |

- **0 fence exits in all 8 runs** (every twin pose of every drone; the twin's own `geofence_exit` count, now on the
  shape, also 0). 0 hard-constraint events; longest sortie 1174.4 s in every run, as before.
- **Each disturbance reacts in `all` as alone:** 59 reactions expected, 59 flown; the 47 missing and 47 extra are all
  the known 0.8 s outage shift of the GCS's planning cycle (checked one by one, none unexplained).
- **Costs (twin):** reports inside 10 s −1 in five runs, +1 in two (`ab`, `all`); route to the mast −0.01 to −0.03
  (`all` +0.012); outer-search launches −2 to −7 (climb points must now be on the corridor, reached straight from the
  pad: fewer per pad). Recovery: the search drone's slot (`a`) refilled later (454.3 s against 181.7 s alone), but
  with both switch-offs earlier (454.3 s against 726.8 s).
- **Closest pair 24.34 / 22.57 m (25.0 m before), still above R_SAFE 20 m and inside the hand-in code's own range at
  R_COMM 100 in the final batch (22.77–23.81 m, twin).** Both are at the apron's front edge, traced in
  `dbg/` (full-length re-fly of `b` with its log): at 131 s an outer-search drone leaving a back-row pad at 20 m
  crosses the front row toward its corridor climb point while the line's next entrant, launched 5.4 s late (held while
  the apron was busy), climbs; at 1516.8 s the line's entrant `uav_10`, pushed north by the safety layer to y ≈ 19 m
  (the fence's 1 m inset stops it there), passes 22.6 m from the refill `uav_17` lifting off its pad. Before the fence,
  the outer search left the apron sideways (y ±75), off the take-off rows; the e-mail's fence leaves only the corridor.
  **Shown safe only in the twin: watch these two places in `uavsim`.**
- A first version (`dbadc98`, stopping point only) still cut the apron's corner by up to 6.73 m on the line's own
  return legs (45 m) and one take-off leg (`q3r_dbadc98_fail/`); fixed by checking the path to the stopping point
  (`9561fa7`).

## Gate 1 (twin)

(running)
