# Brief B01 — make the twin honest about the scored world, then re-measure

Status: **open** · written 2026-11-16 by the reviewer · plan steps **W3.2, W3.1, W3.0** in
[05](../05_PLAN.md) · machine: any · size: about one day · do the parts **in the order below**.

Read first: `CLAUDE.md`, `docs/STATUS.md`, 05 package W3, 03 entries C10, S8, S20, S22, S56, S59,
and 04. Do **not** start W3.3 (the sweep line): it gets its own brief.

## Why this comes first

Two things make every number we have unreliable for the organisers' world, and both change the
baseline that the next piece of work (W3.3) is judged against:

1. Drones fly 20.8–23.8 minutes per sortie against a 20-minute limit
   (`eval_results/audit_20261115/sortie_duration.txt`).
2. In the 500 m "mirror" every drone carries thermal and LiDAR sensors that the organisers' drone
   does not have.

The third part (a Docker image) is independent and is the fallback submission.

---

## Part 1 — W3.2: no sortie longer than `T_MAX_BATTERY`

**What is wrong.** `cdawn/models/energy.py::Battery.full` sets capacity to hover power ×
`T_MAX_BATTERY`. Cruise draws less than hover (104 W hovering, 69 W at 10 m/s in the current
scenario), so a drone that mostly cruises stays airborne about 30 % longer than `T_MAX_BATTERY`.
The organisers define the battery as a **time** ("`T_MAX_BATTERY: 20  # minutes (max. battery time
for UAVs)`", `[S22]`), say endurance "cannot be assumed higher" `[S20]`, and read flight endurance
from logs with their own scripts `[S27][S59]`.

**Required behaviour.**
- From the moment a drone leaves its pad until it is back on it, elapsed time ≤ the
  `T_MAX_BATTERY` in force. This holds in every profile, including `endurance_drop` (the limit
  falls to 15 minutes mid-flight `[S20]`) and `battery fault`.
- If the limit drops below what a drone has already flown, it returns at once by the existing
  emergency-landing path; this is logged, and it is the one case where an overtime is tolerated
  (report it separately).
- The onboard return trigger, the GCS's usable-time estimate (`GCSBrain._usable_s`), the landing
  order (`Beacon.endurance_s`) and the "critical" landing rule all agree with the new limit, so no
  planner believes in time the drone does not have.
- The twin's truth side reports it: a `sortie_overtime` event in the judge log, and metrics
  `longest_sortie_s` and `sortie_overtime` in `cdawn/eval/metrics.py`.

**Recommended design (you may choose another; justify it in 07).** Treat the battery as flight
time: an airborne second never costs less than a hovering second. Put the floor in the shared
model (`cdawn/models/energy.py`), so the twin's drain and every autonomy estimate use the same
rule and cannot disagree. Things that cost more than hover (climb, battery fault) still cost more.
This keeps energy and time as one quantity: `energy_j / hover power` is exactly the seconds left.
The alternative, a separate sortie clock beside the energy model, needs every trigger to take the
smaller of two numbers and is easier to get subtly wrong.

Whatever you choose: the twin's truth and the autonomy's estimate must come from the same code
(`cdawn/models`), and nothing may be typed as a literal (04).

**Where.** `cdawn/models/energy.py`, `cdawn/autonomy/energy.py` (`return_energy_j`),
`cdawn/autonomy/agent.py` (return trigger near "energy_home_j", critical landing, beacon
endurance), `cdawn/autonomy/gcs.py` (`_usable_s`, landing schedule), `cdawn/twin/sim.py`
(`_integrate`, `_truth_checks`), `cdawn/eval/metrics.py`, `tools/sortie_duration.py` (keep it
working; it is the independent check).

**Gate.**
1. A new test that fails on `8f9cb4a` and passes after: a drone cruising at `v_max` cannot stay
   airborne past `T_MAX_BATTERY`; and after `t_max_battery_min` is lowered mid-flight, every drone
   is on its pad within the new limit or flagged as the tolerated case.
2. `python -m pytest -q` passes.
3. Batch with logs, 500 m world, seeds 1–5, profiles `baseline,fail1,endurance_drop`, `R_COMM`
   50 and 100, into `eval_results/w32_<yyyymmdd>/`. `python tools/sortie_duration.py` on its logs
   exits 0. Flat batteries: 0. Collisions and geofence exits: 0.
   Note: `--keep-logs` with two `--rcomm` values writes both runs into one folder (06 §D
   2026-11-15). Either fix that first (it is plan step W6.1: the log folder name must carry profile
   and parameters) or run the two ranges as separate batches. Fixing it is preferred.
4. `tools/compare_batches.py` against `eval_results/d40_20261114/b500/runs.jsonl` for the shared
   profiles. Finds and score **will** change (drones now have less time in the air): report the
   change as it is.

---

## Part 2 — W3.1: the 500 m mirror carries the RGB camera only

**What is wrong.** `cdawn/twin/sim.py::make_manifest` gives every vehicle
`[rgb, thermal, lidar]` in both scenarios, and `cdawn/autonomy/sensing.py::SensorSuite` is built
from the scenario, not from what the vehicles carry. The organisers' drone has one RGB gimbal
camera `[S8][S56]`.

**Required behaviour.**
- The sensor list per vehicle comes from the scenario (suggested key `fleet.sensors`).
  `forest_1km` keeps all three; `uavsim_forest_500` lists the RGB camera only.
- The twin produces observations only for sensors a vehicle carries: in the 500 m world no
  thermal or LiDAR `CandidateObs` and no `CanopyObs`.
- The autonomy plans with the sensors in the **manifest**: coverage accounting, lane spacing and
  confirm logic use RGB only when that is all there is. With no LiDAR the canopy is never
  measured, so heights come from the scenario's canopy prior (8 m in this world, `[S16]`).
- `OwnState.agl_m` stays (a real drone has height above ground from its autopilot).
- `forest_1km` behaviour is unchanged (it is frozen, 00 §6): its tests must still pass untouched.

**Where.** `cdawn/twin/sim.py` (`make_manifest`), `cdawn/twin/sensors.py` (`observe`),
`scenarios/forest_1km.yaml`, `scenarios/uavsim_forest_500.yaml`, `cdawn/config/manifest.py`,
`cdawn/autonomy/sensing.py`, `cdawn/autonomy/gcs.py` and `agent.py` where they assume a sensor.

**Gate.**
1. New tests: every vehicle in the `uavsim_forest_500` manifest has exactly one sensor, kind
   `camera.rgb`; a short 500 m mission emits no thermal, LiDAR or canopy observation; `forest_1km`
   still emits all kinds.
2. `python -m pytest -q` and `python tools/verify_all.py --skip-upstream` pass.
3. **The new baseline batch**, on the code with Part 1 and Part 2 both in: 500 m world, seeds 1–5,
   profiles `baseline,fail1,fail3,ber_1e-4,combined`, `R_COMM` 50 and 100, into
   `eval_results/w31_<yyyymmdd>/` (no logs needed). `tools/compare_batches.py` against d40.
   This batch replaces 08 §1 as the reference for W3.3. Report it honestly even if finds drop.

---

## Part 3 — W3.0: Docker image for the twin, console and batch runner

**Why.** Team PUSHPAK runs a Docker container on its own machine and nothing else `[S59]`. This
image is the fallback submission. It is independent of Parts 1 and 2: do it while a batch runs.

**Required.**
- `Dockerfile` on a slim official Python base, non-root user, dependencies from a pinned
  `requirements.txt` (pin the versions you test with; keep the lower-bound list as
  `requirements.in` or comments), no network needed at run time (three.js is vendored).
- `scripts/run.sh` (or equivalent) with three verbs: console, tests, batch. The console must be
  reachable from the host: the server binds `127.0.0.1` unless `CDAWN_HOST` is set
  (`cdawn/server/app.py::main`).
- Batch results and logs land in a mounted folder, not inside the container.
- Evaluator parameters can be supplied from outside: mount a `params.yaml` and point
  `CDAWN_PARAMS` at it (04 §2).
- The organisers' machine is x86-64; this Mac is arm64. The image must build for both.

**Gate.**
1. `docker build` succeeds natively, and `docker buildx build --platform linux/amd64` succeeds.
2. `docker run` console: `curl` of the published port returns the console page.
3. `docker run … tests`: the suite passes inside the container.
4. `docker run … batch` with one seed writes `runs.jsonl` into the mounted folder.
5. A mounted `params.yaml` with `R_COMM: 100` is visible in that run's provenance.
6. README "Run it" gains the three Docker commands.

---

## Rules for this brief

- One part at a time, in order (Part 3 may overlap a running batch). Commit after each step that
  passes its check (CLAUDE.md §6: one line, type prefix, no AI mention, do not push).
- Record as you go, in the same commit as the change: 06 §D (one row per check, with the evidence
  path), 07 (a `D#` for each design decision, a change-log row), 05 (status marks on W3.0, W3.1,
  W3.2, and W6.1 if you fix the log folder), `docs/STATUS.md`, 01 §9, 02 §4 for the new metrics.
- If a gate fails twice, stop and write down what you tried (CLAUDE.md §4). Do not weaken a gate,
  a test or an audit to make it pass.
- Do not touch `web/`, the 1 km scenario's behaviour, or anything under W3.3 and later.
- Batches take minutes to an hour: run them in the background and keep working.

## Report back (end of the session, for the reviewer)

Write this at the bottom of this file under a `## Result` heading, then set Status to
**done, awaiting review** (or **stopped**, with why):

1. For each part: what you changed (files), the design you chose and why, the commit hashes.
2. For each gate item: pass or fail, with the evidence path or command output.
3. The comparison table against d40 (finds, in-10 s reports, connectivity, appearance → detection,
   recovery, separation violations, longest sortie), and what you think explains each change.
4. What you could not verify, and anything you noticed that is outside this brief.
