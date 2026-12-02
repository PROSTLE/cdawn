# C-DAWN · Team Hackatoons

**PUSHPAK Grand Challenge 2026 · GC-1 "UAV-X: Resilient BVLOS Swarm Challenge" · Stage 2 submission**

A swarm of 24 quadcopters searches a 1 km × 1 km forest for ten sites that appear over 30 minutes, and gets every find,
with its image, back to the ground control station (GCS) over a multi-hop radio with 100 m range. One line of drones
searches and relays at the same time, turning about the GCS like a clock hand. Fresh drones enter at its base, each
steps outward on a shared clock, and the one longest in the air flies home to recharge. Spare drones search the rest of
the forest and replace lost ones.

![The operator console replaying uavsim flight q3h: the spare has bridged the lost gate relay and the whole line has a route](docs/report/figures/fig4_console_3d.jpg)
*The operator console replaying `uavsim` flight q3h on the submitted code, 92 s after the drone next to the GCS was
switched off: a spare has taken its slot and every line drone has a route again.*

**Demo video:** [youtube.com/watch?v=LhkEmnv7MIs](https://www.youtube.com/watch?v=LhkEmnv7MIs), one full `uavsim` flight (q3h) with
every disturbance injected and recovered from.

## Contents

1. [Results](#results)
2. [How it works](#how-it-works)
3. [What is in this submission](#what-is-in-this-submission)
4. [Run it in the organisers' simulator](#run-it-in-the-organisers-simulator)
5. [Change the conditions](#change-the-conditions)
6. [Check a run](#check-a-run)
7. [Run our twin simulator and the console](#run-our-twin-simulator-and-the-console)
8. [Reproduce the report](#reproduce-the-report)
9. [Repository layout](#repository-layout)
10. [Team and licence](#team-and-licence)

## Results

All on the 1 km forest with 24 drones and the organisers' default parameters (R_COMM 100 m, R_SAFE 20 m, T_MAX 20 min),
on the submitted flight code. `uavsim` is the organisers' simulator (Gazebo, ArduPilot SITL, ROS 2); the twin is our own
simulator running the same autonomy code, used for repetitions.

| | `uavsim` b100, undisturbed | `uavsim` q3h, four disturbances injected | Twin, 80 flights, 8 profiles |
|---|---|---|---|
| Sites found | 9 of 10 | 9 of 10 | 10 of 10 in every flight |
| Reports with image at the GCS within 10 s | 8 of 9 (median 0.49 s) | **9 of 9** (median 0.55 s) | 7.2 ± 0.8 undisturbed, 6.5 ± 1.1 combined |
| Report packets delivered | 100.0 % | 96.4 % | 98.5 % undisturbed, 95.9 % combined |
| Connectivity availability, all airborne drones | 80.9 % | 77.0 % | 78.4 % undisturbed, 71.7 % combined |
| Relay chain broken during battery rotation | never (24 219 positions) | — | — |
| Emergency region: first drone within 20 m | — | 298 s after the mark | — |
| Closest airborne pair (limit 20 m) | 24.94 m | 24.96 m | 22.38 m |
| Longest sortie (limit 1200 s) | 1161.4 s | 1161.5 s | 1174.6 s |
| Collisions, geofence exits, flat batteries | 0 | 0 | 0 |

q3h is one mission with a 90 s GCS outage, two drones switched off (one of them the relay next to the GCS), 20 % packet
loss and a new emergency region, injected at fixed times. Over the whole project we recorded more than 2,100 twin flights
(over 24,000 drone-hours) and 56 `uavsim` runs, 17 of them full-fleet flights on the 1 km forest. Every number above is
recomputed from the flight's own logs; the report's §13 maps each one to its files.

## How it works

![The line sweeps and turns back: six frames of uavsim flight b100 replayed in the console](docs/report/figures/fig5_sweep.jpg)
*`uavsim` flight b100 replayed in the console, about two minutes per frame. White: radio routes. Blue: camera images.*

- **Pivot relay line.** Eleven slots 95 m apart (inside the 100 m radio range) on a line that turns about the GCS, so
  the line itself is both the search pattern and the relay network. Where the tip would leave the forest the whole line
  shortens in proportion, so no two drones close in.
- **Battery rotation as a conveyor.** On a shared clock the drone at the tip flies home, every other drone steps one
  slot outward and a fresh one enters at the base. No sortie can be planned longer than T_MAX, and no message is needed
  to keep the rotation going.
- **Separation by structure.** Searching, returning and outer-search drones fly at different heights, and every pair of
  slots is checked before take-off. A reactive safety filter underneath checks every setpoint.
- **Outer search, bridges and dispatch.** Spare drones search the area the line never reaches, fly into the gap when a
  drone is lost, and go to a new emergency region if their checked route gets there before the line.
- **Store and forward.** Reports follow the route with the fewest expected transmissions, retry hop by hop, and wait on
  the drone when no route exists, so a find is delayed, not lost.
- **Sized from the inputs.** Slots, spacing, rotation period and fleet are computed from the organisers' manifest and
  `params.yaml`. No world value is written in the code, and a test fails the build if one is.

![System architecture](docs/report/figures/fig1_system_architecture.png)

When a drone is lost, a spare takes its place in the line. Here the relay next to the GCS is switched off in q3h and the
spare restores the route 83 s later:

![The gate relay is switched off in uavsim flight q3h and a spare restores the route](docs/report/figures/fig8_relay_break.png)

The design was chosen against our earlier one (separate searchers and relays, reactive avoidance) on the same seeds:

![The final design against our earlier one](docs/report/figures/fig16_design_comparison.png)

## What is in this submission

The organisers asked for the complete simulation environment in Docker, with the items below (Q&A of 29 October 2026).
Our code runs inside the organisers' own `uavsim` container; `scripts/run_uavsim.sh` puts it there.

| They asked for | Where it is |
|---|---|
| Source code and execution scripts | `cdawn/` (all autonomy, communication and backend code); `scripts/run_uavsim.sh` (one command in their container), `scripts/uavsim_flight.sh` (the steps inside it), `scripts/uavsim_console.sh` (control panel), `scripts/run.sh` (our Docker image) |
| UAV physics and simulation models | `uavsim` itself for flight (ArduPilot SITL in Gazebo); our rotor-power battery model `cdawn/models/energy.py` and detection model `cdawn/models/detection.py`; the twin's drone model `cdawn/twin/` |
| Communication models | `cdawn/comms/`: link model (path loss, bit errors, packet loss), ETX routing, link-layer retries, store-and-forward queues |
| Configuration and parameter files | `scenarios/params.yaml` (a copy of their `test/params.yaml`), `scenarios/uavsim_forest_1000.yaml` and `scenarios/forest_1km.yaml` (world and policy values), `scenarios/eval_profiles.yaml` (disturbance profiles) |
| Simulation logs and supporting files | `eval_results/uavsim_b100_28a8ae8_20261202/` and `eval_results/uavsim_q3h_20261202/` (events, checks, the exact inject file); the organisers' run archives and our mission logs are handed in beside this repository, with their SHA-256 in each folder's README |
| Docker | their `uavsim` container for the main path; our `Dockerfile` for the twin and the console |

The submitted code is the tag `stage2-submission`. Its flight code is commit `28a8ae8`; later commits change only
documents, evidence and the demo-video tools.

## Run it in the organisers' simulator

**Needs:** Ubuntu x86-64 with Docker, and the organisers' `meity_grand_challenge` checkout at `9619409` or later (the
1 km world with R_COMM 100 m). A GPU and a display are optional.

```bash
git clone https://github.com/PROSTLE/cdawn && cd cdawn && git checkout stage2-submission
scripts/run_uavsim.sh --their-repo <path>/meity_grand_challenge --detach
tail -f <path>/meity_grand_challenge/test/cdawn_runs/<name>/flight.log      # done when it prints ALL_DONE
```

The script finds or creates their container, copies this repository's committed code into their `test/` folder,
installs SciPy there, and runs `uavsim up`, our runner, `uavsim down` and our checks, with their `test/params.yaml`,
their `forest_rescue.yaml` and 24 drones. We ran it this way from fresh clones of both repositories on an Ubuntu
machine on 2 December, and every step ran, from creating their container to `uavsim down` and the checks
([docs/06](docs/06_VERIFICATION_CHECKLIST.md)). If it stops at `cannot write …`, your user is not uid 1000: run
`chmod -R a+rwX <their repo>` and run it again. `--dry-run` prints every command without running anything.

**How long:** the mission is about 47 minutes of simulated flight. Simulating it took 9 to 11 hours on our workstation
(24 cores, RTX A4000), since 24 rendered cameras run at about a tenth of real time.

**What you get,** in `<their repo>/test/cdawn_runs/<name>/`:

| File | What it is |
|---|---|
| `ARCHIVE`, `ARCHIVE.sha256` | path and checksum of **their run archive** `uavsim/uavsim_runs/<team>_<UTC>.tar.gz`, unmodified |
| `<team>_<UTC>_mission_log/` | **our mission log** in their JSON Lines format (`mission`, `report`, `comms`, `command` records with `sim_time`), the image behind each report, and a README |
| `runner/events.jsonl` | everything every drone and the GCS knew and did |
| `checks/` | closest pair, longest sortie, landings, their `uavsim review` map |
| `flight.log` | the whole run's output, ending with a summary and `ALL_DONE` |

Full guide, every option and troubleshooting: [docs/RUN_IN_UAVSIM.md](docs/RUN_IN_UAVSIM.md).

## Change the conditions

| To change | Do |
|---|---|
| R_SAFE, R_COMM, T_MAX_BATTERY | edit `<their repo>/test/params.yaml`, or pass `--params my_params.yaml` |
| the fleet | `--fleet 18` |
| the site layout | `--seed 42`, or `--seed random` for an unseen layout |
| disturbances on a timetable | `--inject my_inject.jsonl`, one command per line, e.g. `{"t": 900, "cmd": "fail_uav", "name": "ardupilot_iris_gimbal_11"}`; q3h's file is `eval_results/uavsim_q3h_20261202/inject_q3r_ab.jsonl` |
| disturbances by hand during the flight | the control panel below |

The control panel switches drones off, silences the GCS, adds bit errors or packet loss, marks emergency regions and
changes R_COMM, R_SAFE and T_MAX while the drones fly. Start it once `flight.log` shows `flight:`:

```bash
docker build -t cdawn .
scripts/uavsim_console.sh <path>/meity_grand_challenge/test/cdawn_runs/<name>       # then open http://localhost:8765
```

![The operator console in map view during q3h](docs/report/figures/fig3_console_map.jpg)

The console has no login: use it on a trusted network.

## Check a run

Each check reads the organisers' archive and works on any machine (no ROS 2 needed):

```bash
python3 tools/uavsim_bag_check.py <archive>.tar.gz --r-safe 20 --t-max-s 1200    # closest airborne pair, longest sortie, landings
python3 tools/uavsim_fence_check.py <archive>.tar.gz --manifest <run folder>/manifest.json   # every pose against the geofence
python3 tools/mission_log_check.py <run folder>/runner --manifest <run folder>/manifest.json   # our mission log against their LOGGING.md
```

Use the run's own R_SAFE and T_MAX (in seconds).

## Run our twin simulator and the console

The twin runs the same GCS, agent, planner and radio code with the aircraft and camera replaced by models fitted to
`uavsim` measurements. It simulates the 1 km mission in about 8 minutes on a laptop.

With Docker:

```bash
docker build -t cdawn .
scripts/run.sh console                                # console at http://localhost:8765
scripts/run.sh tests                                  # the test suite inside the container
scripts/run.sh batch --seeds 1 --profiles baseline    # a twin batch, results in ./out/
```

Without Docker (Python 3.13):

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m cdawn.server        # console at http://127.0.0.1:8765
python -m pytest -q           # 817 tests, including the no-hardcoding and ground-truth audits
```

## Reproduce the report

One twin flight of the report's Table 10.1 (undisturbed, seed 1), from the repository root. The report's twin flights
run to 3500 s of simulated time so that every drone has landed (the repository default is 2400 s), so set that first.
Seeds repeat exactly: this flight reproduces all 38 metrics of its record in
`eval_results/climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_baseline_r100_s1.json`.

```bash
sed -i.bak 's/duration_s: 2400/duration_s: 3500/' scenarios/forest_1km.yaml
python eval_results/final_rerun_747332d_20261201/harness/h1km/fly15.py . conveyor 100 1 baseline out/twin
```

The profile can be any of `baseline`, `fail1`, `fail2`, `fail3`, `gcs_outage`, `ber_1e-4`, `loss_20`, `emergency` and
`combined` (defined in `scenarios/eval_profiles.yaml`), the seed 1 to 10, and R_COMM any value.

| Report result | Records and harness |
|---|---|
| Tables 7.1, 10.1 and A.1 (twin, 80 flights) | `eval_results/climbout_fix_20261201/gate34_747332d/` |
| Packet loss, evaluator settings (Table A.2) | `eval_results/final_rerun_747332d_20261201/` |
| Bit-error severity | `eval_results/severity_r100_747332d_20261202/` |
| `uavsim` flights b100 and q3h | `eval_results/uavsim_b100_28a8ae8_20261202/`, `eval_results/uavsim_q3h_20261202/` |
| Earlier `uavsim` flights | `eval_results/uavsim_*/`, each with a README |

The report's data figures and main tables are generated from these records:

```bash
python3 docs/report/flight_metrics.py      # needs the organisers' run archives in ../uavsim_runs/
python3 docs/report/make_assets.py
python3 docs/report/report_figures.py
```

## Repository layout

```
cdawn/config     the only code that reads the world (manifest, params.yaml, scenario)
cdawn/autonomy   the line, clock rotation, outer search, bridges, safety filter, per-drone agent, ground station
cdawn/comms      link model, ETX routing, retries, store-and-forward
cdawn/backends   the adapter to the organisers' simulator (ArduPilot over MAVLink, ROS 2 cameras)
cdawn/twin       our simulator; the only place ground truth lives
cdawn/models     battery (rotor power) and detection models
cdawn/eval       metrics from logs, batch runner, mission log writer
cdawn/server     console backend;  web/  the console page
scenarios/       worlds, evaluator parameters, disturbance profiles
scripts/         run scripts;  tools/  checks and analysis;  tests/  unit tests and audits
eval_results/    logged evidence, one folder per batch or flight, most with a README
docs/            report source, run guide, design and decision records
```

The design is described in [docs/01_SOLUTION.md](docs/01_SOLUTION.md), how every metric is computed in
[docs/02_GOALS_AND_METRICS.md](docs/02_GOALS_AND_METRICS.md), and every design decision in
[docs/07_UPDATE_LOG.md](docs/07_UPDATE_LOG.md).

**Fair play.** The autonomy sees only each drone's own camera and telemetry, the radio and the organisers' manifest.
Nothing under `cdawn/autonomy`, `cdawn/comms` or `cdawn/backends` can import the twin or read ground truth, the
autopilot's return-to-launch is never used, and tests enforce both.

## Team and licence

Team Hackatoons: Harshit Aryan, Aryan Kalra, Param Vansh Singh, Aashman Biyani.

All rights reserved, with permission for the organisers, mentors and jury of the PUSHPAK Grand Challenge 2026 to run
and evaluate this code; third-party parts keep their own licences. See [LICENSE](LICENSE).
