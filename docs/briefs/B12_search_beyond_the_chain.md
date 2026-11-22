# B12 · Search the area the relay chain cannot reach, under whatever settings the evaluators choose

Status: **done, awaiting review** (2026-11-23, branch `b12` on `prostle-main` `f6d5fe4`: code `4eabf31`, evidence `505cbcf`; twin only) · written 2026-11-22 from a twin console run by the B06 session (07 D202; first pushed as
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
- **Same files.** Both change behaviour in `cdawn/autonomy/` (B11: `conveyor.py`, `formation.py`, `gcs.py`). **B11 is
  merged onto `main`** (2026-11-22, 07 D210: B11's D197/D198/D200/D201 are D206–D209 there, and the spacing at the live
  range is `main`'s `fit_spacing`; B11's 0.02 grid is used only for a line built for a higher range). Build B12 on
  `origin/main`; if you started from B11's branch, rebase onto `main`. Keep B12's change in its own module so the
  rebase stays small.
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

## Progress

All numbers twin unless marked. Flights from `eval_results/b12_residual_20261122/fly_b12.py`; before = the code
without B12 on the same seeds.

- 2026-11-22 · Started on the B11 laptop, branch `b12` off `b11-params` (`fdfe4e6`, B11 round 4), as the user asked.
  Built `cdawn/autonomy/residual.py` (07 D211; first numbered D206) with hooks in `agent.py`, `gcs.py`, `tasks.py` and
  one additive branch each in `bridge._Check.hits` and `land_out.plan_switch_off.other_at`. `bridge.py` is a B05 file
  changed on 2026-11-21 (`7cf05c6`); the branch only adds a case for an excursion, B05's code is unchanged (told the
  user). Option (c): one sweep after the last site appears. First flight (seed 1, `R_COMM` 50): ordered 1651 s,
  launched 1928 s, down 2378 s, 0 hard-constraint events, closest pair 25.0 m.
- 2026-11-22 · `prostle-main` gained B11 merged (`f6d5fe4`, 07 D210). On the user's instruction `b12` was moved onto
  `prostle-main` (not `origin/main`, which this brief names) and the before column is `prostle-main` from then on.
  Nothing was committed yet, so the work was re-applied as a three-way patch: three conflicts in `gcs.py` (B05's
  replaced-order and skip-step code next to B12's hooks; both kept, and the excursion is also kept clear of replaced
  orders) and one in 07 (B11's merge took D206–D210: B12 is **D211**).
- 2026-11-22 · Flights with B12 never finished (seed 2 stuck at 1590 s for 3 h): the GCS's look-up of a candidate
  drone's next turn scanned `RosterView.turns` without end for a drone of the line after its last launch. Fixed
  (`residual._next_turn`, bounded by the mission's end) with a test; a second bug it showed (an order given to a drone
  launching on its own turn that instant, refused and never dropped) fixed too: a turn whose take-off time has just
  passed counts as ahead, and the GCS drops an order whose drone is airborne before its launch and plans it again.
  Seed 2: 107 s wall, 1.3 s in the planner.
- 2026-11-22 · First gate set (20 seeds, `R_COMM` 50): **+0.00 sites**. The excursions found the sites the line
  missed (seed 19: markers 9, 1 and 4, the three it missed) and delivered none: over the uncovered area they were
  68–437 m from the nearest connected node, then landed on open ground 230 m from the GCS. Added the **report point**:
  on its way home the excursion hovers 15 s within 0.85 `R_COMM` of the GCS (3-D), 12.5 m up, a separation from every
  pad, the gate and the entry point (the line's returning drones hold by the gate through the unwind), checked like the
  rest of the route; no report point in range (`R_COMM` 40) → nothing is planned. Pieces are sized for an open-ground
  landing (the apron is the line's until about 3000 s). Seeds 19, 2, 9: 7, 9, 9 → 10, 10, 10.
- 2026-11-22 · Gate set flown on that code (170 flights, 85 pairs), `verify_all` run. The `R_COMM` 100 pairs were
  flown again after the record's event hash was found to include the provenance start time (`wall_start_utc`; 1 of 20
  matched before, 20 of 20 after).
- 2026-11-22 · `verify_all`: 601 passed, 1 failed: `test_uavsim_runner_end_rule.py` (B09's end rule on the `uavsim`
  runner's fake fleet) counted 8 armings for 6 line entries. The two extra were B12's excursions, and they showed a
  real fault: **both landed on the same open-ground spot**, ordered in one planning cycle (the second order did not
  count the first one's spot as taken, and the route check does not see a drone already down). The same happened in
  the twin's five `T_MAX` 1200 → 900 flights (both pieces ordered at 1647 s on (-374, 100)); no other flight ordered
  two pieces in one cycle. Fixed (`Planner._order` adds each spot to the taken list as it orders). The test now
  checks the end rule on the line's own sorties, and that each excursion lands on its pad or on a spot of its own,
  one separation apart, inside `T_MAX` (it fails without the fix). The five flights re-flown; `verify_all` re-run.
- 2026-11-23 · G3's re-run on the organisers' site placement (the user agreed to fetch upstream; the clone
  `tools/check_upstream.py` keeps was already on the machine, so a local copy at the pinned `a09359a` was used, nothing
  downloaded): `eval_results/b12_residual_20261122/reach_b12.py`, 500 layouts. Sites in reach at `R_COMM` 50 8.68 →
  9.82 of 10; `T_MAX` 900 s 5.63 → 9.47; `R_COMM` 40 and 30 (rows the brief asks for after B11's merge) 8.59, unchanged:
  no report point is in range there.
- 2026-11-23 · Review finding fixed (07 D212, `090cd5f`, on `b12-merge`): the sweep took the only spare at 1651 s, so a drone lost
  later had no bridge. Now line drones with no turn left go first and a spare only while another stays free; a bridge wins
  over a waiting sweep order. Twin, 42 flights: the same bridge as `origin/main` in 3 of 3 late failures, late connectivity
  within 1.49–1.69 points of it, sites 10.00, 0 hard-constraint events (`eval_results/b12_sparefix_20261123/`). Report range
  and hover now from the scenario.
- 2026-11-23 · D212 follow-up: free spares are tried before a sweep-holding spare for a bridge; the bridge-wins path
  flown in the twin at fleet 21 (same bridges as `origin/main`, 0 hard-constraint events; README "Checks").

## Result

**Built** (07 D211; code `4eabf31`, branch `b12` on `prostle-main` `f6d5fe4`): `cdawn/autonomy/residual.py`, the brief's
option (c). The GCS computes the area the line's chain never passes over from the schedule in force (recomputed when
it changes; empty at `R_COMM` 100), lays lanes one camera lane apart over it, cuts them into at most
`policy.residual_max_drones` (2) pieces sized for the first take-off the apron allows, and orders each piece to a
drone (spares first, then drones with no turn left). The route: take-off to the search layer, a climb point on open
ground, the cruise layer out, the lanes on the search layer from `sites.timing.window_s[1]` on, a **15 s hover at a
report point in range of the GCS** (without it the drones found the missed sites and delivered none), then its pad in
a gap on the apron or an open-ground spot of its own; checked every 0.5 s against every scheduled drone, bridges,
switch-off routes and the other piece, inside `T_MAX_BATTERY` less the reserve, down by `mission.duration_s`. Off with
`policy.residual: false`. Hooks: `agent.py`, `gcs.py`, `tasks.py`; one additive branch each in `bridge._Check.hits`
(a B05 file changed 2026-11-21; B05's code unchanged) and `land_out.plan_switch_off`. Not touched: `cdawn/twin/`,
`cdawn/backends/uavsim/runner.py`, `tools/uavsim_*`, `web/`, `cdawn/server/`.

**Gates** (twin; before = `prostle-main` `f6d5fe4` on the same seeds; `eval_results/b12_residual_20261122/`):

| # | Twin | `uavsim` |
|---|---|---|
| G1 | **PASS**: 0 collisions, separation violations, fence exits, flat batteries and overtime sorties in all 170 flights; closest pair 25.00 m (30.04 m at `R_SAFE` 25); every drone on its pad or on a checked spot of its own (after the shared-spot fix, Progress 2026-11-22) | not flown |
| G2 | **PASS**: `R_COMM` 100, seeds 1–20: 20 of 20 flights event-for-event identical (area empty; no B12 event logged) | not flown |
| G3 | `R_COMM` 50, seeds 1–20: sites delivered before mission end **9.25 → 10.00** undisturbed, **9.25 → 9.95** with `fail1`; no seed fewer. Sites outside the start plan's reach: 18 spawned, delivered 3 → 18 (`fail1` 3 → 17). On the organisers' placement (`reach_b12.py`, 500 layouts, estimate): sites in reach **8.68 → 9.82** at `R_COMM` 50, 5.63 → 9.47 at `T_MAX` 900 s, 9.75 → 10.00 at 75, 9.57 → 9.87 at 60; unchanged at `R_SAFE` 25 (9.44) and at `R_COMM` 40 and 30 (8.59): no report point in range | not flown |
| G4 | **PASS**: connectivity 93.73 → 92.03 % (**−1.70**), `fail1` 87.74 → 86.18 % (**−1.56**); reports inside 10 s unchanged (9.25, 8.75) | not flown |
| G5 | G1 holds. `R_COMM` 75: 9.80 → 10.00 sites, 96.60 → 95.90 %. `T_MAX` 900 s: 6.20 → 8.20, 92.90 → 91.56 %. `R_SAFE` 25: 10.00 → 10.00, 89.33 → 89.33 % (no piece fits; none flown) | not flown |
| G6 | G1 holds; the area is recomputed at both changes. `R_COMM` 100 → 50 at 600 s: 9.00 → 9.00 (no order while the successor line waits). `T_MAX` 1200 → 900 at 600 s: 7.40 → 9.60 sites, connectivity 95.19 → 92.30 % (−2.89: above G4's limit, which is for the G3 flights; reported) | not flown |
| G7 | **PASS**: `verify_all` 602 passed, 6 skipped; hardcode, fair-play, ledger and drift audits pass (`verify_all.txt`) | – |
| G8 | – | **not flown**: for B05's queue; until then a twin claim only |

**Kill criterion:** met with margin (+0.75 sites against +0.3), G1 and G4 pass.

**Evidence:** `eval_results/b12_residual_20261122/` (`README.md`, `summary.md`, `records/`, `verify_all.txt`, `reach_b12.py`/`.txt`,
`fly_b12.py`, `run_set.sh`, `jobs.txt`); tests `tests/test_residual.py` (9 tests, 10 cases), `tests/test_uavsim_runner_end_rule.py`.

**Not done / limits:**
- G8 (`uavsim`) not flown.
- The excursion's sites arrive late (spawn → detect 166 → 253 s at the defaults): they count for completion, not for
  reports inside 10 s.
- At `R_COMM` 40 and below no report point is in range of the GCS clear of the pads, and at `R_SAFE` 25 none is a
  separation (30 m) from them, so nothing is planned there (organiser placement: 8.59 and 9.44 of 10 stay as they are). A T_MAX drop mid-excursion sends it home without its report point.
- Report range 0.85 `R_COMM` and the 12.5 m hover are judgement calls (D211); the twin's link has 1.5 dB over its
  edge there, `uavsim`'s is unmeasured.
- Built on `prostle-main`, not `origin/main` as the brief says, on the user's instruction.
