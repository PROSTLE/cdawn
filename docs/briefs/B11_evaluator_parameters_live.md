# B11 · Evaluator parameters at the start and mid-run (R_COMM, R_SAFE, T_MAX_BATTERY), twin

**Status:** merged onto `main` 2026-11-22 (07 D210, `eval_results/b11_merge_20261122/`), not reviewed; its D197/D198/D200/D201 are D206–D209 on `main`. Opened 2026-11-21. Written by the B06 console session from ten twin flights on `2d0062b`
(`eval_results/b11_params_20261121/results/`; the per-flight logs stayed on the team Mac, not in the repo).
**Branch:** work on `b11-params` (it holds this brief and the first results); never commit to `main`.
**Who runs it:** one Claude Code session on a separate laptop (not the team Mac, which is full of B05's batches).
**Deadline:** done and pushed by **Tue 2026-11-24 20:00 IST**. The autonomy freeze is Wed 2026-11-25.
**Mode: fully autonomous.** Do not stop to ask the user anything. At every choice, take the option the rules below
pick and write one line on why in the Progress section. The user has authorised pushing to branch `b11-params`.
**Push as you go, not only at the end:** commit and push to `b11-params` every time something is solved or finished:
Part 1's table, each fix that passes its gates, each round of Part 2.5, and every time Progress gains a finding. The
run may stop at any moment (laptop asleep, usage limit), so nothing should sit unpushed for long. If you are a new
session picking this up, read Progress first and carry on from the last pushed step.

## Read first
1. `CLAUDE.md` and `docs/STATUS.md` (CLAUDE.md loads STATUS on its own). Follow CLAUDE.md in full, except where this
   brief says otherwise (asking, pushing).
2. `docs/03_SOURCE_OF_TRUTH.md` rows S20, S22, S25, S26, S48, C2.
3. `docs/07_UPDATE_LOG.md` rows D111 (live changes give a new schedule), D117 and D182 (T_MAX drop: unwind and
   successor), D144 (fleet = analyser + 1 spare).
4. `cdawn/autonomy/conveyor.py`: `Schedule.with_change`, `Schedule.with_tmax`, `TurnKeeper.announce`;
   `cdawn/autonomy/formation.py`: `design`, `inputs_from_scenario`; `cdawn/autonomy/gcs.py` around
   `conveyor_change_announced`.
5. `eval_results/b11_params_20261121/`: `fly_param.py` (the driver), `summarise.py` (the table), `results/*.json` and
   `results/table.md` (the first ten flights), `START_HERE.md` (setup).

## Why
The organisers say they will change these values, at the start of a run and while it flies. From their Q&A of
2026-10-29 (organiser documents; the gist is in `docs/03` S22, S25, S26):
- Q8, battery: if endurance "changes from 20 minutes to 15 minutes, the algorithm should automatically adjust its
  mission planning". **Explicit: a mid-run T_MAX drop must work, and work well.**
- Q27, Q31, Q33: they "may modify communication model parameters"; the simulation must support "dynamic changes and
  disturbances during mission execution". R_COMM is a communication parameter: **likely changed mid-run.**
- Q34, Q35: parameters changed from the panel "dynamically during simulation", or from configuration files "for
  multiple simulation runs with different values". `params.yaml` itself says of R_SAFE, R_COMM and T_MAX_BATTERY: "we
  will modify these during evaluation". **Certain: any of the three set at the start of a run.** R_SAFE is never named
  as a mid-run change.

Scoring weight at stake: mission completion 25 %, communication resilience 25 %, relay and role management 20 %,
safety 10 % (zero-tolerance hard constraints).

## What the twin shows today (`2d0062b`, seed 1, `uavsim_forest_500`, conveyor, fleet as the console's New run)
Driver: `fly_param.py`. Mid-run changes at 300 s through `Simulation.set_param` (the panel's path). Full table:
`python summarise.py results`. The baseline is A1.

| Case | Start R_COMM/R_SAFE/T_MAX | Change | Sites found | Connectivity | Hard events | What happened |
|---|---|---|---|---|---|---|
| A1 baseline | 50/20/20 | – | 10/10 | 0.937 | 0 | flies normally, 37 launches |
| A6 | 50/20/**10** | – | – | – | – | **refused at the start**: "no conveyor line fits at R_COMM 50 m (apron)" |
| B1 | 50/20/20 | T_MAX → 15 at 300 s | **5**/10 | 0.959 | 0 | safe, but half the sites are missed |
| B2 | 50/20/20 | T_MAX → 10 at 300 s | **4**/10 | 0.612 | 0 | line comes down, **0 launches after the change** |
| B3 | 50/20/20 | R_SAFE → 15 at 300 s | 9/10 | 0.558 | 0 | new line starts only at **1814 s** (25 min after the change) |
| B5 | 50/20/20 | R_COMM → 100 at 300 s | 9/10 | 0.669 | 0 | new line starts only at **1816 s** |
| B6 | 50/20/20 | R_COMM → 30 at 300 s | 9/10 | **0.154** | 0 | no line fits at 30 m: launches stop, line winds down, never rebuilt |
| B7 | 100/20/20 | R_COMM → 50 at 300 s | 9/10 | **0.197** | 0 | the old line's hops were spaced for 100 m and break at once; new line only at **1867 s** |
| A2 | 50/**15**/20 | – | 10/10 | 0.966 | 0 | flies normally |
| A5 | **100**/20/20 | – | 10/10 | 0.978 | 0 | flies normally, fleet 19 |

Design-only checks on the same commit (no flight; `console_run` / `formation.design`):
- **T_MAX at the start, R_SAFE 20:** R_COMM 50 refuses 8 and 10 min, accepts 12 min and up. R_COMM 75 and 100 accept
  10 min and up; all refuse 8 min.
- **R_SAFE at the start, T_MAX 20:** R_COMM 50 accepts only up to 20 m (21 m already fails); 75 accepts up to 25 m;
  100 up to 30 m. **B05 is already working on this one** (see "Not yours").

Hard-constraint events were 0 in every flown case, and min separation never went below the R_SAFE in force. The
problem is the mission, not safety: the swarm stops searching or waits a whole sortie after a change.

## Not yours (B05 is on it; do not duplicate)
- R_SAFE above 20 m at R_COMM 50 (the start-of-run ceiling) and R_SAFE **raised** mid-run (`eval_results/
  b05_rsafe_20261121/` on B05's branch, `rsafe_rise.py`). Before you start, `git fetch` and read `git log origin/main`
  and `git log origin/b05` (if it exists) for B05's R_SAFE commits. If B05 has pushed a change to `formation.py` or
  `conveyor.py`, build on it, never revert it.
- Anything in `uavsim` (the organisers' simulator): that needs the university machine. This brief is twin only;
  write which of your fixes B05 should fly in `uavsim`.

## Task
Work in priority order. Commit after every step that passes its gate (CLAUDE.md §6 style, no AI attribution).

### Part 1 · Confirm over seeds (about 1–2 h on a laptop)
Fly every case in `fly_param.py` except the R_SAFE-raise ones, on seeds **1, 2, 3** (seed 1 is already in `results/`):
```bash
python eval_results/b11_params_20261121/fly_param.py . <CASE> runs/b11 <SEED>
# one flight; writes runs/b11/<CASE>_s<SEED>.json (seed 1: <CASE>.json) and its logs under runs/b11/logs/
```
Run them in parallel (one job per free core). `runs/` is gitignored, logs included. Copy only the result files into the repo folder:
`cp runs/b11/*.json eval_results/b11_params_20261121/results/`, then
`python eval_results/b11_params_20261121/summarise.py eval_results/b11_params_20261121/results > eval_results/b11_params_20261121/results/table.md`. If a seed changes a
row's story (for example B1 finds 10/10 on seed 2), say so in the Result. The fixes below are judged on these three seeds.

### Part 2 · Fixes, in this order (time-box each; stop a fix after two failed attempts and go to the next)
For each: find the cause in the code, write it in Progress in two or three sentences, then fix.

1. **T_MAX lowered mid-run loses the mission (B1, B2). Highest priority (organisers' Q8).** Find why sites drop from
   10 to 5 (B1) and why nothing launches after a drop to 10 min (B2). Suspects: the unwind of D117 ends the line and the
   successor of D182 starts late or ends early; the successor for 10 min is infeasible (same as A6). Target: B1 finds as
   many sites as A1 on each seed (or within one), B2 launches again after the change.
2. **T_MAX 10 min at the start is refused at R_COMM 50 (A6).** Find which apron check fails in `formation.design`
   and whether the apron model is over-conservative (pads are 6 m apart, R_SAFE 20 m: neighbouring take-offs and
   landings must not overlap, `docs/03` S47). Target: a feasible line at T_MAX 10 and R_COMM 50 that flies with 0 hard
   events, or a written proof (numbers) that no line can, plus a fallback that still searches.
3. **A change of R_COMM or R_SAFE waits a whole sortie for the new line (B3, B5, B7: new line at 1814–1867 s,
   about 25 min after the change).** Worst is **R_COMM lowered (B7: connectivity 0.197)**: the old line's hops are
   longer than the new range, so the chain is cut for the whole wait. Work on B7 first, then B5 and B3. By D111 the two
   lines must not fly at once, so the new line waits for the old line's last landing. Find a shorter hand-over that
   keeps the separation proof: for example, stop the old line's launches at once and bring it down from the far end as
   the T_MAX unwind does (D117), then start the new line as the apron frees. When R_COMM drops, also consider pulling
   the old line's drones inward so every hop fits the new range at once, if that can be proved clear. Target: the new
   line's first launch within one sortie of the change, and connectivity at least 0.85 on B5 and 0.7 on B7.
4. **No line fits after the change (B6: R_COMM 30).** Today the swarm just winds down. Find the best fallback that
   still scores, e.g. design the line for the largest feasible fleet or keep searching without the full chain, and
   report what the analyser says is possible at 30 m. Lowest priority; skip if out of time.

5. **Then keep improving until the deadline: ideate → fly → check → fix, in a loop.** When fixes 1–4 are done or
   time-boxed out, do not stop. Each round:
   - **Ideate:** use the `cdawn-ideate` skill (`.claude/skills/`). Ask what an evaluator changing these parameters
     would still see go wrong, ranked by weight × gain ÷ effort (CLAUDE.md §1).
   - **Fly:** run the twin cases from Part 1, plus new ones the idea needs. Examples: two changes in one run, a
     change near a swap or the line end, values the panel allows at its limits (R_COMM up to 100, T_MAX 8–20 min,
     R_SAFE 10–20), with a switch-off at the same time.
   - **Check:** run the Part 3 gates.
   - **Fix:** fix what the flights show.
   Keep every round's numbers in Progress. Stop starting new rounds at Tue 2026-11-24 16:00 IST, so Part 4 is
   finished by 20:00.
   - **What the judges want** (organisers' Q&A Q8, Q31, Q35, Q48): the swarm "automatically" adjusts its plan when a
     value changes, keeps searching and keeps the chain to the ground station connected, and never breaks a hard
     constraint. Judge every idea by that: sites found, connectivity and recovery after the change, with 0 hard
     events.

### Part 3 · Gates for every fix
- **Hard constraints 0** in every flight of Part 1's set on the fix (collisions, separation below R_SAFE in force,
  geofence exits, out of charge, sortie over T_MAX). A fix that raises any of them is rejected whatever it improves.
- **Check set unchanged where the fix does not act:** fly B04's check set from a worktree of the base commit and of
  the fix (`bash eval_results/b04_worker1_20261118/check_set.sh <relative out dir under runs/> <jobs>`), compare
  result files whole (ignore `run_dir`, `wall_s`). Flights with no parameter change must be identical. If one
  differs, explain why in the Result or revert.
- **Tests:** `python -m pytest -q` passes. Add a test per fix that fails on the old code and passes on the new one.
- **The fix's own target** (above) met on seeds 1–3, or the miss written down as a miss.

### Part 4 · Record and push
1. Keep new flight results in `eval_results/b11_params_20261121/results/` (every `*.json` and `table.md`); fly
   into `runs/b11/` so logs never reach the repo (the repo ignores every `runs/` and `out/` folder). Before committing,
   `git grep -l "/Users/\|/private/tmp\|/home/" -- eval_results/b11_params_20261121` must print nothing (the repo is
   public; relative paths only).
2. Fill in this brief's Progress and Result sections (it lives at `docs/briefs/B11_evaluator_parameters_live.md`).
   Add rows in `docs/06` §D (one per check), `docs/07` (a `D#` row per decision, numbered on from the highest on
   `origin/main`, and a change-log row), and a line in `docs/STATUS.md`.
3. **Push to the branch you work on, `b11-params`, not `main`:** `git push origin HEAD:refs/heads/b11-params`. B05
   owns `cdawn/autonomy` and is committing to it this week; it merges your branch after reading it. Push after each
   passed step, not only at the end, so the work is safe if the laptop stops. Before the final push, `git fetch
   origin` and rebase on `origin/main`; if the rebase conflicts in `cdawn/autonomy`, keep B05's version and re-apply
   your change on top. Re-run `pytest -q` after the rebase, then push (a rebased branch needs
   `git push --force-with-lease origin HEAD:refs/heads/b11-params`; only this branch, never `main`).
4. Final message to the user: the branch name, the Result table, and the one-paragraph note for B05 (which fixes to
   merge and fly in `uavsim`).

## Decision rules (instead of asking)
1. Never break a hard constraint (CLAUDE.md §3.6). Between two options, take the one that cannot break one; between
   two such, the simpler.
2. No hardcoding (CLAUDE.md §3.3, `docs/04`): every value from the manifest, `params.yaml` or the scenario file.
3. Fair play (§3.2): nothing under `cdawn/autonomy`, `cdawn/comms`, `cdawn/backends` imports `cdawn.twin` or
   ground truth.
4. A fix that needs more than about half a day, or a change to how drones fly that you cannot test in the twin,
   is written up as a proposal (cause, design, risk) in the Result instead of built.
5. If a gate fails twice with different fixes, stop that fix, write what you learned, go to the next one.
6. Kill processes by PID only, never by pattern.
7. Number every result with its simulator ("twin") and its log path. No invented numbers; estimates labelled.

## Report format (append to this brief)
- `## Progress`: dated one-liners, one per step or decision.
- `## Result`: a table per fix, columns *case · seed · before (2d0062b) · after (your commit) · hard events ·
  uavsim needed?*, then the check-set comparison line, the tests line, the branch name and commit hashes.
- Status line at the top set to **done, awaiting review**.

## Housekeeping: what is kept, what is deleted, and when
| What | Where | Keep or delete | When | Who |
|---|---|---|---|---|
| This brief | `docs/briefs/B11_evaluator_parameters_live.md` | **keep for good** (CLAUDE.md §7: briefs are the record; a later review moves old sessions to a `B11_history_*.md`, never deletes them) | – | – |
| Flight results and scripts | `eval_results/b11_params_20261121/` | **keep for good** (CLAUDE.md §3.10: evidence is append-only; correct a wrong row with a new one) | – | – |
| Flight logs | `runs/b11/` on the laptop that flew them | delete | after the final push and the Result are written | the B11 worker |
| Branch `b11-params` | GitHub | delete (`git push origin --delete b11-params`) | once B05 has merged it into `main`, or has written in this brief that it will not | B05, or whoever merges |
| The first ten flights' logs and the B06 session's scratch copies | the team Mac only, outside the repo | delete | after B11 is reviewed | the B06 session or the user |

Until the branch is merged, `main` has none of this: anyone looking for B11 checks out `b11-params`.

## Progress

All numbers twin unless marked; flights from `eval_results/b11_params_20261121/fly_param.py`, logs under `runs/b11*/`
on the B11 laptop (not in the repo).

- 2026-11-21 · Session on a separate laptop (macOS arm64, Python 3.13.15 venv from `requirements.txt`, plus `pymavlink`
  for the `uavsim` unit tests). The team repository was not reachable from this account, so the branch lives on the
  mirror the user named; `origin` there stands for `PROSTLE/cdawn` throughout (the user's decision).
- 2026-11-21 · B05 had pushed four commits to `main` since `2d0062b` (`beaf146` D195, `84525cb`, `726914f`, `7cf05c6`
  D196: `agent.py`, `bridge.py`, `gcs.py`; nothing in `formation.py` or `conveyor.py`). Rebased `b11-params` on
  `7cf05c6` before any change, so every fix builds on B05's code. Check: A1, B1, B7 at seed 1 re-flown on the rebased
  code equal the brief's `2d0062b` files on every field those files keep (`runs/b11_idcheck/`), so the seed-1 rows
  stand as the "before" of the rebased base.
- 2026-11-21 · Part 1 flown (seeds 2, 3 of every case but the R_SAFE rises; seed 1 of A3, A4, A7, A8; new start-of-run
  cases A9 = T_MAX 15 and A10 = T_MAX 12, seeds 1–3, to know what a mid-run drop can reach). Four flights (B3, B5 at
  seeds 2, 3) had started from the working copy after the first fix was saved: kept as "after" results, re-flown on the
  base from a pinned worktree. From here every flight runs from a worktree of a fixed commit.
- 2026-11-21 · **Fix 1 cause (B1).** A drop to 15 min at 300 s finds the line still filling (13 drones up, launched
  23.6 s apart); the partial replan leaves the 4 youngest (inner slots) 23–161 s over the new limit, so the D117 unwind
  takes the whole line down (last landing 898 s) and the 15-min successor starts at 925 s, whole at 1172 s, to the old
  line end 1898 s (schedule only, `Schedule.with_tmax`). The successor is what limits the finds: at 15 min the battery
  holds 11 slots, 7 of them link, so 4 search slots cover 55.2 % of the width against 87.0 % at 20 min
  (`formation.design`). A9 (15 min from the start, no drop) finds **6, 5, 7** on seeds 1–3; B1 finds 5 at seed 1. The
  target "B1 as many as A1" cannot be met by any hand-over: restated as "B1 within one of A9 on each seed" (CLAUDE.md
  §8; the scored quantity is sites found, the ceiling is the 15-min line's coverage).
- 2026-11-21 · **Fix 2 cause (A6, B2).** At T_MAX 10 and R_COMM 50 the shortest useful line is 8 slots (7 link + 1
  search; t_home 42.6 s, take-off hold 23.6 s, landing budget 36.5 s, step 57.4 s). Sequential apron: a period is at
  least 36.5 + 23.6 = 60.1 s and the drone must wait at least one step, so 9 periods = 541 s against a battery budget of
  600 − 23.6 − 36.5 − 20 = 519.9 s (539.9 s even with no landing reserve). Overlap apron: a 57.8 s period fits, but the
  rotation needs 12 drones (8 slots + ceil((57.8 + 36.5 + 90 swap + 23.6) / 57.8)) whose pads can all take off during
  another's landing, and only 8 of the 24 pads are in that set (`overlap_matrix`, horizontal R_SAFE + buffer from the
  whole departure track). No reserve fixes it (`formation.design` with reserve 20, 15, 12.5, 10, 5, 0 s: all "apron").
  So no line fits under today's apron model; B2 after its drop to 10 min is the same case (no successor).
- 2026-11-21 · Fix 2 fallback tried: the frontier planner at T_MAX 10 / R_COMM 50, fleet 12, seeds 1–3: sites 10, 9, 9,
  but **2–3 separation violations per flight** (worst 19.2 m below R_SAFE 20; `runs/b11_frontier/`). Rejected (hard
  constraints, decision rule 1). Written up as a proposal in the Result instead.
- 2026-11-21 · **Fix 3 cause (B3, B5).** `GCSBrain._conveyor_tmax` announces every R_COMM / R_SAFE change; the line
  stops launching from the first step at least T_eff = 360 s later, rotates out on its own clock (14–15 periods, about
  1000 s) and the new line starts after its last landing, so the chain is gone for about 25 min. For a rise of R_COMM or
  a drop of R_SAFE the line in force is still valid (hops within range, pairs and pads further apart than needed), so
  nothing needs to change. **Built (07 D206):** such a change is not announced; the line flies on
  (`conveyor_change_kept`). Test `tests/test_conveyor_change_kept.py` fails on the old code, passes on the new.
- 2026-11-21 · **Fix 3, R_COMM lowered (B7): no fix built.** The old line's link hops (up to 80 m at R_COMM 100) break
  at once, and its far drones cannot hear an announcement, which is why D111 lets them rotate out on their own clock;
  the lease (T_eff, D99) keeps strays launching until the effect step, so the new line cannot start sooner without a
  new protocol. Proposal in the Result (spares as mid-hop relays on the link, B05's bridge code).
- 2026-11-21 · **Fix 4 cause (B6).** Below about R_COMM 45 no line fits for a geometric reason (the gate relay cannot
  be within range of the GCS and R_SAFE + buffer from the pads: R_COMM 30, 35, 40 fail even with relay spacing 0.95 of
  R_COMM), so after the announcement nobody relaunched and the search ended. **Built (07 D207):** an R_COMM drop after
  which no line fits, with R_SAFE not raised, is not announced either; the line keeps searching and a find reaches the
  GCS when its drone comes back in range (D194 re-sends until the image is in).
- 2026-11-21 · Fixes 3 and 4 gated (code `859ed22`, flown from worktrees of the base and of the fix): B11's whole set
  on the fix, 48 flights, 0 hard-constraint events; 39 identical to the base, only B3, B5, B6 differ; B04's check set
  23 of 23 result files identical; full suite 525 passed, 6 skipped. `all_home` is false on the fixed B3, B5, B6 as on
  A1: the driver stops at 2400 s and the line's last landing is planned at about 3039 s (longest sortie 1174.4 s of 1200,
  no overtime); the base B3, B5, B6 were "all home" only because their line had stopped. Pushed.
- 2026-11-21 · Part 2.5 round 1 (ideate: what would an evaluator still see go wrong?): five new cases at seed 1, base
  and fix (`results/round1_*`), 0 hard-constraint events in all. R_COMM 30 then back to 50 at 900 s: base sites 9,
  connectivity 0.223 (new line only at 1816 s) -> fix 10, 0.686. R_SAFE 15 then R_COMM 30: 9, 0.514 -> 10, 0.345 (B6's
  trade). R_COMM 100 then T_MAX 15: 10, 0.991 both. A T_MAX rise 15 -> 20 changes nothing (6 sites, as a 15-min start;
  a 20-min start finds 9–10): next candidate. A drop to 15 min at 1500 s: 9 sites, 0.942.
- 2026-11-22 · Part 2.5 round 2 (07 D208, code `666948b`): the fallback fix 2 asked for. A schedule-only sweep (seeds
  1–3) showed a line fits at T_MAX 10 once the hop is 0.86 x R_COMM instead of 0.8 (every hop still inside R_COMM, the
  separation planned for unchanged): the hop is now stretched, in steps of 0.02 up to 0.95, only when no line fits.
  Flown from a worktree of `666948b`, B11's whole set (48 flights): 0 hard-constraint events (overtime included);
  36 identical to `859ed22`; A6 refused -> sites 2/1/5, connectivity 0.959; B2 4/1/3, 0.612 -> 4/2/5, 0.830 with 19
  launches after the drop; A3 (R_SAFE 25) and A8 (R_SAFE 21) at R_COMM 50, refused before, fly with 10/10 sites,
  connectivity 0.868 and 0.758, min separation 30.05 and 26.01 m. B04's check set: 23 of 23 result files identical to
  `859ed22`. Full suite 529 passed, 6 skipped. T_MAX 8 at R_COMM 50 still has no line. A3 and A8 are B05's ("Not yours": R_SAFE above 20 m at R_COMM 50);
  they start as a side effect of the same fallback, not as work on them, and the live R_SAFE rise (B4, B8) is left to
  B05. Note: B05's `main` gained `defa352` (its own D206); this branch's D206/D207 are renumbered at the rebase.
- 2026-11-22 · Part 2.5 round 3, ideation (schedule only, no flight; numbers are estimates from `formation.design_fit` and
  `Schedule.with_line_end` on `666948b`, seed 1). **T_MAX rise 15 -> 20 (C1): not built.** The run's fleet (16) was
  sized for the 15-min line, so the longest 20-min line it can man has 13 slots (0.712 of the width, against 0.552; 19
  drones would give 15 slots, 0.870). Swapping lines means unwinding the old one first (D111, D114: two lines never fly
  at once): after a rise at 300 s its last landing is about 1116 s and the new line is whole at about 1484 s, so the
  area loses most of its line for about 20 min to gain 0.16 of the width for the rest; little or nothing to win.
  **T_MAX 8 (the panel's lowest): still refused at every R_COMM.** Even at the stretched hop (up to 0.95) the apron
  cannot turn the line over inside 460 s of battery; the only fallbacks are the frontier planner (rejected, breaks
  R_SAFE) or a new apron model (fix 2's proposal, `uavsim` only). Written down as a limit.
- 2026-11-22 · Round 3 flights: round 1's five cases on seeds 1–3 from a worktree of `666948b` (`results/round3_666948b/`).
  Seed 1 of C1, C4 equal `round1_base`, of C2, C3, C5 equal `round1_after_859ed22`. Sites (seeds 1/2/3) and connectivity:
  C1 6/5/7, 0.929; C2 10/6/7, 0.991; C3 10/9/10, 0.686; C4 9/7/8, 0.942; C5 10/9/10, 0.344. 0 collisions, separation
  violations, fence exits, flat batteries or untolerated overtime. **C4 (T_MAX 20 -> 15 at 1500 s) logs 5 tolerated
  overtime sorties on every seed** (also on `round1_base`, before any B11 change): at the drop four drones had already
  flown 960–1169 s, more than the new 900 s, and the fifth 891 s with 9 s of battery left against 146 s to get home
  (`sortie_limit_drop` in the judge log). No plan can land them inside the new limit; the twin counts them as tolerated
  (05 W3.2, D50). Reported, not a fix.
- 2026-11-22 · Round 4 (07 D209): a start whose R_COMM has no line (R_COMM 40 and 30 at R_SAFE 20, refused on `666948b`:
  `check_set/console_starts_r4.txt`) now flies the line of the next range that has one, at the
  live R_COMM. First flight set (`ff13d3f`): the console accepted T_MAX 8 (designed on all 24 pads) and the twin then
  raised "step" on the fleet's 9 pads; fixed in `6dcfd9f` (the console checks the start on the fleet's own pads; a
  fallback needs a valid step timing). A search over fleet sizes was too slow (over 8 min at T_MAX 8 in a scratch run, not kept), so it is one check.
  Gates on `6dcfd9f` (`results/round4_6dcfd9f/`): 63 flights, 0 hard-constraint events (overtime included), the 48
  earlier flights identical to `666948b`, check set 23 of 23 identical. Before and after each start:
  `check_set/console_starts_r4.txt`. At R_COMM 30 the sites are found but no report reaches the GCS inside 10 s
  (median delay 196–415 s): the line's hops are longer than the live range, so reports wait for a drone to carry them.

## Result

Status of the fixes (twin; "before" is `7cf05c6`, the brief's base `2d0062b` rebased on B05's main, identical for these
cases on every stored field; "after" is `859ed22`). Every flight's file is in `eval_results/b11_params_20261121/results/`
(before) and `results/after_859ed22/` (after); logs stayed under `runs/b11*/` on the B11 laptop.

### Fix 3 (R_SAFE lowered, R_COMM raised) and fix 4 (R_COMM lowered with no line that fits): built, 07 D206, D207

| case · seed | before: sites, connectivity | after: sites, connectivity | hard events | uavsim needed? |
|---|---|---|---|---|
| B3 R_SAFE 20 -> 15 · 1 | 9/10, 0.558 | 10/10, 0.937 | 0 | yes |
| B3 · 2 | 7/10, 0.558 | 9/10, 0.937 | 0 | yes |
| B3 · 3 | 8/10, 0.558 | 10/10, 0.937 | 0 | yes |
| B5 R_COMM 50 -> 100 · 1 | 9/10, 0.669 | 10/10, 0.983 | 0 | yes |
| B5 · 2 | 7/10, 0.669 | 9/10, 0.983 | 0 | yes |
| B5 · 3 | 8/10, 0.669 | 10/10, 0.983 | 0 | yes |
| B6 R_COMM 50 -> 30 · 1 | 9/10, 0.154 | 10/10, 0.093 | 0 | yes |
| B6 · 2 | 7/10, 0.154 | 9/10, 0.093 | 0 | yes |
| B6 · 3 | 8/10, 0.154 | 10/10, 0.093 | 0 | yes |

Fix 3's target restated (CLAUDE.md §8): "new line's first launch within one sortie" measured an internal step; the scored
quantity is connectivity, and keeping the valid line meets B5's 0.85 (0.983) with no new line at all. B6's connectivity
share is lower after the fix (drones keep flying where no chain fits at 30 m); sites and the time to the GCS improve.

### Fix 1 (T_MAX lowered mid-run): no code change; target restated and met as restated; B2 missed

| case · seed | before (= after) sites, connectivity | 15-min start (A9) sites | hard events | uavsim needed? |
|---|---|---|---|---|
| B1 20 -> 15 at 300 s · 1 / 2 / 3 | 5, 5, 6 · 0.959 | 6, 5, 7 | 0 | no change to fly |
| B2 20 -> 10 at 300 s · 1 / 2 / 3 | 4, 1, 3 · 0.612, 0 launches after | (A6: refused) | 0 | – |

### Fix 2 (T_MAX 10 at R_COMM 50 at the start): no feasible line; written proof in Progress; fallback rejected

The frontier planner as fallback broke R_SAFE 2–3 times per flight (twin, seeds 1–3, `runs/b11_frontier/`), so no
fallback is built. **Proposal (not built):** an apron model that counts vertical separation between a take-off and a
landing (the lander is still above the return layer while a take-off climbs), which could admit more pads to the overlap
rotation; it changes take-off and landing timing, which only `uavsim` can sign off (CLAUDE.md §3.1, decision rule 4).

### Round 2: no line at the planned spacing (A6, B2, and A3, A8 at the start): built, 07 D208

| case · seed | before (`859ed22`): sites, connectivity | after (`666948b`): sites, connectivity | hard events | uavsim needed? |
|---|---|---|---|---|
| A6 T_MAX 10 at start · 1 / 2 / 3 | refused | 2, 1, 5 · 0.959 | 0 | yes (hop 43 m) |
| B2 T_MAX 20 -> 10 at 300 s · 1 / 2 / 3 | 4, 1, 3 · 0.612, 0 launches after | 4, 2, 5 · 0.830, 19 launches after | 0 | yes |
| A3 R_SAFE 25, R_COMM 50 · 1 / 2 / 3 | refused | 10, 10, 10 · 0.868 | 0 | yes |
| A8 R_SAFE 21, R_COMM 50 · 1 / 2 / 3 | refused | 10, 10, 10 · 0.758 | 0 | yes |

Fix 2's target (a line that flies at T_MAX 10 and R_COMM 50 with 0 hard events) is met in the twin with a stretched hop
(0.86 x R_COMM); the apron model is unchanged. Files: `results/after_666948b/`. **For B05:** A3 and A8 (R_SAFE 25 and 21
at R_COMM 50 at the start) are in your area; they start here only because the same fallback applies to any start with no
line. Keep, replace or gate it as your R_SAFE work needs.

### Round 4: no line at the start's R_COMM (A11–A14): built, 07 D209; T_MAX 8 (A15) a limit

| case · seed | before (`666948b`) | after (`6dcfd9f`): sites, connectivity, reports inside 10 s | hard events | uavsim needed? |
|---|---|---|---|---|
| A11 R_COMM 40, R_SAFE 20, T_MAX 20 · 1 / 2 / 3 | refused | 10, 9, 10 · 0.525 · 7, 6, 7 | 0 | yes |
| A12 R_COMM 30, R_SAFE 20, T_MAX 20 · 1 / 2 / 3 | refused | 10, 9, 10 · 0.043 · 0, 0, 0 | 0 | yes |
| A13 R_COMM 30, R_SAFE 15, T_MAX 20 · 1 / 2 / 3 | refused | 8, 7, 8 · 0.052 · 0, 0, 0 | 0 | yes |
| A14 R_COMM 40, R_SAFE 20, T_MAX 10 · 1 / 2 / 3 | refused | 2, 1, 5 · 0.249 · 0, 0, 0 | 0 | yes |
| A15 R_COMM 50, R_SAFE 20, T_MAX 8 · 1 / 2 / 3 | refused (4.6 s) | refused (55.5 s) | – | – |

Twin only. At R_COMM 30 the drones find the sites but the GCS hears of them 196–415 s later (median), carried home, not
relayed: a run instead of a refusal, not a working chain. The console now takes 25.9 s to start R_COMM 40 (2.2–5.2 s for
a start with a line) and 55.5 s to refuse T_MAX 8 (wall times measured while the test suite ran beside them).
**For B05:** D209 changes only starts that were refused; a start with a line at its R_COMM is unchanged (48 flights
identical). R_SAFE work stays yours.

### Fix 3, R_COMM lowered with a line that fits (B7): not built; proposal

Cause: the old 100-m line's hops near the GCS (GCS -> gate 80 m, arm 58.5 / 50.1 m) break at once at 50 m; its search
part (49.7 m) still links. Its far drones cannot hear an announcement, so D111 lets them rotate out on their own clock,
and the lease (T_eff, D99) keeps strays launching until the effect step. **Proposal:** spares from the pads as relays at
the middle of each over-long link hop, one separation above, planned with B05's bridge route check; risk: they hover over
the apron's traffic. More than half a day and a `uavsim` question: B05's call.

Check set: B04's set from worktrees of `5eec52d` (code `7cf05c6`) and `859ed22`: 23 of 23 result files identical
(`check_set/`); round 2, `859ed22` against `666948b`: 23 of 23 identical; round 4, `666948b` against `6dcfd9f`: 23 of 23 identical. Tests: 529 passed, 6 skipped on `666948b`; 535 passed, 6 skipped on `6dcfd9f`. Branch
`b11-params`; commits `98782b9` (Part 1), `859ed22` (fixes 3, 4), `666948b` (round 2), `ff13d3f` and `6dcfd9f` (round 4).
