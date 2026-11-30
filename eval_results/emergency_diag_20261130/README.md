# Why the twin's emergency survivor is never reported (2026-11-30, twin only, no code change)

**Verdict: (a) twin and metric artefact. Change the report wording only.** The survivor the twin places for an
`emergency` command has no marker plate. The drones carry only the RGB camera, which can only decode plates. So no
sensor of ours can ever produce an observation of that survivor, in any flight, however well the region is
covered. `uavsim` places no survivor at all, and nothing the organisers have published says their "new emergency
task" places one. The scored behaviour is region coverage (02 section 4, 07 D154), and it works every time.

Code: the final twin batch's flying code `217af60`, which is the hand-in code `81beeb5`
(`~/Desktop/iitb/final_twin_20261129/code`). The re-flown flight used fleet 24, as the batch did at `85c21ae`.

## Cause: three locks, any one of which is enough

1. **The survivor has no plate.** `Simulation.emergency` (`cdawn/twin/sim.py:385`) places a `Site` of type
   `survivor` with `emergency=True` at the marked point. It gets a negative `marker_id` (`-1 - idx`) and appears
   at the time of marking. The RGB decode skips it on purpose: `cdawn/twin/sensors.py:150`,
   `if in_rgb and tau >= self.min_tau and not site.emergency:  # emergencies carry no plate`. It never yields a
   `MarkerObs` or a plate `CandidateObs`.
2. **The drones carry only the RGB camera.** `scenarios/uavsim_forest_500.yaml:95` has `fleet.sensors:
   [camera.rgb]` (S8, S56), and `uavsim_forest_1000.yaml` extends it. The twin passes `carried` to `observe`, so the
   thermal and LiDAR branches, which could see a plateless survivor, never run.
3. **Conveyor agents drop every cue anyway.** `cdawn/autonomy/agent.py:389`,
   `if isinstance(obs, CandidateObs) and self.conv is None:  # conveyor: no confirm orbit (the decode is it)`. Under
   `policy.mode conveyor`, only a decoded marker becomes a report.

The metric does what it says. `metrics.summary` counts the survivor in `sites_spawned` (11). `match()` would pair a
`thermal` report with it, but no report is ever made (`false_reports` 0 in every flight). So `sites_found` is 10 and
`emergency_report_s` is null. `emergencies_covered` is 1 because the judge's footprint test (`sim.py:516`,
`rgb_over` on true poses) is separate from detection.

## Evidence: one 500 m flight re-flown with a probe

Flight: `h500/fly15.py code conveyor 50 1 emergency`, run from `~/Desktop/iitb/final_twin_20261129` with the
`cdawn_q4fly` venv. The record tag got a `diag` suffix so the flight wrote its own log folder. The wrapper
(`probe.py`, output only) logged every step in which a drone was within 60 m of an emergency site, and every
`MarkerObs` or `CandidateObs` an agent received. The probe log and the run folder are deleted; they are not in git.

- **Spawn:** at 900 s, at (150, 150) on the 500 m world (fx 0.8, fy 0.8). The batch's `dist_events` show the same
  spawn: `disturbance` `emergency`, `emergency_task`, and `sweep_turn`.
- **Overflights:** the survivor sat inside a drone's RGB footprint on **614 steps across 10 passes by 10 drones**:
  `uav_8` (first, 983.0 s, which is 83 s after marking, as in the batch's 82.8 s), then `uav_9`, `uav_11`, `uav_12`,
  `uav_14`, `uav_15`, `uav_17`, `uav_1`, `uav_3` and `uav_19`, up to 2216.0 s. Search passes were at 20 m above
  ground and 6.2–8.1 m/s, with about 6–7 s in the footprint per pass (for example `uav_9`, 1018.6–1025.8 s,
  6.2–6.5 m/s). `uav_8`, `uav_17` and `uav_3` also crossed it at 45 m, the transit layer. The line of sight was
  clear (`tau` 1.0) on most steps. The point is open ground, not under canopy, and some slant views went through
  crowns (minimum `tau` 0.089). Every drone carried `['camera.rgb']` only.
- **Camera:** **0 observations of any kind** came from the survivor (no `MarkerObs`, and no plate, thermal or LiDAR
  `CandidateObs`). In the same flight, the agents received 11 883 `MarkerObs` and 4 440 plate cues from the 10 real
  sites. The plate cues were all dropped under conveyor mode, as designed, because the decode is the report.
- **Report:** none was made for the survivor, so none was lost. `false_reports` is 0, so no report went unmatched.
- **Record:** the flight's metrics match the batch's fleet-24 `rec_500/conveyor_emergency_r50_s1.json` (as committed in `85c21ae`; the 500 m batch is being re-flown at fleet 20, the organisers' 500 m fleet, which does not touch the cause above) exactly. Both have
  `sites_spawned` 11, `sites_found` 10, `false_reports` 0, `emergency_response_s` 82.8, `emergency_report_s` null and
  `emergencies_covered` 1. The flight also had 0 collisions and 0 separation violations, its closest pair was 25.0 m,
  and all drones got home (wall time 127 s with the design cache).

## Would the same happen in `uavsim`? No. There is nothing there to find

- `cdawn/backends/uavsim/inject.py:22` says: "`emergency {x, y}`: the GCS gets a priority region. No site is
  placed: that would change the world (S17)." A team may not change the world, its placement or its logging (S17,
  MAN section 8).
- Q1 in `uavsim` (`eval_results/uavsim_q_1km_20261127/q1/events.jsonl.gz`, `d7b3d0d`, 1 km, R_COMM 50) logs
  `disturbance` `emergency` (−300, −300) at mission time 1300.19 s, `emergency_task`, then `sweep_turn` false
  (`waiting_for` `outer_search_route`) and true 12.9 s later. All its `gcs_report` records have marker ids 0–9.
  There is no extra site, and `uavsim` sites are only the world's ArUco plates (S13, S14).

## Does the organisers' new emergency task place a survivor? Nothing says so

docs/03 S58 (the PS PDF, pp. 3–5): the swarm must "prioritise newly emerging high-priority regions". Stage 2
scenarios carry hidden disturbances that include "new emergency tasks". S51 and S71 name no new site, no new marker,
and no scoring of one. Every scored site is an ArUco plate with an id from 0 to 9 placed when the world is built
(S13, S14), and the mission log's `report` carries a `marker_id` (S71). So the task reads as a region to prioritise,
which is what 02 section 4 and D154 measure. If the organisers did add a new plate mid-run, it would go through the
same RGB decode as the 10 sites, which are reported in 10 of 10 normal flights. In every flight here, the region was
under a footprint (80 of 80 in the final batch).

## What to write (report and tables), and what not to

- Say: "In the twin, the emergency is scored as 02 section 4 defines it: marked → first camera footprint over the
  region (07 D154). Response: 803 s at 1 km R_COMM 50, 199 s at 100, 83 s and 70 s at 500 m, covered in 80 of 80
  flights. The twin's emergency survivor carries no marker and our drones carry only the RGB camera, so it is not
  detectable by design. `uavsim` places none (S17)."
- Do not count the survivor as a missed site. In `emergency` and `combined` records, `sites_spawned` 11 and
  `completion_rate` 0.909 include a site no RGB-only drone can find. Quote 10 of 10 real sites. The `priority_score`
  of those records is also diluted by this site's weight in `w_all`.
- Do not claim the emergency site is found or reported (as the final batch README already says).
- The real weak spot is speed, not detection. At 1 km R_COMM 50, the region waits 803 s for a footprint against
  02's 60 s target. That is D154's known cost of turning a sweep line instead of sending a drone, and it is outside
  this diagnosis.

No fix is proposed. A plate on the twin's survivor, or thermal on the fleet, would change the twin or the manifest,
not our behaviour in `uavsim`. Any code change after `81beeb5` would also be unflown in `uavsim` before the
2 Dec hand-in.
