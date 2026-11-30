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

## Results

(filled in below as the gates finish)
