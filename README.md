# C-DAWN Stage 2 — Resilient BVLOS Search-and-Rescue Swarm

PUSHPAK Grand Challenge 2026 · GC-1 UAV-X · Stage 2 (report due **02 Dec 2026**).

This repository is built **docs-first**. Before changing code, read the plan; after changing
code, update the checker and the log. Every number and rule in the code must trace back to an
entry in the source-of-truth ledger.

| # | File | What it is for | When to open it |
|---|---|---|---|
| 01 | [docs/01_SOLUTION.md](docs/01_SOLUTION.md) | What we are building and why: architecture, the models we compose, what is novel | Before designing anything |
| 02 | [docs/02_GOALS_AND_METRICS.md](docs/02_GOALS_AND_METRICS.md) | Goals, non-goals, every scored metric and how we compute it | Before claiming something "works" |
| 03 | [docs/03_SOURCE_OF_TRUTH.md](docs/03_SOURCE_OF_TRUTH.md) | Verified facts with citations, known conflicts, anti-hallucination rules | Before typing any number or rule |
| 04 | [docs/04_NO_HARDCODE_CONTRACT.md](docs/04_NO_HARDCODE_CONTRACT.md) | Where every value comes from, what the audit rejects | Before adding a constant |
| 05 | [docs/05_BUILD_PHASES.md](docs/05_BUILD_PHASES.md) | Phases, tasks, gates, status | At the start and end of each work session |
| 06 | [docs/06_VERIFICATION_CHECKLIST.md](docs/06_VERIFICATION_CHECKLIST.md) | The checker: commands, expected results, pass/fail per gate | Before marking a task done |
| 07 | [docs/07_UPDATE_LOG.md](docs/07_UPDATE_LOG.md) | Organiser-update watch list, decisions, change log | Whenever organisers mail, or we change direction |
| 08 | [docs/08_ROADMAP.md](docs/08_ROADMAP.md) | What is left, proposals to make the model more accurate and the console better, with sources | When choosing what to build next |

Rule of thumb: **if it is not in 03, it is not a fact; if it is not in 04, it is not allowed to be
a constant; if it is not ticked in 06, it is not done.**

## Run it

Requirements: Python 3.11+ with `numpy scipy pyyaml fastapi uvicorn websockets pytest` (no internet
needed at run time; three.js is vendored in `web/vendor`).

```bash
python -m cdawn.server                    # operator console at http://127.0.0.1:8765
python -m pytest -q                       # all unit tests + hardcode and fair-play audits
python tools/verify_all.py                # the checker: tests, audits, ledger citations, upstream drift
python tools/check_upstream.py            # organiser repos vs the facts pinned in docs/03
python tools/verify_missions.py 1,2,3 1,2 eval_results/<stamp>/runs.jsonl 100   # full missions, both worlds (06 §D)
python -m cdawn.eval.batch --scenario uavsim_forest_500 --seeds 1-4 \
       --profiles baseline,fail1,fail3,ber_1e-4,combined --rcomm 50,100      # template §10 numbers
python -m cdawn.eval.tune --scenario uavsim_forest_500                       # CEM policy tuning (M10)
```

Evaluator parameters are read from `$CDAWN_PARAMS`, else `scenarios/params.yaml` (a copy of the
organisers' `test/params.yaml`, S22). Worlds: `scenarios/forest_1km.yaml` (default) and
`scenarios/uavsim_forest_500.yaml` (mirror of the organisers' scored world).

## Layout

```
cdawn/config     the only code that reads the world (manifest, params.yaml, scenario, geometry)
cdawn/twin       digital twin: terrain, varied-height forest, canopy optics, sites, sensors, physics — the only truth
cdawn/models     shared physics: rotor power (Zeng et al. 2019), detection likelihoods
cdawn/comms      link model (BER, PER), ETX routing, ARQ, store-and-forward
cdawn/autonomy   belief (PHD + births), market tasking with deadline tether, relay spine, energy, safety, agent, GCS
cdawn/eval       log-only metrics, batch runner, CEM tuner
cdawn/server     console backend (FastAPI + WebSocket);  web/  the Three.js console (web/scene: terrain, forest, aircraft)
tests/           71 tests incl. audits;  tools/  update checker, verify_all, verify_missions
```
