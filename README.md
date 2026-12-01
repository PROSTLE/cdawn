# C-DAWN · Team Hackatoons

PUSHPAK Grand Challenge 2026 · GC-1 "UAV-X: Resilient BVLOS Swarm Challenge" · Stage 2 submission

A swarm of 24 quadcopters searches a 1 km × 1 km forest for sites that appear over 30 minutes and reports each find,
with its image, over a multi-hop radio network (100 m range). One line of drones searches and relays at the same time,
turning about the ground station like a clock hand. Fresh drones enter at its base, each steps outward on a shared
clock, and the one longest in the air flies home. Spare drones search the rest and replace lost ones.

## For evaluators

| You want to | Go to |
|---|---|
| Read the report | `docs/report/STAGE2_REPORT.md` is its source; the PDF is submitted beside this repository |
| **Run it in `uavsim`** | [docs/RUN_IN_UAVSIM.md](docs/RUN_IN_UAVSIM.md), or the command below |
| Open the control panel (switch off drones, bit errors, live parameters) | `scripts/uavsim_console.sh <run folder>` |
| See the evidence behind a number | `eval_results/`, mapped in the report's §13 |
| Know what is done and what is open | [docs/STATUS.md](docs/STATUS.md) |

## Run it in the organisers' simulator

On Ubuntu x86-64 with Docker and the organisers' `meity_grand_challenge` checkout (`9619409` or later). Nothing here
depends on our machine; a GPU and a display are optional.

```bash
scripts/run_uavsim.sh --their-repo <path>/meity_grand_challenge --detach
```

It uses their container, their `test/params.yaml` (R_SAFE, R_COMM, T_MAX_BATTERY), their `forest_rescue.yaml` and 24
drones, then runs `uavsim up`, our runner, `uavsim down` and our checks. It prints where their run archive and our
mission log are. The mission lasts about 47 minutes of flight; computing it took 9 to 11 hours on our machine. `--seed`,
`--fleet`, `--params`, `--inject` and `--panel-port` change the run; `--dry-run` prints every command. Each step was
flown by hand; the single command has so far been run only as a dry run and against a stand-in simulator.

## Run our own simulator (the twin) and the console

The twin runs the same autonomy code and simulates a mission in minutes on a laptop.

```bash
docker build --build-arg CDAWN_CODE_VERSION=$(git describe --always --dirty) -t cdawn .
scripts/run.sh console                               # console at http://localhost:8765
scripts/run.sh tests                                 # the test suite inside the container
scripts/run.sh batch --seeds 1 --profiles baseline   # results in ./out/
```

Without Docker, with Python 3.13:

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m cdawn.server          # console at http://127.0.0.1:8765
python -m pytest -q             # tests, including the no-hardcoding and fair-play audits
```

Evaluator parameters are read from `$CDAWN_PARAMS`, else `scenarios/params.yaml` (a copy of the organisers'
`test/params.yaml`). The console has no login: use it on a trusted network.

## Layout

```
cdawn/config     the only code that reads the world (manifest, params.yaml, scenario, geometry)
cdawn/autonomy   the line, clock rotation, outer search, relays, safety, per-drone agent, ground station
cdawn/comms      link model (bit errors, packet loss), ETX routing, retries, store-and-forward
cdawn/backends   the adapter to the organisers' simulator (ArduPilot over MAVLink, ROS 2 cameras)
cdawn/twin       our simulator; the only place ground truth lives
cdawn/models     shared physics: rotor power, detection
cdawn/eval       metrics computed from logs, batch runner, mission log
cdawn/server     console backend;  web/  the console page
scenarios/       worlds, evaluator parameters, disturbance profiles
scripts/         run scripts;  tools/  checks and analysis;  tests/  unit tests and audits
eval_results/    logged evidence, one folder per batch or flight, most with a README
docs/            report, run guide, design and decision records
```

The design is in [docs/01_SOLUTION.md](docs/01_SOLUTION.md), how every metric is computed in
[docs/02_GOALS_AND_METRICS.md](docs/02_GOALS_AND_METRICS.md), the competition facts with their sources in
[docs/03_SOURCE_OF_TRUTH.md](docs/03_SOURCE_OF_TRUTH.md) and every decision in
[docs/07_UPDATE_LOG.md](docs/07_UPDATE_LOG.md). [CLAUDE.md](CLAUDE.md) is the working manual for AI-assisted sessions.
