# B12 · Search the area the relay chain cannot reach, under whatever settings the evaluators choose

Status: **open, not started** · written 2026-11-22 from a twin console run by the B06 session (07 D202; first pushed as
"B11", renumbered B12 by 07 D203 because B11 is the evaluator-parameters brief on branch `b11-params`) · plan:
mission completion (25 %), no `W#` yet (the reviewer adds one to `docs/05_PLAN.md` when the work starts) · machine:
**the development Mac** for the twin work, **the simulator machine** for one flight (through B05's slot).

**Deadline.** The autonomy freezes **Wed 2026-11-25** (05 §2). Twin gates by **Tue 2026-11-24 20:00 IST**, or stop and
write the result as a Known Limitation (kill criterion below). The `uavsim` flight goes in B05's queue before the code
freeze on Fri 2026-11-27; if it cannot fly by then, the twin result is reported as a twin claim only (CLAUDE.md §3.1).

Read first: `CLAUDE.md` (§3, §8), `docs/STATUS.md`, `docs/00_STRATEGY.md` §4 (the conveyor and its sizing table) and §8,
`cdawn/autonomy/formation.py` (module docstring: the split chain, `Chain.covered_fraction`), the `MULE` state in
`cdawn/autonomy/agent.py`, `docs/02_GOALS_AND_METRICS.md` §4 (completion counts a site **delivered to the GCS before
mission end**, however late), and `eval_results/b12_corner_20261122/README.md`.

**Files.** `cdawn/autonomy/` is B05's until the freeze (07 D160). Work in **your own worktree**
(`git worktree add ../cdawn_b12 -b b12 origin/main`, symlink `.venv`), put the new behaviour in a **new module**
(suggested `cdawn/autonomy/residual.py`) with the smallest possible hooks in `gcs.py`, `conveyor.py` or `agent.py`,
rebase on `origin/main` before every push, and **tell the user before touching a function B05 changed in the last
two days** (`git log --since=2026-11-20 -- cdawn/autonomy`). B05's commits win any conflict. Also yours:
`tests/test_residual*.py`, `eval_results/b12_*/`. Do not edit `cdawn/twin/`, `cdawn/backends/uavsim/runner.py`,
`tools/uavsim_*`, `web/` or `cdawn/server/`.

---

## Why

The conveyor's search line hangs off a relay chain that starts at the GCS (x = −365 m, 115 m west of the forest). At
the organisers' default `R_COMM` 50 the chain cannot stretch to the far (east) side: the plan covers **87.0 % of the
area**, and the area it never searches is an arc along the east edge, widest in **both east corners**.

**Seen in a twin console run** (2026-11-22, `e4f1c63`, seed 1051866444, `R_COMM` 50, 20 drones; the user switched one
drone off at 143.6 s and set bit-error rate 1e-5 from 358 to 520 s): **8 of 10 sites found**. Both misses were in the
north-east corner, at (174, 205) and (166, 191); no airborne drone came within 40 m of either in the whole run. Every
site inside the plan's reach was found and reported inside 10 s; 0 hard-constraint events (closest pair 25.0 m,
longest sortie 1174.4 s). Map: `eval_results/b12_corner_20261122/coverage_s1051866444.png` (the run's `runs/` folder is
not committed; the map's script is beside it).

**It is not one unlucky seed.** Sites placed with the **organisers' own** placement code (500 layouts, analysis only),
counted inside the plan's spatial reach (`eval_results/b12_corner_20261122/reach_settings.txt`; **estimate**: timing
not modelled):

| Setting (`R_COMM`, `R_SAFE`, `T_MAX_BATTERY`; 19 drones) | Area covered | Sites in reach, mean of 10 | 10 of 10 | ≤ 8 of 10 |
|---|---|---|---|---|
| 100 m, 20 m, 1200 s | 100.0 % | 10.00 | 100.0 % | 0.0 % |
| 75 m, 20 m, 1200 s | 96.2 % | 9.75 | 76.2 % | 1.4 % |
| 60 m, 20 m, 1200 s | 94.5 % | 9.57 | 64.4 % | 6.6 % |
| **50 m, 20 m, 1200 s (the organisers' default, S22)** | **87.0 %** | **8.68** | 21.6 % | **39.0 %** |
| 50 m, 25 m, 1200 s | 93.6 % | 9.44 | 55.6 % | 9.6 % |
| **50 m, 20 m, 900 s** (15 min: the organisers' own example of a change, S20) | **55.2 %** | **5.63** | 0.2 % | 97.8 % |
| 40 m, 20 m, 1200 s | no line: `design` refuses ("gate relay cannot stand R_SAFE + buffer clear of the pads within the radio spacing") | — | — | — |

B05's step 0 got the same figure at the default (8.71 of 10 over 2000 layouts). G1's target is ≥ 9 of 10 (02 §1).
**The organisers will change `R_COMM`, `R_SAFE` and `T_MAX_BATTERY` during evaluation** ("we will modify these during
evaluation; must be incorporated in your code", S22; `R_COMM` at most 100 m, S21; the finale is an unseen scenario,
S51). So the fix must work from whatever the live settings leave uncovered, not from the default's corners.

## How this differs from B11 (branch `b11-params`)

**B11** (`docs/briefs/B11_evaluator_parameters_live.md` on `origin/b11-params`, a separate laptop, due the same Tue
2026-11-24 20:00 IST) makes **a line fly at all** when the evaluators set or change `R_COMM`, `R_SAFE` or
`T_MAX_BATTERY`: it keeps a still-valid line flying through a change, keeps searching when no line fits, stretches the
spacing up to 0.95 × `R_COMM`, and (round 4, not pushed when this was written) starts `R_COMM` 30 and 40 from the next
range that fits. **B12** takes whatever line flies and **searches the part of the area that line never passes over**
(at the default, the east corners). B11 does not touch that area; B12 does not change which line flies.

They meet in three places:
- **Same files.** Both change behaviour in `cdawn/autonomy/` (B11: `conveyor.py`, `formation.py`, `gcs.py`). **B11
  lands first.** Start B12 from `origin/main` after B11 is merged. Until then, build on B11's newest commits and rebase
  when it merges: on 2026-11-22 `origin/b11-params` held only B11's brief (2026-11-21), and its rounds 1–3
  (`666948b`, `a525b7d`, `c587f9b`, 2026-11-22) were in a copy of the repo, not on `origin`. Ask the user where B11's
  work is pushed before you start. Keep B12's change in its own module so the rebase stays small.
- **The uncovered area is computed from the line B11 chooses**, including B11's fallback spacings and start ranges, at
  the start and after every change B11 handles. G6 below uses B11's mid-run change handling; it does not rebuild it.
- **Searching out of range.** B11 already lets drones search with no chain at `R_COMM` 30 and deliver when they come
  back in range. If B12 picks option (a), reuse that path and the `MULE` state; do not write a second one.

## Required behaviour

1. **The uncovered area comes from the plan, at run time.** From the chain `formation.design` returns for the live
   parameters (and again whenever the panel changes `R_COMM`, `R_SAFE` or `T_MAX_BATTERY` mid-run), compute the part
   of the mission area no search footprint passes over in a full sweep. When it is empty (`R_COMM` 100 today), nothing
   changes: **flights are event-for-event identical to `main`**.
2. **Drones search it.** How is your choice; write the choice and the alternatives you rejected as a `D#` row. Options
   seen so far (none has been run):
   - (a) **excursion + mule**: a drone leaves its slot (or a spare, or a drone on its way home with battery left)
     flies a lawnmower over a patch of the uncovered area out of radio range, returns into range and delivers what it
     found (the existing `MULE` state carries unacknowledged reports home);
   - (b) **a spur**: spare drones extend the chain toward a corner while the sweep is near that end, so the search
     stays connected (no cost to connectivity; needs drones beyond `fleet_needed`);
   - (c) **end-of-mission sweep**: after the last site appears (always 1800 s, S12) and before mission end
     (`duration_s` 2400, grade A), drones with battery left sweep the uncovered area once. Catches every late site
     there, but spawn → detect is long for early ones (S36 scores it).
3. **Fair play (S17, CLAUDE.md §3.2).** The plan uses only the chain geometry, the manifest's mission extent and what
   drones have searched. It never reads site positions, ground truth or the twin. Never RTL.
4. **No hardcoding (docs/04).** No corner, coordinate or patch size in code; every value from the chain, the manifest,
   `params.yaml` or the scenario file.
5. **Hard constraints are zero-tolerance** (CLAUDE.md §3.6): an excursion keeps `R_SAFE` from every drone, stays inside
   the geofence, and is inside its sortie's `T_MAX_BATTERY` budget **including the flight home and the apron's landing
   window**. A drone out of range still runs the safety layer on what it last heard.

## Gates

All in the twin unless marked; paired against `main` on the same seeds; numbers from `cdawn/eval/metrics.py`.
**Asserted** = must pass. **Reported** = publish it; not shown reachable before the work, so it is not a pass/fail.

| # | Gate | Kind |
|---|---|---|
| G1 | 0 hard-constraint events in every flight below, every drone home or on a checked land-out spot | asserted |
| G2 | `R_COMM` 100, 20 seeds: event-for-event identical to `main` (the uncovered area is empty; reach estimate 10.00 of 10). If your rule leaves a sliver at 100, report its size; the gate is then G1 plus no fewer sites delivered | asserted |
| G3 | `R_COMM` 50 defaults, ≥ 20 seeds, undisturbed and `fail1`: **sites delivered before mission end, mean**, before and after; also how many sites lay outside the plan's reach in those flights and how many of them were found. The twin places sites with its own rule, not the organisers' (`scenarios/forest_1km.yaml` `sites:`), so also re-run `reach_settings.py`'s rule on the new plan | reported; the kill criterion uses it |
| G4 | Same flights: connectivity availability and reports inside 10 s, before and after. A drone out of range costs connectivity: one drone out for 300 s of a ~30 000 drone-second mission is about 1 percentage point (**estimate**). **Connectivity may fall by at most 2.0 percentage points** at `R_COMM` 50 | asserted |
| G5 | Settings the evaluators may choose: `R_COMM` 75; `R_COMM` 50 with `T_MAX_BATTERY` 900 s; `R_COMM` 50 with `R_SAFE` 25 (5 seeds each): G1 holds, sites delivered and connectivity published | G1 asserted; rest reported |
| G6 | A mid-run panel change (`R_COMM` 100 → 50 at about 600 s; `T_MAX_BATTERY` 1200 → 900 at about 600 s): the uncovered area is recomputed and G1 holds | asserted |
| G7 | `python tools/verify_all.py` passes (tests, hardcode and fair-play audits) | asserted |
| G8 | **`uavsim`**, one flight at the organisers' defaults (`R_COMM` 50, 19–20 drones), through B05's slot: H1–H5 by B05's tools (`tools/uavsim_bag_check.py`, `uavsim_apron_gap.py`), sites found and connectivity, with a `uavsim` column apart from the twin's | asserted if flown; else Known Limitation |

**Kill criterion.** If by Tue 2026-11-24 20:00 IST G3's mean has not risen by at least **0.3 sites** at `R_COMM` 50, or
G1 or G4 fails after two different fixes: stop, revert nothing on `main` that is not yours, and write the result as a
Known Limitation for B07's report with the table above (the planner already reports `covered_fraction`, S32 allows
flagging what cannot be covered). Never claim coverage that is not held (00 §4).

**Not B12's:** `R_COMM` 30 and 40, where `design` refuses every line at the start (table above), are B11's round 4.
Once B11 is merged, re-run `reach_settings.py` and add those rows to the Result.

## Report format

Keep a `## Progress` note here (dated lines, commit per step, push after each). Finish with `## Result`: what you built
and why (`D#`), the gate table with a twin column and a separate `uavsim` column, the evidence paths, and what you
did not do. Set Status to **done, awaiting review**. A different session reviews it (CLAUDE.md §8).
