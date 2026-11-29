# Team Hackatoons · C-DAWN Stage 2 — Resilient BVLOS Search-and-Rescue Swarm

PUSHPAK Grand Challenge 2026 · GC-1 UAV-X · Stage 2 (submission due **02 Dec 2026**).

A swarm of quadcopters searches a 1000 m forest for sites that appear over 30 minutes, reports each
find to a ground station within 10 seconds over a multi-hop radio network with a 50–100 m range,
rotates through 20-minute batteries, and keeps working when drones or links fail.

**Where the project stands today: [docs/STATUS.md](docs/STATUS.md).**
**What to do next: [docs/05_PLAN.md](docs/05_PLAN.md).**
Working with Claude Code: [CLAUDE.md](CLAUDE.md) is loaded automatically and explains the workflow.

## Documents

| # | File | What it is for | When to open it |
|---|---|---|---|
| — | [docs/STATUS.md](docs/STATUS.md) | Where we are, what is next, what is blocked | Start of every session |
| 00 | [docs/00_STRATEGY.md](docs/00_STRATEGY.md) | How we win: score map, bets, decision branches, what is frozen | Before changing direction |
| 01 | [docs/01_SOLUTION.md](docs/01_SOLUTION.md) | The design: models, modules, built against planned | Before designing anything |
| 02 | [docs/02_GOALS_AND_METRICS.md](docs/02_GOALS_AND_METRICS.md) | Every metric and how it is computed | Before claiming something "works" |
| 03 | [docs/03_SOURCE_OF_TRUTH.md](docs/03_SOURCE_OF_TRUTH.md) | Verified facts with sources, conflicts, anti-hallucination rules | Before typing any number or rule |
| 04 | [docs/04_NO_HARDCODE_CONTRACT.md](docs/04_NO_HARDCODE_CONTRACT.md) | Where every value comes from, what the audit rejects | Before adding a constant |
| 05 | [docs/05_PLAN.md](docs/05_PLAN.md) | Work packages, gates, kill criteria, calendar | Start and end of each work session |
| 06 | [docs/06_VERIFICATION_CHECKLIST.md](docs/06_VERIFICATION_CHECKLIST.md) | Checks, expected results, dated results log | Before marking a step done |
| 07 | [docs/07_UPDATE_LOG.md](docs/07_UPDATE_LOG.md) | Organiser watch list, decisions, change log | Whenever organisers mail, or we decide something |
| 08 | [docs/08_BACKLOG.md](docs/08_BACKLOG.md) | Ideas that are not in the plan, with sources; frozen baseline numbers | When a gate fails or someone asks "what else" |
| 09 | [docs/09_REPORT_AND_HANDIN.md](docs/09_REPORT_AND_HANDIN.md) | What is submitted, report outline, video shot list, checklist | When writing the report |
| 10 | [docs/10_UAVSIM_BACKEND.md](docs/10_UAVSIM_BACKEND.md) | Running in the organisers' Gazebo + ArduPilot simulator | Before touching `cdawn/backends` |
| 11 | [docs/11_CONTROL_PANEL.md](docs/11_CONTROL_PANEL.md) | What the evaluators' control panel must have | Before touching `web/` |

Rule of thumb: **if it is not in 03, it is not a fact; if it is not in 04, it may not be a
constant; if it is not logged in 06, it is not done; if it is not in 05, it is not being built.**

## Run it

Python 3.11+ and `pip install -r requirements.txt` (pinned; direct dependencies in
`requirements.in`). No internet is needed at run time; three.js is vendored in `web/vendor`.

With Docker (the form the organisers run, `[S59]`; builds for linux/amd64 and linux/arm64):

```bash
docker build --build-arg CDAWN_CODE_VERSION=$(git describe --always --dirty) -t cdawn .
scripts/run.sh console                    # console at http://localhost:8765
scripts/run.sh tests                      # the test suite inside the container
scripts/run.sh batch --seeds 1 --profiles baseline   # results and logs in ./out/batch_<utc stamp>/
```

`scripts/run.sh` mounts `./out` (or `$CDAWN_OUT`) for results and, if `CDAWN_PARAMS` names an
evaluator `params.yaml` on the host, mounts it and uses it in place of `scenarios/params.yaml`.
For an x86-64 machine from an arm64 one: `docker buildx build --platform linux/amd64 -t cdawn --load .`

```bash
python -m cdawn.server                    # operator console at http://127.0.0.1:8765
python -m pytest -q                       # unit tests + hardcode and fair-play audits
python tools/verify_all.py                # tests, audits, ledger citations, upstream drift
python tools/check_upstream.py            # organiser repos vs the facts pinned in docs/03
python -m cdawn.eval.batch --scenario uavsim_forest_1000 --seeds 1-5 \
       --profiles baseline,fail1,fail3,ber_1e-4,combined --rcomm 50,100   # evidence batch
python tools/compare_batches.py <before>/runs.jsonl <after>/runs.jsonl --by-world
python tools/sortie_duration.py <log dir>            # longest flight per drone vs the battery limit
python tools/conveyor_estimate.py --fleet 24 --needs # what the conveyor line needs, from the analyser (not a result)
python -m cdawn.eval.tune --scenario uavsim_forest_500                    # CEM policy tuning (frozen)
```

Evaluator parameters are read from `$CDAWN_PARAMS`, else `scenarios/params.yaml` (a copy of the
organisers' `test/params.yaml`). Worlds: `scenarios/uavsim_forest_1000.yaml` (mirror of the
organisers' scored world since 2026-11-24, 03 S68 and S69), `scenarios/uavsim_forest_500.yaml` (their earlier world, for
regression) and `scenarios/forest_1km.yaml` (development world, frozen). In Docker the console listens on every interface
and has no login (the evaluators' panel): run it on a trusted network.

The Docker image above runs our own simulator (the twin): the fallback if the organisers' stack cannot run.

## Run it in the organisers' simulator

The scored runs fly in the organisers' `uavsim` (Gazebo + ArduPilot SITL + ROS 2, their Docker image
`theamanansari/meity-uav-challenge`, repository `meity_grand_challenge` at the 1 km world). On an Ubuntu x86-64 host
with Docker and their checkout:

```bash
scripts/run_uavsim.sh --their-repo ~/meity_grand_challenge --detach
```

With no other options this repeats our hand-in flight: their `test/params.yaml`, fleet 24, their
`forest_rescue.yaml` headless, `--duration 4200`. It copies our committed code into their checkout's `test/`,
installs our one extra package inside their container, runs `uavsim up`, our runner, `uavsim down` and our checks,
and prints where their run archive (`.tar.gz`, hand in unmodified) and our mission log are. A full 1 km flight at
fleet 24 takes about **10.5 wall hours** (measured). `--params`, `--fleet`, `--seed`, `--inject` and `--panel-port`
change the run; `--dry-run` prints every command; `scripts/uavsim_console.sh <run folder>` opens our control panel on
a running flight. Guide: [docs/RUN_IN_UAVSIM.md](docs/RUN_IN_UAVSIM.md). **The script has not yet been run on the
organisers' machine as one command** (written 2026-11-29; each step is one our `uavsim` flights ran by hand).

## Layout

```
cdawn/config     the only code that reads the world (manifest, params.yaml, scenario, geometry)
cdawn/twin       our simulator: terrain, forest, sites, sensors, physics; the only place truth lives
cdawn/models     shared physics: rotor power (Zeng et al. 2019), detection likelihoods
cdawn/comms      link model (BER, PER), ETX routing, ARQ, store-and-forward
cdawn/autonomy   belief with births, tasking, relays, energy, safety, per-drone agent, GCS planner
cdawn/eval       log-only metrics, batch runner, CEM tuner
cdawn/server     console backend (FastAPI + WebSocket);  web/  the Three.js console
scenarios/       worlds, evaluator parameters, disturbance profiles
tests/           unit tests incl. audits (`python -m pytest -q`);  tools/  checkers and analysis scripts
eval_results/    logged evidence (append-only)
```
