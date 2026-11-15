# 04 · The no-hardcode contract

Status: **v1 · 2026-11-08**, one correction 2026-11-15 (§2 server row). Enforced by `tests/test_no_hardcode.py` and `tests/test_fairplay.py`
(both run on every commit; see [06](06_VERIFICATION_CHECKLIST.md)).

## 1. The rule

**Only `cdawn/config/` reads the world.** Every other module asks it. No file under `cdawn/` outside
`cdawn/config/` and `cdawn/twin/` may contain a number, port, topic, bound or name that describes
the environment, fleet, hardware, or evaluator parameters. `cdawn/twin/` may contain *model*
parameters only when they arrive through the scenario file.

Allowed literals anywhere: mathematical/physical constants (π, g = 9.80665, speed of light,
Boltzmann), unit conversions, array indices, 0/1/2 used structurally, and numbers inside tests as
**check values**.

## 2. Where every value comes from

| Value | Source (in priority order) | Ledger |
|---|---|---|
| `R_SAFE`, `R_COMM`, `T_MAX_BATTERY` | `params.yaml` path from env `CDAWN_PARAMS`, else `params.yaml` beside the scenario; live overrides from the control panel; `R_COMM` clamped to `comms.r_comm_ceiling_m` | S20–S22, C2 |
| Search area, GCS pose, pads, spawn poses, sysids, endpoints, camera topics, marker spec | uavsim manifest (`CDAWN_MANIFEST` env, else documented default path) **or** the twin scenario's equivalent manifest block — same schema | S7, S9 |
| Camera intrinsics | `camera_info` if published, else derived: `fx = (w/2)/tan(hfov/2)` from declared width and HFOV; source recorded in provenance | S8 |
| Footprint, lane spacing, cell size, pixels-per-marker-cell | **functions** of altitude and intrinsics, evaluated at run time | — |
| Max speed, accelerations, turn rate | scenario `vehicle:` block (default speed from S23) | S23, C7 |
| Power model constants (Ω, R, δ, k, d0, s) | scenario `vehicle.power:` block, each with a comment citing S45 / S18; normalised so hover endurance = `T_MAX_BATTERY` | S45 |
| Sensor model parameters (thermal threshold, AOS gain, LiDAR pulse density, decode curve) | scenario `sensors:` block; decode curve fitted to S15 points at startup, never typed in code | S15, S40–S43 |
| Canopy optics (G, Ω clumping, leaf-area density per species) | scenario `forest.species[]` | S40 |
| Tree height distributions | scenario `forest.species[].height_weibull{k, lambda, min, max}` | S41 |
| Site timing window, at-start range | scenario `sites.timing` (default mirrors S12) | S12 |
| Priority weights, score decay | scenario `scoring:` | 02 §3 |
| Safety factors, hysteresis, tether margin, bid weights | scenario `policy:` or tuned `models/policy_theta.json` (with provenance) | M10 |
| Report deadline `T_report` | scenario `comms.report_deadline_s` (default from S24) | S24 |
| Server host/port for the console | env `CDAWN_HOST`, `CDAWN_PORT`; defaults in `cdawn/server/app.py::main` (the file `cdawn/config/runtime.py` named here before 2026-11-15 never existed) | — |
| Terrain shape (relief, wavelength, octaves, persistence, ridge weight) | scenario `world.terrain` | 07 D20 |
| Holding height over the apron; canopy prior outside the search area | scenario `policy.hold_agl_m`, `forest.canopy_prior_outside_m` | S2, 07 D21 |
| Lane spacing; sector size; report re-send period | functions of the sensor swaths at the flight height and `policy.lane_cue_loss_max`; `policy.sector_lanes`; `policy.plan_refresh_s` | 07 D27, D29 |
| Confirm height | max of `policy.confirm_agl_m` and the height at which the thermal footprint contains the confirm orbit (derived from `sensors.thermal`) | 07 D28 |
| Console button magnitudes and slider bounds (wind gust, battery-fault factor, R_COMM / R_SAFE / T_MAX ranges) | scenario `console:` block, sent to the browser in `init.console`; R_COMM upper bound is `comms.r_comm_ceiling_m` | S20, S21, S25 |
| What the browser draws (terrain, trees, pads, mast height, deadline, fleet limit) | the server's `init` message only; `web/` holds presentation constants (colours, mesh detail, glyph scale) and no world value | — |

## 3. What the audits reject

**Hardcode audit** (`tests/test_no_hardcode.py`) walks `cdawn/` except `config/`, `twin/` and tests,
parses each file's AST, and fails on:
- integer literals in the UDP range 5760–5999 and 14000–15999 (ports, S7);
- the literals `250`, `-250`, `500`, `1000`, `365`, `-365`, `356`, `-356` (area/GCS bounds);
- `640`, `480`, `115`, `2.0` used as camera width/height/HFOV (checked by name context);
- `3.0`, `2.4` as marker/plate sizes; `20`, `50`, `100` next to names containing `safe`, `comm`,
  `range`, `battery`, `endurance`;
- latitude/longitude-shaped floats (|x| ≤ 180 with ≥ 4 decimals);
- f-strings or literals matching `/…/gimbal_cam/…` or `udp:`.

An exemption list in the test needs a written reason per entry and fails if an entry stops matching.

**Fair-play audit** (`tests/test_fairplay.py`) fails on, anywhere under `cdawn/autonomy`, `cdawn/comms`,
`cdawn/backends/uavsim*`:
- any import from `cdawn.twin` (truth lives there);
- strings `ground_truth`, `/world/` (other than via manifest camera topics), `roi_forest.yaml`,
  `.sdf`, `uavsim_runs`, `poselog`, `roi_schedule`;
- the RTL command: `MAV_CMD_NAV_RETURN_TO_LAUNCH`, mode string `"RTL"`, or its numeric id 20 next to
  `command_long`.

And a run-time check: the uavsim backend asserts every ROS subscription is a camera topic named in
the manifest.

## 4. Provenance record (first line of every run log)

`{code_version, scenario_name, scenario_sha256, manifest_path, manifest_sha256, params_path,
params_values, intrinsics_source, policy_theta_sha256|null, seeds, python, numpy, platform}` —
a result that cannot say where its numbers came from is not a result.

## 5. Checklist for a reviewer adding a constant

1. Is it a property of the world, fleet, hardware or evaluator? → it goes in config, with an `S#`.
2. Is it a modelling choice? → scenario/policy file, grade **A** in 03, logged in provenance.
3. Is it derivable? → write the function, not the number; put the number in a test as a check value.
