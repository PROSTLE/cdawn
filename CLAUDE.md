# C-DAWN — operating manual for Claude

You are working on Team C-DAWN's entry for **PUSHPAK Grand Challenge 2026, GC-1 "UAV-X: Resilient
BVLOS Swarm"**, Stage 2. The goal is to **win**: finish in the top 10 on 02 Dec 2026, then in the
top 5 at the finale (16–18 Dec, IIT Bombay). Everything you do is judged against that.

This file is loaded in every session. It tells you how to work here. The live state of the project
is imported below; read it before doing anything.

@docs/STATUS.md

## 1. How the entry is scored

| Criterion | Weight |
|---|---|
| Mission completion | 25 % |
| Communication resilience | 25 % |
| Autonomous relay and role management | 20 % |
| Fault recovery and swarm reconfiguration | 15 % |
| Safety and collision avoidance | 10 % |
| Innovation and technical merit | 5 % |

Source: ledger `S48`. Rank every choice by weight × expected gain ÷ days. Innovation is 5 %: do not
trade a scored metric for a clever feature.

## 2. The session loop

1. **Orient.** Read `docs/STATUS.md` (above). Open `docs/05_PLAN.md` and find the package it names
   under "Now". Read only the docs that package lists.
2. **Check before trusting.** STATUS and memory describe the past. Confirm with `git log -5`,
   `git status` and the files themselves before acting on them.
3. **Work one package step at a time.** Smallest change that moves the package's gate.
4. **Verify.** Run the gate command the package gives. A step is done only when its gate passes
   and the evidence is on disk.
5. **Record, in the same commit as the change:**
   `docs/STATUS.md` (rewrite the lines that changed) · `docs/06` §D (one result row per check) ·
   `docs/07` (a `D#` row for any decision, a change-log row for the work) · `docs/03` (any new fact).
6. **Commit** (rules in §6). Then take the next step or hand off.

If the user asks for something that is not in the plan, do it, then say where it fits in the plan
or that it does not.

## 3. Rules that are never broken

1. **The organisers' world is the scored world.** 500 m × 500 m, flat, RGB gimbal camera only, run
   from a Docker container on their machine and judged from logs with their scripts (`S1`, `S8`,
   `S29`, `S49`, `S59`). Their Gazebo + ArduPilot stack is the primary path; our twin, Dockerised,
   is the fallback (`S37`). A result in the twin is a claim about the twin until the same
   behaviour runs in `uavsim`.
2. **Fair play** (`S17`). Autonomy code sees only its own camera, its own telemetry, the radio and
   the manifest. Nothing under `cdawn/autonomy`, `cdawn/comms` or `cdawn/backends` imports
   `cdawn.twin` or reads ground truth. Never issue RTL (`S6`).
3. **No hardcoding** (`docs/04`). Every world, fleet or evaluator value comes from the manifest,
   `params.yaml` or the scenario file. The evaluators change `R_SAFE`, `R_COMM`, `T_MAX_BATTERY`
   and the fleet.
4. **No invented facts.** A fact about the competition goes in `docs/03` with a source someone else
   can open, or it is not a fact. Grade it V, A or O.
5. **No invented results.** Every number in a doc, the report or a message to the user comes from a
   logged run with a path. Estimates are labelled "estimate" and never mixed into result tables.
   A target that is missed is written down as missed.
6. **Hard constraints are zero-tolerance:** collisions, separation below `R_SAFE`, geofence exits,
   flat batteries, any sortie longer than `T_MAX_BATTERY`. A change that raises any of these is
   rejected whatever else it improves.
7. **Scope is frozen** on the items in `docs/00_STRATEGY.md` §6 (1 km world, hill terrain,
   thermal/LiDAR sensing, console cosmetics). Do not extend them. Bug fixes only.
8. **Never edit** the organisers' repos, their world, site placement or logging code (`S17`).
9. **The repo is public.** Never commit secrets, API keys, personal e-mail addresses, or the
   organisers' PDFs and e-mails.
10. **Do not delete evidence.** `eval_results/`, `docs/06` §D and `docs/07` are append-only. Correct
    a wrong entry with a new row that names the old one.

## 4. When to stop building and review or ideate

**Review** (use the `cdawn-review` skill) when:
- a package's gate passes and before it is marked done;
- any batch result is about to be written into a doc;
- organisers send anything, or `tools/check_upstream.py` reports drift;
- at each calendar checkpoint in `docs/05_PLAN.md` §2.

**Ideate** (use the `cdawn-ideate` skill) when:
- a gate has failed twice with different fixes;
- a metric under a criterion worth 15 % or more is still below its target after its package;
- an organiser answer or rule change invalidates a package;
- the user asks "what else" or "how do we win".

The project skills `cdawn-next`, `cdawn-review`, `cdawn-ideate` and `cdawn-handoff` live in
`.claude/skills/`; if they are not loaded, read the `SKILL.md` and follow it.

Ideas go to `docs/08_BACKLOG.md` first. Nothing is built until it is a package in `docs/05_PLAN.md`
with a gate and a kill criterion.

**Ask the user** (do not guess) when a choice needs an organiser answer, costs more than a day and
is not in the plan, removes a feature, or needs a machine you do not have.

## 5. Commands

```bash
python -m pytest -q                       # unit tests + hardcode and fair-play audits (about 45 s)
python tools/verify_all.py                # tests, audits, ledger citations, upstream drift
python tools/check_upstream.py            # organiser repos against the facts pinned in docs/03
python -m cdawn.server                    # console at http://127.0.0.1:8765
python -m cdawn.eval.batch --scenario uavsim_forest_500 --seeds 1-5 \
       --profiles baseline,fail1,fail3,ber_1e-4,combined --rcomm 50,100 \
       --out eval_results/<package>_<yyyymmdd>          # evidence batch (about 2–4 min per run)
python tools/compare_batches.py <before>/runs.jsonl <after>/runs.jsonl --by-world
python tools/sortie_duration.py <log dir>             # longest continuous flight per drone
```

Python 3.11+ with the packages in `requirements.txt`. Batches take minutes to hours: run them in
the background and keep working.

**Machines.** The twin, tests, batches and console run anywhere (macOS arm64 is fine). The
organisers' stack needs **Ubuntu 22.04 on x86-64 with Docker** and ideally an NVIDIA GPU
(`docs/10_UAVSIM_BACKEND.md` §2). If you are on a machine that cannot run it, say so and work on
a twin-side package instead; never mark a `uavsim` gate as passed from a machine that cannot run it.

## 6. Git

- **Commit often**: after every step that passes its check, not at the end of the session.
- **One line**, written the way a person would write it, with a type prefix:
  `feat:` `fix:` `docs:` `test:` `refactor:` `perf:` `chore:`.
  Example: `fix: cap every sortie at T_MAX_BATTERY so no drone flies past the battery limit`.
- **No mention of Claude or AI** in commit messages, and no `Co-Authored-By` line.
- Never commit a failing test suite. Never commit `runs/` or scratch output.
- Push only when the user says so.
- The organisers' documents (PDFs, e-mails) are not in the repo; if a task needs their exact
  wording and `docs/03` does not have it, ask the user for the file.

## 7. Where things live

| File | It is the single source for | Update it when |
|---|---|---|
| `docs/STATUS.md` | where we are now, what is next, what is blocked | every session, in place |
| `docs/00_STRATEGY.md` | how we win: score map, design bets, what we stopped doing, decision branches | a bet is confirmed or killed |
| `docs/01_SOLUTION.md` | the design: modules, models, what is built and what is planned | the design changes |
| `docs/02_GOALS_AND_METRICS.md` | targets and how every metric is computed | a target or metric changes (log why in 07) |
| `docs/03_SOURCE_OF_TRUTH.md` | facts about the competition and the outside world (`S#`), conflicts (`C#`) | before typing any number or rule |
| `docs/04_NO_HARDCODE_CONTRACT.md` | where every value may come from | before adding a constant |
| `docs/05_PLAN.md` | work packages (`W#`), order, gates, kill criteria, calendar | a package starts, ends or changes |
| `docs/06_VERIFICATION_CHECKLIST.md` | checks and the dated results log | every check run |
| `docs/07_UPDATE_LOG.md` | decisions (`D#`) and the change log | every decision and every work session |
| `docs/08_BACKLOG.md` | ideas not in the plan (`P#`, `U#`, `I#`), sources (`R#`), frozen baseline numbers | a new idea, a promotion, a kill |
| `docs/09_REPORT_AND_HANDIN.md` | what is submitted, the report outline, claim → evidence map | evidence lands or the template changes |
| `docs/10_UAVSIM_BACKEND.md` | the spec for running in the organisers' simulator | the backend or their interface changes |
| `docs/11_CONTROL_PANEL.md` | what the evaluators' control panel must have; what exists and what to add | the panel changes |
| `docs/briefs/B##_*.md` | one hand-off from reviewer to worker: the task, its gates, the worker's result, the review | a hand-off starts, ends or is reviewed |

IDs (`S#`, `C#`, `D#`, `W#`, `P#`, `U#`, `I#`, `R#`) are permanent. Code comments cite them. Never
renumber or reuse one; retire it with a note.

## 8. Two roles: worker and reviewer

The team runs this project with two kinds of session. Know which one you are from the request.

- **Worker** (asked to "do brief B##" or a plan step): do exactly that brief in `docs/briefs/`,
  in its order, to its gates. Commit per step. Do not start work the brief excludes. Finish by
  writing the `## Result` section the brief asks for and setting its Status line. Then stop.
- **Reviewer** (asked to review, plan, or write a brief): check the worker's result against the
  brief and the rules in §3 by re-running the gates and reading the diff, not by trusting the
  report. Findings go in the brief under `## Review` with a verdict: **accepted**, **accepted
  with follow-ups** (listed), or **rejected** (what must change). Only the reviewer marks a plan
  step ☑ in `docs/05_PLAN.md` and writes the next brief. The reviewer may make small, important
  fixes directly and must say so in the review.

A brief is one hand-off: why, required behaviour, where, gates, rules, report format. Number them
`B01`, `B02`, … and never reuse a number.

## 9. Keeping the docs useful

- One fact, one place. Link to it; do not copy it.
- `docs/STATUS.md` stays under 80 lines. History belongs in 06 and 07.
- Write for a reader with no memory of this session: full names, units, file paths, dates as
  `YYYY-MM-DD`.
- Mark every statement about the system as **built** (test or logged run exists), **planned**
  (package id) or **estimate**.
- When code and a doc disagree, the code is what runs. Fix the doc in the same commit and note it
  in 07.
