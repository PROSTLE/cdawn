# Hackatoons (project C-DAWN) — operating manual for Claude

You are working on Team Hackatoons' entry (project name C-DAWN, code package `cdawn`) for **PUSHPAK Grand Challenge 2026, GC-1 "UAV-X: Resilient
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
Judge a gain by what the organisers said they score (`docs/03`: S24, S30, S36, S48; S63 gives no formulas), not by our own `cdawn/eval/metrics.py`.

## 2. The session loop

1. **Orient.** Read `docs/STATUS.md` (above). It names the open brief for each machine. Open that
   brief in `docs/briefs/` and read what it lists under "Read first". `docs/05_PLAN.md` §2 has the
   order of the briefs and the calendar; `docs/00_STRATEGY.md` §8 has the decisions already taken
   and what would change them.
2. **Check before trusting.** STATUS and memory describe the past. Confirm with `git log -5`,
   `git status` and the files themselves before acting on them.
3. **Work one brief step at a time.** Smallest change that moves the step's gate. Stay inside the
   files the brief owns: another session may be working on the other machine at the same time.
4. **Verify.** Run the gate command the package gives. A step is done only when its gate passes
   and the evidence is on disk.
5. **Record, in the same commit as the change:**
   `docs/STATUS.md` (rewrite the lines that changed) · `docs/06` §D (one result row per check) ·
   `docs/07` (a `D#` row for any decision, a change-log row for the work) · `docs/03` (any new fact).
6. **Commit** (rules in §6). Then take the next step or hand off.

If the user asks for something that is not in the plan, do it, then say where it fits in the plan
or that it does not.

## 3. Rules that are never broken

1. **The organisers' world is the scored world.** 1000 m × 1000 m since 2026-11-23 (`S68`, `S69`; was 500 m), flat, RGB gimbal camera only, run
   from a Docker container on their machine and judged from logs with their scripts (`S1`, `S8`,
   `S29`, `S49`, `S59`). Their Gazebo + ArduPilot stack is the primary path; our twin, Dockerised,
   is the fallback (`S37`). A result in the twin is a claim about the twin until the same
   behaviour runs in `uavsim`.
   **How the two are used (07 D72).** The organisers' simulator is the main path: a behaviour is
   not done until it has flown there, and separation, flight time, take-off and landing are proven
   **only** there (the twin showed no breach where `uavsim` showed 9.3 m and an overlong flight).
   The twin is a filter, used only where a fix made in it carries over: code that is the same in
   both (swarm logic, roles, the radio model, reporting, failure handling) and statistics over
   many seeds. It never signs off a safety or timing result. No new work on the twin itself beyond
   the calibration of brief B02 Part 1. Fly in `uavsim` as soon as a behaviour survives the twin,
   half-finished if need be, not at the end; runs go detached on the university machine (§5).
   **Two simulators, one code base.** The names are fixed: **twin** (ours, `cdawn/twin`, runs on
   the Mac) and **`uavsim`** (the organisers': Gazebo + ArduCopter, on the simulator machine).
   Never write "the simulator" alone.

   | Carries over from the twin (same code in both) | Does not carry over (measured in `uavsim` only) |
   |---|---|
   | swarm logic and roles; the clock schedule | how closely ArduCopter follows the schedule |
   | the radio model and relaying | separation between drones |
   | reporting; failure handling | take-off, landing and flight times |

   Write the simulator's name beside every number: in docs, briefs, the report and messages.
2. **Fair play** (`S17`). Autonomy code sees only its own camera, its own telemetry, the radio and
   the manifest. Nothing under `cdawn/autonomy`, `cdawn/comms` or `cdawn/backends` imports
   `cdawn.twin` or reads ground truth. Never issue RTL (`S6`).
   **Whose rule is which.** The organisers require (S17, S6, graded V): own camera, own telemetry and
   the manifest only; no Gazebo world, scene or pose data, no `ground_truth.json`, no run logs during
   a run, no world SDF; no change to the world, placement or logging; no RTL. Breaking these risks
   disqualification. **The radio as the only link between drones and the GCS is the team's rule**:
   the organisers do not state it, but our communication-resilience results (25 %) are measured
   through our radio model, so a value that reaches a drone outside it makes them dishonest. Keep
   it; when code breaks it, say so and fix it rather than treating it as cheating.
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
7. **Scope is frozen** on the items in `docs/00_STRATEGY.md` §6 (hill terrain,
   thermal/LiDAR sensing, console cosmetics; the 1 km world left the list on 2026-11-24, `C13`). Do not extend them. Bug fixes only.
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
python -m cdawn.eval.batch --scenario uavsim_forest_1000 --seeds 1-5 \
       --profiles baseline,fail1,fail3,ber_1e-4,combined --rcomm 50,100 \
       --out eval_results/<package>_<yyyymmdd>          # evidence batch (about 2–4 min per run)
python tools/compare_batches.py before=<before>/runs.jsonl after=<after>/runs.jsonl --by-world
python tools/sortie_duration.py <log dir>             # longest continuous flight per drone
```

```bash
python tools/uavsim_bag_check.py <archive.tar.gz> --r-safe 20 --t-max-s 1200   # a uavsim run, judged
                                          # from its pose log on any machine (no ROS 2 needed)
```

**On the development Mac there is no bare `python`.** Activate the project's virtualenv first:
`source .venv/bin/activate` (Python 3.13, packages from `requirements.txt`). Batches take minutes
to hours: run them in the background and keep working.

**Machines.** The twin, tests, batches and console run anywhere (macOS arm64 is fine). The
organisers' stack needs **Ubuntu 22.04 on x86-64 with Docker** and ideally an NVIDIA GPU
(`docs/10_UAVSIM_BACKEND.md` §2). If you are on a machine that cannot run it, say so and work on
a twin-side brief instead; never mark a `uavsim` gate as passed from a machine that cannot run it.

The team's simulator machine is a shared university workstation: reachable only from the campus
network, Docker only (install nothing on the host). Start
every run there detached inside the container so a dropped connection cannot kill it. Its address,
login and the university's name never go into this repository. Run archives are copied to
`../uavsim_runs/` on the Mac, outside the repository. The organisers' documents are in
`../organiser_docs/`, also outside it.

## 6. Git

- **Commit often**: after every step that passes its check, not at the end of the session.
- **One line**, written the way a person would write it, with a type prefix:
  `feat:` `fix:` `docs:` `test:` `refactor:` `perf:` `chore:`.
  Example: `fix: cap every sortie at T_MAX_BATTERY so no drone flies past the battery limit`.
- **No mention of Claude or AI** in commit messages, and no `Co-Authored-By` line.
- Never commit a failing test suite. Never commit `runs/` or scratch output.
- Push your own branch after every commit that passes its checks; no need to ask (the user, 2026-11-21).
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
| `docs/briefs/B##_*.md` | one hand-off from reviewer to worker: the task, its gates, the worker's result, the review. `R##_*.md`: a review that covers more than one brief | a hand-off starts, ends or is reviewed |

IDs (`S#`, `C#`, `D#`, `W#`, `P#`, `U#`, `I#`, `R#`) are permanent. Code comments cite them. Never
renumber or reuse one; retire it with a note.

## 8. Two roles: worker and reviewer

From 2026-11-17 13:00 IST every session on this project is the same model (07 D65). The two roles
stay, because a **fresh context** catches what the session that wrote the code cannot see. Know
which one you are from the request.

- **Worker** (asked to "do brief B##" or a step of it): do exactly that brief, in its order, to
  its gates, inside the files it owns. Commit per step. Do not start work the brief excludes.
  Finish by writing the `## Result` section the brief asks for and setting its Status line to
  **done, awaiting review**. Mark plan steps ◐, never ☑. Then stop.
  **Within a brief there is no review between steps** (07 D102): ideate, decide and go on as the
  brief allows, keep its Progress note current, push after every step, and fly the brief's check
  set after each one. The review comes when the brief's steps are done.
  **If you think a gate, a rule or the brief's design is wrong**, or that two gates cannot both be
  met, say so with the evidence: restate the gate and go on where the brief lets you (07 D102),
  otherwise stop and write it in the Result. Hard constraints (§3.6) are never restated. That is
  not weakening a gate; trying fix after fix for a gate you no longer believe in is the failure
  (07 D90).
- **Reviewer** (asked to review, or starting a session after a brief was finished): use the
  `cdawn-review` skill. Check the result against the brief and §3 by **re-running the gates and
  reading the diff**, not by trusting the report; recompute at least one table from the raw
  `runs.jsonl` or pose log yourself. Findings go in the brief under `## Review` with a verdict:
  **accepted**, **accepted with follow-ups** (each assigned to a brief), or **rejected** (what
  must change). Only the reviewer marks a plan step ☑ in `docs/05_PLAN.md`. The reviewer may make
  small, important fixes directly and must say so. A session never reviews its own work.
  **A gate you add or change** (07 D90) is stated on the quantity that is scored or constrained
  (metres, seconds, counts in a log), not on an internal stand-in for it; is checked against the
  brief's other gates for contradiction; and does not prescribe the mechanism. If you prescribe a
  design with it, say whether that design has been run. Ask of every finding: is the gate wrong,
  or the work?

Briefs B02–B07 were written on 2026-11-16 and cover the work to the hand-in (`docs/05_PLAN.md`
§2). **A brief nobody has started is a sketch** (07 D91): before handing it to a worker, the
reviewer rewrites it against what the briefs before it actually delivered. **A brief holds its
current task only**: when a review changes the task, the reviewer moves the finished sessions,
word for word, to a `B##_history_*.md` file beside it and leaves a short brief a new session can
read in one go. If something new needs a brief, the reviewer writes it: why, required behaviour, where,
gates, rules, report format. Number them on from `B08`; never reuse a number. A brief that changes
how drones fly says which `uavsim` flight will show it (one flight can cover several changes), and
its Result table has separate twin and `uavsim` columns.

**When the brief does not say** (there is no one above you to ask about design):
1. Look in `docs/00_STRATEGY.md` §8. If the choice is there, use its default.
2. Otherwise take the option that cannot break a hard constraint (§3 rule 6); between two such
   options take the simpler one; write a `D#` row in `docs/07` saying what you chose and why.
3. If a gate fails twice, stop and use `cdawn-ideate`; if a kill criterion is met, apply its
   fallback without debate. A brief may let the worker do that ideation pass itself and go on,
   inside limits the brief states (what may be decided alone, how many attempts, when to stop).
4. Ask the **user** only for what only they can give: organiser mail, the report template, access
   to the simulator machine, a decision to cut scope, the act of submitting.

Review [R01](docs/briefs/R01_review_20261116.md) is the last one written by the earlier reviewing
model; its reasoning for the current design is in `docs/00_STRATEGY.md` §4 and `docs/07` D58–D67.

## 9. Keeping the docs useful

- One fact, one place. Link to it; do not copy it.
- `docs/STATUS.md` stays under 80 lines. History belongs in 06 and 07.
- Write for a reader with no memory of this session: full names, units, file paths, dates as
  `YYYY-MM-DD`.
- Mark every statement about the system as **built** (test or logged run exists), **planned**
  (package id) or **estimate**.
- When code and a doc disagree, the code is what runs. Fix the doc in the same commit and note it
  in 07.
