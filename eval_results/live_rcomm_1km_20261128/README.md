# Live R_COMM change on 1 km: how long the GCS's step takes (twin, 2026-11-28)

**Question (the user's).** Starting a 1 km run can take minutes to plan (07 D249). The organisers may change
communication parameters during a run without a restart (QA Q27, Q33, Q35 of 2026-10-29; 03 S25, S26). Does a live
R_COMM change make the GCS plan for minutes too, stalling the twin or, in `uavsim`, the runner (07 D231)?

**Run.** Twin only, code `558e3f8` plus the uncommitted 07 D249 console change (no autonomy code touched),
`uavsim_forest_1000`, seed 1734979148 (flight A's layout), the console's conveyor start (`console_run`), R_COMM changed
with `Simulation.set_param` at mission time 300 s, then flown 30 s (from 50 m) or 120 s (from 100 m). Wall time per
`sim.step()` on the development Mac with other work running (load about 3–5). Script: `live_rcomm.py`
(`python live_rcomm.py <seed> <new R_COMM> [<start R_COMM>]`, `PYTHONPATH` = the repository); output: `timings.txt`.

| Live change | GCS event (07 D206 / D207 / D111) | Slowest step after the change (wall) |
|---|---|---|
| 50 → 100 | none logged: the line is still valid (D206) | 0.0 s |
| 50 → 45 | `conveyor_change_kept`, "no line fits" (D207) | 2.7 s |
| 50 → 30 | `conveyor_change_kept`, "no line fits" (D207) | 0.1 s |
| 100 → 75 | `conveyor_change_announced`, successor line from 1788.5 s | 2.0 s |
| 100 → 50 | `conveyor_change_kept`, "no line fits" (D207) | 0.5 s |

The 50 → 100 row was run by the script's first version, which read `sim.gcs.events` (emptied into the recorder every
step) and so printed no events; D206 logs no event for a loosening change in any case.

**Reading.** No live R_COMM change stalls the GCS for long: the mid-flight check is one `formation.design` at the new
range, not the start's search over spacings and fleets (`console_run`), so the worst step is 2.7 s, against the
32–48 s that once made `uavsim`'s runner judge live autopilots dead (07 D231, fixed by D232). Two costs that are not
stalls, seen here and not measured further: after 100 → 75 the new line starts only at 1788.5 s (D206's comment: a
replaced line costs about a sortie with no chain); after 100 → 50 no line fits for the line in force, so the line
built for 100 m hops flies on at 50 m and reports wait for store-and-forward, although a fresh start at 50 m does fly a
line. Twin wall times on this Mac; not flown in `uavsim` (no queued flight changes R_COMM live).

Starting at R_COMM 100 on this layout, `console_run` planned for more than 10 min wall before the first step.
