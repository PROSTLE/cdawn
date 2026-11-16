# Brief B01 — make the twin honest about the scored world, then re-measure

Status: **reviewed 2026-11-16: accepted with follow-ups** ([R01](R01_review_20261116.md)); was done, awaiting review (worker, 2026-11-16) · written 2026-11-16 by the reviewer · plan steps **W3.2, W3.1, W3.0** in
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

---

## Result

Worker session, 2026-11-16, macOS arm64, Python 3.13.4 in a virtualenv from `requirements.txt`.
Branch: `main` (the session was told to stay on `docs/winning-plan`, which exists neither locally
nor on `origin`; `main` was checked out). Evidence folders: `eval_results/w32_20261116/` (Part 1),
`eval_results/w31_20261116/` (Part 2), `eval_results/w30_20261116/` (Part 3).

### 1. What changed, by part

**Part 1 — W3.2 sortie cap** (`df9d10e` code and tests, `141808d` batch evidence; 07 D50).
- Design: the recommended one. `RotorPowerModel.power()` (`cdawn/models/energy.py`) returns
  `max(aerodynamic power, hover)`, so energy ÷ hover power is at most the airborne seconds left;
  climb and a battery fault still cost more. `level()` stays the pure aerodynamic curve and is used
  only to choose speeds, so `best_range_speed` and the return speed are unchanged. Every budget uses
  `power()`: the twin's drain (`sim._integrate`), `return_energy_j` (cruise and landing legs now
  `power(v, 0)` instead of `level(v)`), `GCSBrain._usable_s` and the GCS battery-fault CUSUM (its
  expected drain must use the same rule or every drone would look faulty). `Beacon.endurance_s` and
  the critical-landing rule already divide by hover power and are now exact.
- Limit drop: `Battery.rescale_capacity` keeps the time already flown (left = new capacity − energy
  drawn) instead of the state of charge. An airborne drone whose new budget is below its own return
  trigger (k_safety × `Agent.energy_home_j`) keeps the trigger level, so it turns home at once
  instead of running flat; its sortie is **tolerated** only if even the expected return without the
  safety factor does not fit. The twin logs `sortie_limit_drop`.
- Truth side: `Vehicle.sortie_start` set on leaving the pad; judge events `sortie` (every flight,
  pad to pad, crash or mission end) and `sortie_overtime` (once per sortie, flagged `tolerated`);
  metrics `longest_sortie_s`, `sortie_overtime`, `sortie_overtime_tolerated`
  (`cdawn/eval/metrics.py`, rows in the batch summary).
- `tools/sortie_duration.py`: still reads only `state` snapshots; now holds each sortie to the limit
  in force when it ended, counts a flight still airborne at the end of the log, and lists tolerated
  sorties apart using `judge.jsonl` next to the log.
- W6.1 fixed first, as preferred: log folders are `<scenario>_<profile>_<params>_s<seed>_<stamp>`
  (`cdawn/eval/batch.py::run_tag`, `make_jobs`, `make_sim`; `Simulation(run_tag=…)`).
- Test replaced, not weakened: `test_battery_rescale_keeps_state_of_charge` asserted the old drop
  rule (a 17.5 min sortie after a 20 → 15 min drop), which W3.2 forbids; it is now
  `test_battery_rescale_keeps_time_already_flown` with a note.
- New: `tests/test_sortie_cap.py` (5), two tests in `tests/test_eval.py`, `tools/compare_metrics.py`
  (the comparison table below). Batch `logs/` folders are git-ignored (150 MB per 30 runs; runs
  replay bit for bit, 07 D39).

**Part 2 — W3.1 RGB-only mirror** (`d4a9237`; 07 D51).
- `fleet.sensors` in both scenarios (`forest_1km`: `[camera.rgb, camera.thermal, lidar]`;
  `uavsim_forest_500`: `[camera.rgb]`). `make_manifest` writes it into each vehicle;
  `Manifest.sensor_kinds()`; the twin keeps each vehicle's carried kinds and `SensorSim.observe(…,
  carried)` emits nothing for a sensor not carried (no cues, no false alarms) and canopy cells only
  with a LiDAR. `SensorSuite.from_scenario(sc, kinds)` drops thermal (`thermal=None`) and LiDAR
  (`has_lidar=False`, zero swath and pass probability), so lane spacing and coverage use the RGB
  footprint only; GCS coverage masks exist only for carried sensors. With no canopy observations
  `CanopyMap` keeps the scenario prior (8 m). `OwnState.agl_m` is unchanged.
- `forest_1km` unchanged: its tests pass untouched, and a 900 s, 6-drone, seed-4 run gives identical
  event and judge hashes before and after the change.

**Part 3 — W3.0 Docker image** (`5e20fee`; 07 D52).
- `Dockerfile` on `python:3.13.4-slim-bookworm`, non-root user, `requirements.txt` pins the full
  tested set (27 packages; lower bounds moved to `requirements.in`); `scripts/entrypoint.sh` with
  verbs `console`, `tests`, `batch`; `scripts/run.sh` runs as the host user, mounts `./out` (or
  `$CDAWN_OUT`) at `/out`, and mounts `$CDAWN_PARAMS` read-only at `/params/params.yaml`;
  `.dockerignore`; README "Run it" has the Docker commands. The server already binds `CDAWN_HOST`,
  which the image sets to `0.0.0.0`. `cdawn/twin/recorder.py::code_version` falls back to the
  build-time `CDAWN_CODE_VERSION` because the image has no git.
- `/app` is writable in the container because `tests/test_fairplay.py` writes a probe file into the
  source tree; the test was not changed.

### 2. Gates

| Gate | Result | Evidence |
|---|---|---|
| P1.1 new test fails before, passes after | **PASS** | `tests/test_sortie_cap.py` on the code of `e4ff719` (autonomy identical to `8f9cb4a`): 4 of 5 fail (cruise at `v_max` lasts 1812 s on a 1200 s budget; a drop to 4 min leaves a 274 s sortie); all 5 pass after. The seed-2 drop test passes on both |
| P1.2 `pytest` | **PASS** | 89 passed at `df9d10e` |
| P1.3 batch, sortie tool, hard constraints | **PASS** | `eval_results/w32_20261116/`: 30 runs, 30 log folders, `tools/sortie_duration.py` exit 0, longest sortie 18.96 min, 0 over the limit, 0 tolerated; flat batteries 0, collisions 0, geofence exits 0. One separation violation (see §4) |
| P1.4 compare with d40 | done | `compare_d40.md`, `compare_d40_metrics.md` in the same folder |
| P2.1 new tests | **PASS** | `tests/test_rgb_mirror.py` (5). The 1 km "every kind" test needed 1200 s, not 600 s: seed 3 has no thermal cue in its first 600 s on the old code either |
| P2.2 `pytest`, `verify_all --skip-upstream` | **PASS** | 94 passed; A1, A2, A3, A5 PASS, A4 skipped as asked |
| P2.3 baseline batch | done | `eval_results/w31_20261116/` (50 runs, code `5e20fee`), 08 §1b |
| P3.1 native and amd64 builds | **PASS** | `eval_results/w30_20261116/build_native.txt`, `build_amd64.txt` (exit 0; 121 MB arm64, 123 MB amd64) |
| P3.2 console from the container | **PASS** | `console_curl.txt`: HTTP 200, `<title>C-DAWN Console</title>` on the published port |
| P3.3 tests in the container | **PASS** | `tests_native.txt`: 94 passed. amd64 image under emulation: 29-test subset passed (`tests_amd64_subset.txt`) |
| P3.4 batch into the mounted folder | **PASS** | `batch_docker.txt`, `docker_batch_runs.jsonl`: `runs.jsonl`, `summary.md`, `logs/` written on the host |
| P3.5 mounted `params.yaml` in provenance | **PASS** | `provenance.txt`: `R_COMM` 100.0, `params_path` `/params/params.yaml` |
| P3.6 README | **PASS** | README "Run it" |

### 3. Against d40 (500 m world, same seeds 1–5, per-run mean ± std; source `eval_results/w31_20261116/by_range.md`, `compare_d40_metrics.md`)

Pooled over the five shared profiles (25 runs per cell):

| Metric | `R_COMM` 50: d40 → w31 | `R_COMM` 100: d40 → w31 |
|---|---|---|
| Finds per run (of ≈ 10.2) | 9.6 ± 0.8 → 9.9 ± 0.3 | 9.8 ± 0.7 → 9.8 ± 0.5 |
| Reports inside 10 s per run | 0.0 → 0.0 | 3.0 ± 1.1 → 2.8 ± 1.5 |
| Connectivity | 15.0 ± 4.3 % → 15.3 ± 4.6 % | 44.3 ± 5.7 % → 42.9 ± 6.0 % |
| Appearance → detection | 342 ± 83 s → 326 ± 69 s | 265 ± 103 s → 266 ± 67 s |
| Recovery (runs with a recovery) | 262 ± 263 s (N 14) → 166 ± 167 s (N 14) | 94 ± 214 s (N 14) → 31 ± 62 s (N 8) |
| Separation violations | 7 in 5 of 25 runs, worst 15.5 m → 5 in 5 of 25, worst 15.9 m | 2 in 2 of 25, worst 17.1 m → 1 in 1 of 25, worst **13.7 m** |
| Longest sortie | not measured (20.8–23.8 min in the 2026-11-15 audit) → 18.86 min | same → 19.25 min |

What I think explains each (explanations, not measurements):
- **Finds** did not drop when thermal and LiDAR were removed. The organisers' plates are never under
  canopy (`[S13]`, `sites.under_canopy_fraction` 0), so the RGB camera was already doing the finding
  in this world. The brief expected finds and score to change with shorter sorties; within the
  run-to-run spread they did not. I have no measured explanation for that.
- **Reports inside 10 s, connectivity, appearance → detection**: all within one standard deviation
  of d40. Neither change touches comms or the search pattern; W3.3 is what should move them. In the
  W3.2-only batch appearance → detection at `R_COMM` 100 baseline rose 200 → 312 s, but in w31 it
  is 276 s on the same profile and the spread is about ± 70 s, so I do not read it as an effect.
- **Recovery** looks shorter, but it is averaged only over runs where a recovery was logged (N 8
  against 14 at `R_COMM` 100), so the means are not comparable; I would not claim an improvement.
- **Separation**: fewer violations overall (9 → 6 in 50 runs) but the worst got closer (13.7 m in
  `combined`, `R_COMM` 100, seed not traced). The traced w32 case is two drones landing at once
  (below). Shorter sorties mean more landings, which is where violations happen; this is W5.1.
- **Longest sortie**: the cap works. The longest flight is 19.25 min against 20, and 15 min after the
  drop holds in every `endurance_drop` run.

### 4. Not verified, and outside this brief

- **Not verified**: the full test suite on the amd64 image (only 29 tests under emulation); a build
  on a clean x86-64 machine (the gate says "clean machine"; this was Docker Desktop on the arm64
  Mac); the console from Docker in a browser beyond the HTTP 200 page fetch (no WebSocket session
  was driven); the tolerated-overtime path in a full-length batch (`endurance_drop` falls at 300 s,
  when no drone is past 15 min, so it never fired; it is covered by
  `test_limit_below_time_flown_is_flagged_and_drone_returns_at_once` with short limits); the
  `combined` 13.7 m violation was not traced.
- **Separation, traced (w32, `endurance_drop` seed 4, `R_COMM` 50)**: `uav_2` was cleared to land at
  1097.2 s; `uav_7` started a `land_critical_energy` landing at 1099.0 s although the apron was
  busy, and they passed at 15.86 m. The critical rule requires "not busy" by beacon, so `uav_7`
  probably did not hear `uav_2` at that moment. For W5.1.
- **Return speed**: with flight time as the budget, the slowest-energy return speed
  (`best_range_speed`, about 69 W at cruise) no longer saves anything; flying home faster would give
  more time on task. Left unchanged here so W3.3 is judged against a baseline that differs only in
  the two required fixes. Candidate for 08.
- **Python version**: the image pins numpy 2.5.4 and scipy 1.18.1 on Python 3.13. The organisers'
  `uavsim` container is expected to run Python 3.10 (10 §2); I did not check whether these versions
  install there, and recent numpy releases have dropped 3.10, so the W2 backend likely needs its own
  pin set.
- The batch's `--keep-logs` provenance records the absolute `params_path`, which contains the local
  user's home path; the logs are not committed, but a reviewer publishing logs should check this.

## Review

Reviewer, 2026-11-16. Full review with method and evidence: [R01](R01_review_20261116.md).

**Verdict: accepted with follow-ups.** Parts 1 and 2 accepted; Part 3 accepted with follow-ups.
Gates re-run or re-computed independently: the suite (119 pass on `fd4239d`), the audits,
`tools/sortie_duration.py` on the w32 logs, and both batch tables from `runs.jsonl`.

Follow-ups, each now in a brief:
1. The sortie cap holds in the twin, not yet in the organisers' simulator (real landings take
   55–114 s): B02 Part 1, B03.
2. `eval_results/w31_20261116` is no longer the reference for W3.3: the calibrated-twin baseline
   replaces it (07 D58, B02 Part 1).
3. Build and test the image on real x86-64 (B03). Strip the absolute `params_path` from provenance
   before any log is published (B06).
4. Return at `v_max` (07 D67, B02). A late `T_MAX_BATTERY` drop profile so the tolerated-overtime
   path runs in a batch (B04).
