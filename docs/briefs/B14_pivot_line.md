# B14 · A relay line that pivots about the GCS: find out whether it covers the 1 km forest

Status: **reviewed 2026-11-24: accepted with follow-ups** (see `## Review`; written 2026-11-24 for a separate worker on branch `b14-pivot-line`, cut from `forest-1km` `7f72966`; `main` merged in at `4335841`) ·
criteria: mission completion (25 %) and reports inside 10 s (25 %) on the scored 1 km world (03 S68, S69, C13) · machine:
any (analyser and twin; no `uavsim` needed).

You have a direction and room to ideate. If the numbers say the idea is wrong, say so, try your best variant or a
better idea you find, and write down what you learned. A clear "no, because …" is a useful result.

## Read first

`CLAUDE.md` (§3 rules, §6 git), `docs/briefs/B13_forest_1km.md` (where the 1 km work stands), `cdawn/autonomy/formation.py`
(module docstring; `ChainInputs`, `_geometry`, `_check`, `_grid`, `step_timing`, `_sizing`, `_period`, `fit_band`),
`scenarios/uavsim_forest_1000.yaml`. Setup: `python -m venv .venv && source .venv/bin/activate && pip install -r
requirements.txt` (or symlink an existing `.venv`); `python tools/conveyor_estimate.py uavsim_forest_1000 --fleet 24
--r-comm 50,100` prints today's line.

## Why

On the organisers' 1000 m × 1000 m forest (GCS 115 m west of the edge, 24 pads, 20 min battery, 10 m/s, R_SAFE 20 m,
R_COMM 50–100 m) our conveyor line can only hold a band covering 27–28 % of the area (07 D222). The rest is found late
or not at all (twin: 5.6 of 10 sites, about 3 inside 10 s). The line translates north–south, so its arm from the GCS
folds up to ×10 as it sweeps (`eval_results/km1000_20261123/why_refused.txt`). The chain's length is not the limit: the
apron and battery allow about 14 airborne slots, about 1.1 km at R_COMM 100.

## Direction

A straight radial chain anchored at the GCS mast that **rotates about the mast** across the forest, like a radar sweep
or a centre-pivot sprinkler. Each drone is a relay and a camera; rotation steps work as today (every drone slides one
slot outward, the tip drone flies home, a new drone joins at slot 1). A rigidly rotating straight line keeps every
pairwise distance, so separation may be simpler to prove than the folding arm's. Variants worth a look:
- fixed length, sweeping only the angles where the tip stays inside the forest;
- shortening at wide angles, so it reaches the near corners;
- a half-spacing radial shift on alternate passes, if gaps open between camera footprints;
- anything better you find (a mix with today's band, two lines, …).

Rough estimates to beat or refute (not measured): fixed length about 57 % of the area at R_COMM 100 and 36 % at 50;
shortening up to about 100 % and 48 %.

## Suggested path (adapt it)

1. **Analyser first:** a new module (e.g. `cdawn/autonomy/pivot.py`) that reuses `formation.py`'s checks where it can.
   For fleet ≤ 24, R_COMM 50 and 100, and each spacing in `policy.relay_spacing_fallback`, compute: slots, fleet needed,
   angular range, pass time, fastest slot speed with the slide (limit `v_max / SLIDE_MARGIN`), closest pair at rest and
   during a step, longest hop, closest approach to a pad, geofence, and the share of the area under the cameras.
2. If it beats the band clearly, wire it into the designer as another shape **chosen from the numbers** (the way
   `fit_spacing` and `fit_band` choose), and fly it in the twin (`eval_results/km1000_20261123/fly.py`, `summarise.py`:
   seeds 1–5 or more, R_COMM 50 and 100, `baseline` and `fail1`). Compare against `table_d470922.md`.

## Rules (the ones that matter)

- **Hard constraints are zero-tolerance**: no collision, no pair below R_SAFE, no fence exit, no flat battery, no sortie
  over T_MAX_BATTERY. A shape that breaks one is out, whatever it finds.
- **One logic for every area**: no `if` on the forest's size and no "1 km mode" key. On 500 m the designer may keep
  choosing today's line. Values come from the manifest, `scenarios/params.yaml` or the scenario (`docs/04`).
- **Fair play**: the autonomy sees only its own camera, telemetry, the radio and the manifest (CLAUDE.md §3 rule 2).
- Label every number "analyser", "estimate" or "twin". Nothing is proven until it flies in `uavsim`.
- **Git**: work and push only on `b14-pivot-line`; never push to `main`. Commit often; one line with a prefix such as
  `feat:`; no mention of Claude or AI; no Co-Authored-By line. If you write a decision row, give it a branch label
  (`B14-1`, …): `D#` numbers are taken at merge. Evidence goes in `eval_results/b14_<yyyymmdd>/`.
- Don't edit `cdawn/autonomy/residual.py`, `gcs.py` or `conveyor.py` unless you must: other sessions are working
  there. If you must, keep it small and say so in the Result.

## Result

Twin and analyser only (CLAUDE.md §3 rule 1). **`uavsim`: not flown.** Code `8bd6c6e` (flown), merged with `main` at
`4335841` (no code change on `main` since `7f72966`). Evidence: `eval_results/b14_20261124/`.

### What was built

`cdawn/autonomy/pivot.py` plus small hooks (decision row B14-1 in 07). The chain is gate, then (optionally) a fixed stem,
then a straight ray turning about a pivot (the gate itself in the chosen lines), ± a half-angle about the direction into
the area. The tip follows a circle of the ray's full length, **cut a camera lane inside the area's edges and rounded**
(a soft minimum, never outside either). Where the circle is cut, the whole ray shortens, every ray slot at the same
fraction of its distance from the pivot beyond an optional unshortened first part. So every ray slot moves at most at
the tip's speed, and the tip moves at the search speed along its path (the sweep coordinate `w` is the tip's path
length). Rotation steps are today's. `formation` checks and sizes it as any chain: `_check` (pairs at rest and during a
step over a whole sweep, hops, pads, fence, slot speed), `step_timing`, `_sizing` (apron with 07 D128's hold check,
battery, fleet). Hooks:

- `formation.py`: `Chain.pivot*` fields; `_points` / `_grid` dispatch; `_sizing` reads the home flight over the whole
  sweep for a pivot; `ChainInputs.pivot` (the chosen shape, carried like `sweep_band`, so every `design(inp)` the
  schedule makes rebuilds the same line); `fit_pivot` (memoised) and `fit_partial`, which `design_start` now calls
  where it called `fit_band`.
- `residual.py` (7 lines): `uncovered` asks `pivot.covered_xy` for a pivot line, so the outer search sweeps what the
  pivot misses.
- `gcs.py` (7 lines): `_first_over` (the emergency sweep turn, 07 D154) tests a pivot line's footprints in its own frame.
- `relay.py`: the panel summary names a pivot.
- Tests: `tests/test_pivot.py` (6), and `tests/test_sweep_band.py` tests `fit_band` directly. 110 passed in the
  affected files, audits pass.

**How it is chosen (one logic for every area).** Only where no line flies over the whole area (as for the band), the
designer takes, of the band (07 D222) and the pivot, the one whose line covers the larger share of the area. For the
pivot it searches over the relay spacings (`relay_spacing_fraction` and `relay_spacing_fallback`), gate positions
(`GATE_FRACTIONS`) and half-angles (`DESIGN_THETAS`), and takes the longest ray that sizes at each. All values come
from the manifest, `params.yaml` and the scenario; there is no size key. On 500 m today's line is unchanged (test).
Fair play: it uses the manifest and the scenario only.

### Analyser (1 km mirror, fleet 24, R_SAFE 20, T_MAX 20 min; `analyser/table_r*.txt`, `start_choice_*.txt`)

| R_COMM | line | spacing | slots (link + ray) | fleet needed | area under the cameras | pass | period | what stops a longer one |
|---|---|---|---|---|---|---|---|---|
| 50 | band (07 D222) | 0.95 | 7 + 7 | 18 | 28.2 % | 119 s | 74.0 s | apron |
| 50 | **pivot, chosen** (gate −567.5, ±78.8°) | 0.95 | 1 + 13 | 18 | **50.2 %** | 281 s | 74.0 s | apron (07 D128 hold) |
| 50 | pivot | 0.9 / 0.85 / 0.8 | 1 + 13 / 1 + 13 / 3 + 12 | 18 / 18 / 19 | 46.2 / 39.5 / 39.2 % | 267 / 229 / 244 s | 74 / 75 / 69 s | apron |
| 100 | band (07 D222) | 0.8 | 4 + 10 | 18 | 26.7 % | 79 s | 74.0 s | step |
| 100 | **pivot, chosen** (gate −520, ±59.1°: 0.7 of 84.4°) | 0.95 | 1 + 16 | 22 | **67.1 %** | 305 s | 59.0 s | apron |
| 100 | pivot, widest sweep (gate −534.25) | 0.95 | 1 + 12 | 17 | 55.3 % | 299 s | 79.3 s | apron |
| 100 | pivot, gapped ray (80–95 m apart, 18–33 m rings unseen) | 0.95 | 1 + 10 | 14 | 68.7 % (one pass) | 416 s | 90.9 s | apron |

The brief's variants, with every check and its number:

1. **Fixed length** (estimate, not sized: `fixed_length.txt`). Sweeping only where the tip stays a lane inside the
   area, the chosen lines' rays cover 36.2 % (R_COMM 50, ±50°) and 45.7 % (100, ±34°). Shortening is worth 14–21
   points. No checks were run on it.
2. **Shortening at wide angles: built, and chosen.** Both chosen lines pass every check.
   - R_COMM 50: closest pair 36.3 m at rest and 36.3 m during a step (R_SAFE + buffer 25 m); longest hop 47.5 m
     (radio spacing 47.5 m); closest to a pad 38.6 m; inside the fence; fastest slot 6.00 m/s; slide peak 9.09 m/s
     against the 9.09 m/s limit; tip acceleration 0.51 m/s² against 2.05 m/s²; step 51.9 s.
   - R_COMM 100: closest pair 34.5 m at rest and during a step; longest hop 95.0 m (the gate to the mast; the ray's
     hops are 53 m); closest to a pad 86.1 m; slide peak 9.09 m/s against 9.09; tip acceleration 0.83 m/s²; step
     55.2 s (`chosen_checks.txt`).
   - Refused shapes, with their reasons, are in the tables: no entrant waiting point when a long ray shortens near the
     gate; the apron's hold check (07 D128) when the tip comes near the pads at wide angles.
   - A narrower sweep (±0.7 of the widest angle) holds 16 ray slots at R_COMM 100 against 12. Its tip never comes
     near the apron, so the hold check lets a 59 s period through. So the designer tries every half-angle.
3. **Half-spacing radial shift on alternate passes: not built.** Gaps open only where the hop is longer than the camera
   lane (R_COMM 100). A gapless ray (53 m) covers 66.2–67.1 % in one pass, against 67.7–68.7 % for gapped rays. The two
   shifted passes would cover up to **88.2 %** (estimate, `analyser/half_shift_r100_0.95.txt`: 1 + 10 slots, fleet 14,
   pass 416 s). That is an upper bound: the shift (a 47.5 m radial slide at each sweep end) was not checked for
   separation, timing or the fence, and the schedule has no pass parity to carry it.
4. **A stem to the near edge** (pivot at x = −500): never better than the gate pivot at the spacing chosen. It
   covered more only at R_COMM 50 with spacing 0.8 (39.2 % against 31.9 %).

**Start-up cost:** `design_start` takes 570 s at R_COMM 50 and 237 s at 100 on this Mac, band search included
(`start_choice_fast.txt`; B13 measured about 2.5 min for the band alone at R_COMM 50). It runs once per process (memoised); in `uavsim` that is wall time before the first take-off.

### Twin (seeds 1–5, fleet 24, varied take-offs; `table_twin.md`, records `twin/`, band records B13's `batch_d470922`)

| R_COMM | profile | line | sites found mean (min–max) | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | fence margin (m) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|---|
| 50 | baseline | band | 5.00 (3–6) | 3.00 | 0.829 | 25.01 | 1174.4 | 27.76 | 0 |
| 50 | baseline | **pivot** | **6.80 (6–8)** | **4.60** | 0.869 | 25.00 | 1174.6 | 27.36 | 0 |
| 50 | fail1 | band | 4.80 (3–6) | 2.40 | 0.781 | 25.01 | 1174.4 | 27.76 | 0 |
| 50 | fail1 | **pivot** | **6.80 (6–8)** | **3.40** | 0.775 | 25.00 | 1174.6 | 27.36 | 0 |
| 100 | baseline | band | 5.60 (4–7) | 2.80 | 0.908 | 23.77 | 1174.6 | 27.76 | 0 |
| 100 | baseline | **pivot** | **7.80 (5–10)** | **7.60** | 0.939 | 24.35 | 1174.6 | 27.31 | 0 |
| 100 | fail1 | band | 4.40 (2–6) | 2.80 | 0.906 | 23.77 | 1174.6 | 27.76 | 0 |
| 100 | fail1 | **pivot** | **7.80 (5–10)** | **6.80** | 0.911 | 24.29 | 1174.6 | 27.31 | 0 |

- **Paired by seed**, the pivot finds more on 17 of 20 flights and the same on 3 (seed 3: R_COMM 50 both profiles,
  R_COMM 100 undisturbed); it is never worse. Seed 1 at R_COMM 100 (`site_reach.py`): 5 sites lie under its
  cameras, 5 were found, all inside 10 s.
- **0 hard-constraint events in 20 flights.** The closest pair stays above R_SAFE 20 m everywhere (24.29 m at the
  lowest). The longest sortie is 1174.6 s against the 1200 s limit. The fence margin is at least 27.31 m.
- Every flight ends with drones on open-ground spots, as on the band (the `all_home` count is false on both; 07 D214's
  H4 is not judged here).
- **What it misses:** at R_COMM 100 the 0.7 sweep leaves the near flanks (x < −300, |y| > 250) and the far corners
  uncovered. None of the 5 sites outside the line on seed 1 was found. As in B13, the outer search's spares cannot
  launch while the line rotates (07 D223), and fleet 22 leaves only 2 spares.

**Re-fly on the merged tree** (`210396a`: the pivot plus `main`'s D225 lane fix; `table_twin_210396a.md`, records
`twin_210396a/`), against `main`'s band with D225 (B13's `lanes_c8047fa`), seeds 1–5:

- **R_COMM 50:** sites 5.40 → **7.20** for both `baseline` and `fail1`; inside 10 s 3.00 → 4.40 and 2.40 → 3.20.
- **R_COMM 100:** sites 5.80 → **7.80** for both profiles; inside 10 s 2.80 → 7.60 and 2.40 → 6.80.
- **Paired by seed:** more on 16 of 20 flights, the same on 4 (seed 3 in all four cells), never worse.
- **Safety:** 0 hard-constraint events in 20 flights; closest pair ≥ 24.29 m.
- **Against the first pivot batch:** D225 adds 0.4 sites at R_COMM 50 and changes nothing at 100. The route to the
  mast at R_COMM 50 falls 0.869 → 0.843 (`baseline`) and 0.775 → 0.750 (`fail1`), as more outer-search drones fly out
  of range. Against the band (0.816 / 0.754) it is higher undisturbed and slightly lower under `fail1` (0.750); on
  `main`'s current code (`29d5e8a` against `roll_66f9f91`, below) it is higher in both: 0.827 / 0.771 against
  0.776 / 0.750 over seeds 1–10. (Corrected after the review: this line first said "still above the band's 0.816 and
  0.754".)

### Recommendation

(Rewritten 2026-11-24 after the review, against `main`'s current band, 07 D226/D227; follow-ups F1–F5 of `## Review`.)

**Fly the pivot instead of the band on 1 km.** Twin, fleet 24, varied take-offs. The pivot is on `29d5e8a` (seeds 1–5)
and `3c8aabf` (seeds 6–10; the same code). The band is `main`'s with D226/D227 (`roll_66f9f91`). Every flight is
recomputed from its raw logs (`eval_results/b14_followups_20261124/recompute_f1_f2.txt`):

| R_COMM | seeds | profile | sites found, band → pivot | inside 10 s, band → pivot | route to the mast, band → pivot | pivot worse on a seed |
|---|---|---|---|---|---|---|
| 50 | 1–10 | baseline | 7.80 → **8.60** | 3.50 → **5.50** | 0.776 → 0.827 | 2 of 10 (seeds 3, 5) |
| 50 | 1–10 | fail1 | 7.20 → **8.50** | 3.30 → **5.00** | 0.750 → 0.771 | 1 of 10 (seed 3) |
| 100 | 1–5 | baseline | 6.20 → **8.40** | 2.80 → **7.80** | 0.874 → 0.932 | none |
| 100 | 1–5 | fail1 | 6.00 → **7.80** | 2.40 → **6.80** | 0.817 → 0.911 | none |

- **Hard constraints:** 0 events in 80 pivot flights, closest pair ≥ 24.29 m, longest sortie 1174.6 s.
- **R_COMM 50, seeds 6–10 (F1):** never worse on a seed.
- **The widest sweep at R_COMM 100 (F2, `twin_wide_3c8aabf/`):** ±84.4°, fleet 17, so 7 spares. Sites 8.40 / 9.00, but
  inside 10 s 5.40 / 4.80 and route to the mast 0.873 / 0.829, against the chosen ±59° line's 7.80 / 6.80 and
  0.932 / 0.911.
  - The spares find more under `fail1` (+1.2 sites), but reports inside 10 s fall by 2.0–2.4 and connectivity by 6–8
    points.
  - Both criteria weigh 25 %, so choosing by covered area stays: no design change.
- **Start-up (F3, built):** the `uavsim` runner now builds the schedule before `t_start`. Before that, the second build
  after `t_start` cost 215 s wall at R_COMM 50, while the simulation ran on. The start choice is also kept on disk: a
  warm start takes 40 s at R_COMM 50 (420 s cold) and 3.7 s at 100 (182 s cold), with the same line
  (`eval_results/b14_followups_20261124/start_cache_v2.txt`).
- **The `uavsim` flight (F4):** `docs/FLIGHTS_PENDING.md` row 0b, flown when B14 merges.

Next levers, by expected gain:

1. **Gapped rays at R_COMM 100** (`SPACINGS` "hop": 68.7 % in one pass with fleet 14, so 10 spares). This is the cheap
   half of the half-spacing shift. **Taken (B14-2):** see `## Follow-ups after the review`.
2. **The half-spacing shift at R_COMM 100:** up to 88 % of the area (estimate), fleet 14. It needs pass parity in the
   schedule and its own checks.
3. **The outer search beside the pivot:** brief B15's ground, not this brief's.

### Not done

- **Not flown in `uavsim`.** Separation, timing, take-off and landing are proven only there.
- `relay_loss`, `fail3`, bit errors and live parameter changes were not flown on the pivot. A live R_COMM or R_SAFE
  change keeps the pivot shape key (`design(inp)` with the new values); not tested in a flight.
- The emergency sweep turn (07 D154) on a pivot line: hook built (`gcs._first_over`), not flown.
- The half-spacing shift, two lines, and a mix with the band: not built.
- The console's map does not draw a pivot's swept area (it reads `sweep_band`); the panel summary says "pivot line".
- Twin start-up adds 4–10 min of CPU per flight at R_COMM 50.

## Review

Reviewer: a fresh session, 2026-11-24 (CLAUDE.md §8). **Verdict: accepted with follow-ups.** Twin and analyser only:
**nothing here has flown in `uavsim`**. Evidence: `eval_results/b14_review_20261124/` (README there).

### What was re-run

1. **`main` merged in** (`7385a36`, `origin/main` `a20e115`: 07 D226/D227 change the outer search in `residual.py`). One
   conflict, in `docs/07` (main's D226/D227 kept, B14-1 after them). `pytest` on `test_pivot`, `test_sweep_band`,
   `test_residual*`, `test_formation*`, `test_no_hardcode`, `test_fairplay`: **197 passed** on the merge.
2. **Twin tables recomputed** from the records and from the raw `events.jsonl` / `judge.jsonl` of every pivot flight,
   with no project code (`recompute.py`): **0 disagreements in 60 pivot flights** (3 batches × 20). The worker's tables
   `table_twin.md` and `table_twin_210396a.md` are right digit for digit. Band rows are from B13's records only (their raw
   logs were not on disk).
3. **Two flights re-flown** from `210396a` in a clean worktree (R_COMM 100 `baseline` s1, R_COMM 50 `fail1` s5):
   **every metric identical**.
4. **Hard constraints in the records:** 0 collisions, 0 pairs below R_SAFE, 0 fence exits, 0 flat batteries, 0 sorties
   over 1200 s in all 60 pivot flights; closest pair ≥ 24.29 m, longest sortie 1174.6 s, fence margin ≥ 27.31 m. The twin
   logs no poses, so separation is the twin's own `min_sep` and cannot be recomputed from a pose log here: in `uavsim` it
   can, and must be.
5. **Geometry, sampled independently** (`geometry.py`, 20 001 sweep positions, 300 slide starts each):
   - no slot moves faster than the tip: largest slot/tip speed ratio 1.0003 / 1.0002, which is sampling noise;
   - the tip stays at least a half lane (26.47 m) inside the area;
   - a slide flown on the clock peaks at **7.63 m/s (R_COMM 50) and 8.19 m/s (100)** against the 9.09 m/s limit.
     formation's 9.09 is a bound: it adds the fastest slot's speed to the slide's peak at different instants;
   - closest pair 36.27 / 34.50 m at rest and during a slide;
   - the inner ray slots fly up to 58 m west of the area over the open ground by the GCS, inside the fence. That is by
     design, not a fault.
6. **The diff:**
   - **No hardcoding:** the only constants in `pivot.py` are search grids and resolutions; every world value comes from
     `ChainInputs`, and the audit passes.
   - **Fair play:** `pivot.py` imports only `formation` and numpy, and the audit passes.
   - **One logic for every area:** `fit_partial` is reached only where `flies(inp)` is false, and
     `test_the_500m_world_keeps_todays_line` passes (not re-measured at 500 m: 1 km only, per the user).
   - The hooks in `residual.py` (7 lines) and `gcs.py` (7 lines) are minimal and correct: `uncovered` inverts
     `covered_xy` as the band path does, and `_first_over` returns before the straight-line test.

### The decisive check: the batch on `main`'s current outer search

`main`'s 07 D226/D227 lift the band a lot (seeds 1–5: 7.60 / 6.80 at R_COMM 50, 6.20 / 6.00 at 100, against 5.40 / 5.80
before). The worker's comparisons are against older band code, so I flew the 20 flights on the merged tree `29d5e8a`
(`fly_batch.sh twin_29d5e8a`). Twin, seeds 1–5, fleet 24, `uavsim_forest_1000`, against `roll_66f9f91`:

| R_COMM | profile | band (D226/D227) sites / inside 10 s / route to the mast | **pivot `29d5e8a`** | sites paired by seed (pivot − band) | hard-constraint events |
|---|---|---|---|---|---|
| 50 | baseline | 7.60 / 3.00 / 0.751 | **8.20 / 4.40 / 0.827** | +4 +1 −1 +1 −2 (worse on 2 of 5) | 0 / 0 |
| 50 | fail1 | 6.80 / 2.60 / 0.697 | **8.00 / 3.40 / 0.723** | +4 +1 −1 +1 +1 (worse on 1) | 0 / 0 |
| 100 | baseline | 6.20 / 2.80 / 0.874 | **8.40 / 7.80 / 0.932** | +4 +3 0 +2 +2 | 0 / 0 |
| 100 | fail1 | 6.00 / 2.40 / 0.817 | **7.80 / 6.80 / 0.911** | +2 +3 0 +2 +2 | 0 / 0 |

- **R_COMM 100: a clear win.** +1.8 to +2.2 sites, never worse on a seed. Reports inside 10 s are +4.4 to +5.0, the
  largest gain on any 25 % criterion this month.
- **R_COMM 50: a win on the mean, not on every seed.** +0.6 / +1.2 sites; the paired spread (sd 2.3 / 1.8) is as large as
  the gain. On seeds 3 and 5 the band's rolling outer search finds 1–2 more.
- **Inside 10 s and route to the mast are better in all four cells** (inside 10 s worse on no seed). The closest pair is
  higher too (25.00 / 24.29 m against 23.35 / 23.77 m).
- So the worker's claim "never worse on a seed" holds against the bands it was flown against (`batch_d470922`,
  `lanes_c8047fa`). It no longer holds against `main`'s current band at R_COMM 50 (3 of 10 flights worse).

### Findings

1. **(fixed by the reviewer, `29d5e8a`)** `pivot.build` set `axis=0, sign=1.0` for every area, and
   `formation.departure_track` reads both, so take-offs leave the apron along that axis. That is right only for a GCS west
   of the area. It now takes both from `formation._frame`. This is neutral on 1 km (`_frame` gives `(0, 1.0)` there): 19
   tests passed, and the merged batch flew it.
2. **The Result's comparison is out of date.** Its tables are right for the code they name, but `main`'s band has
   moved: on the current code the gain at R_COMM 50 is +0.6 / +1.2 sites (see the table above), not +1.8.
3. **One wrong sentence:** "still above the band's 0.816 and 0.754". The pivot's `fail1` route to the mast at
   R_COMM 50 was 0.750, below 0.754, on `210396a`. On `29d5e8a` it is 0.723 against the band's 0.697.
4. **The designer picks by covered area, a stand-in** (07 D90). At R_COMM 100 it takes the ±59° sweep (fleet 22: 2
   spares) over the ±84° one (55.3 %, fleet 17: 7 spares). With D226's rolling pieces, spares now find sites: seed 1
   at R_COMM 100 falls from 8 to 5 when `fail1` takes a drone. Nobody has flown whether the wider sweep plus 7 spares
   finds more. This is not a reason to reject: the chosen line wins every cell at R_COMM 100.
5. **Start-up: 570 s at R_COMM 50 and 237 s at 100** (worker's measurement, `start_choice_fast.txt`; the twin flights
   here took 985–1323 s wall at R_COMM 50 against 393–812 s at 100). In `uavsim` this is wall time before the first
   take-off. If the organisers' clock or the runner starts the mission first, it is lost search time. It must be measured
   or removed before the `uavsim` flight.
6. **Not flown on the pivot:** `relay_loss`, `fail3`, bit errors, live parameter changes, the emergency turn (07 D154).
   The Result says so.

### Judging the worker's choices

- **Gapless rays only:** right. Gapped rays gain ≤ 1.6 points in one pass and leave whole rings unseen inside the swept
  area.
- **The pivot at the gate:** right. A stem wins only at spacing 0.8, where the designer would not choose it anyway.
- **`DESIGN_THETAS` reduced to 1.0–0.6:** adequate. The analyser shows the 0.7 cliff (16 slots → 12 at 0.75) inside the
  grid; a finer step between 0.70 and 0.75 could add at most about a point of coverage.
- **Choosing by coverage:** acceptable for now, see finding 4.
- **Gates:** none is wrong; the work met the brief.

### Follow-ups

- **F1 (B14 worker, before the merge decision):** fly R_COMM 50, seeds 6–10, `baseline` and `fail1`, on `29d5e8a`, against
  `roll_66f9f91` seeds 6–10 (records exist), so that the R_COMM 50 comparison has 10 pairs. Twin only.
- **F2 (B14 worker):** one probe at R_COMM 100 with the widest sweep (key `(0, 0, 0, 1.0)`, fleet 17) on seeds 1–5,
  `baseline` and `fail1`. If it finds more, choose by line + outer search, not by area alone. Twin only.
- **F3 (whoever merges B14; B05 to fly):** measure `design_start`'s wall time inside the `uavsim` runner on the
  workstation, and make sure no mission time is spent waiting on it (cache the chosen inputs to disk keyed by the
  manifest and parameters, or compute before the clock starts). Before the flight below.
- **F4 (at merge, `docs/FLIGHTS_PENDING.md`):** one `uavsim` flight on the 1 km world: fleet 24, R_COMM 50,
  undisturbed, the console's conveyor start. Judge it with `tools/uavsim_bag_check.py --r-safe 20 --t-max-s 1200` and
  `tools/uavsim_pad_check.py --events`. It shows the shortening ray's separation and tracking on ArduCopter (slides
  planned up to the 9.09 m/s bound, simulated peak 7.6 m/s), the tip turning along the edges, take-offs on a 74 s
  period, and the start-up time (F3).
- **F5 (the B14 worker, at merge):** rewrite the Result's recommendation against the table above. The console map does
  not draw a pivot's swept area: a cosmetic item, left out (00 §6).

**Merge:** not merged into `main`. B15 and B16 are judged on the same table first. On today's numbers the pivot is the
line to beat: it gains at both ranges and on every criterion measured, by a wide margin at R_COMM 100.

## Follow-ups after the review

2026-11-24, done in a session started from the reviewer's, at the user's request ("all f have to be completed, then
make results better"). Twin and analyser only; **`uavsim`: not flown.** Evidence: `eval_results/b14_followups_20261124/`
(README there). Every table below is recomputed from the raw logs.

- **F1 done.** R_COMM 50, seeds 6–10 on `3c8aabf`: 10 / 8 / 10 / 9 / 8 sites against the band's 9 / 7 / 10 / 7 / 7
  undisturbed, never worse. Seeds 1–10 are in the Recommendation's table.
- **F2 done: no design change from it.** The widest sweep at R_COMM 100 finds as many undisturbed (8.40) and more under
  `fail1` (9.00 against 7.80). It loses 2.0–2.4 reports inside 10 s and 6–8 points of route to the mast.
- **F3 done** (`6b996f9`, test `test_the_schedule_is_built_before_any_drone_connects`, `tests/test_design_cache.py`).
  - Before the fix, the `uavsim` runner built the schedule once in the GCS (before `connect()`), then again in
    `_attach_conveyor` *after* `t_start`. At R_COMM 50 the second build took 215 s wall (the memo did not hold), while
    the simulation ran on.
  - Now the runner builds the schedule first, before the feed starts or any drone connects. `design_start`'s choice is
    also kept in process and on disk (`$CDAWN_DESIGN_CACHE` or `runs/design_cache/`), keyed by the inputs and the
    designer's source, and read back only if the stored inputs match exactly.
  - Cold → warm: 399 → 40 s at R_COMM 50 and 182 → 3.7 s at 100, with the same chain, timing and inputs.
- **F4 done:** `docs/FLIGHTS_PENDING.md` row 0b.
- **F5 done:** the Recommendation is rewritten and the wrong route-to-the-mast sentence corrected.
- **Improvement, B14-2 (`c3989b1`): the designer also tries gapped rays.** Where the radio spacing is longer than the
  camera lane (R_COMM 100 on 1 km: 95 m against 53 m) it can space ray slots a full hop apart. The rings between them
  go unseen in one pass, but the line needs 14 drones instead of 22, so 10 spares fly the outer search. It still takes
  the shape that covers most of the area (68.7 % against 67.1 %). R_COMM 50 is unchanged (same hash).
  Twin, R_COMM 100, seeds 1–5, fleet 24:

| R_COMM 100 | band (`main`, D226/D227) | pivot, gapless (`29d5e8a`) | **pivot, gapped (B14-2)** |
|---|---|---|---|
| sites found, baseline / fail1 | 6.20 / 6.00 | 8.40 / 7.80 | **9.80 / 9.80** (min 9) |
| inside 10 s | 2.80 / 2.40 | 7.80 / 6.80 | **7.80 / 6.20** |
| route to the mast | 0.874 / 0.817 | 0.932 / 0.911 | 0.792 / 0.740 |
| closest pair (m) | 23.77 | 24.29 | 22.77 |
| hard-constraint events | 0 | 0 | **0** (10 flights) |

  The probe flew on `3c8aabf` with the designer limited to gapped rays. Three flights re-flown on `c3989b1` through the
  real designer are identical to their records (`refly_c3989b1/`).
  - The cost is route to the mast, 14–17 points lower: more drones fly outside the radio's reach. Reports inside 10 s
    hold undisturbed.
  - What would change it is in 07 B14-2.
  - In `uavsim` the 95 m hops stand at 0.95 of R_COMM: row 0b flies R_COMM 50, so a gapped-ray flight at R_COMM 100
    is owed before this is a `uavsim` claim.
- **Next lever, not built:** the half-hop shift on alternate passes (08 I42; 88 % of the area, analyser estimate). With
  9.80 of 10 sites already found in the twin, its gain is small; the B14 line should fly in `uavsim` first.
- **Not merged:** `main`'s 07 D228 (landing spots two separations apart, `126428b`) came after these flights. It is
  for the merge, with B15 and B16 judged on the same table.

## B14-3 and B14-4: late reports, faults, the 20-seed table

2026-11-24, branch `b14-reports` (cut from `5439ba7`; not merged). Twin only, fleet 24; **`uavsim`: not flown**.
Evidence: `eval_results/b14_reports_20261124/` (README there). Every table is recomputed from the raw logs. **The
branch's code equals `5439ba7`:** B14-4's motion change was flown, rejected and reverted, so the `uavsim` flight of
row 0b needs no restart for it.

- **Late reports (B14-3, nothing built).**
  - Undisturbed, every late report is an outer-search drone with no route to the GCS when it sees the site:
    - R_COMM 50, seeds 1–10: 31 of 31 late reports, median wait 342 s.
    - R_COMM 100, gapped ray, seeds 1–5: 10 of 10, median wait 185 s.
  - Under `fail1`, line drones cut off outboard of the lost drone add 5 (R_COMM 50) and 7 (100).
  - Away from the apron those outer-search drones have a route 0–4.5 % (R_COMM 50) and 5–15 % (100) of their search
    time. A report leaves the second a route exists, so no reporting-side fix exists.
  - Fixes that move drones are in 08 I43 (keep the outer search in reach) and I44 (close a hole).
  - I44's "outboard drones hold one step" is blocked by messaging: the drones that must hold are the ones the hole
    cuts off from the GCS.
- **Faults (task 2, 40 flights, 0 hard-constraint events).** Change against the undisturbed seeds, R_COMM 50 / 100:

| profile | sites found | reports inside 10 s | recovery |
|---|---|---|---|
| `ber_1e-4` | identical | identical | — |
| `gcs_outage` | +0.2 / 0.0 | −0.2 / −0.4 | — |
| `fail3` | −1.2 / −0.2 | −1.2 / −1.2 | 07 D121: 6 of 15 losses never recovered at R_COMM 50 |
| `relay_loss` | 0.0 / −0.2 | **−1.6 / −2.8** | the ray reconnects only after 760–929 s, when the hole has ridden out |

  No bridge ever flies on the pivot line. At the 0.95 R hop, a spare one separation above the slot is 53.7 m / 98.2 m
  from its neighbours, against a 47.5 / 95 m reach.
- **B14-4, rejected (`be7de96`, reverted in `3d9b2d6`).** A spare took over a switched-off drone's entry and flew
  07 D195's checked rejoin onto the empty slot.
  - It reconnected the line 144–285 s after a `relay_loss` and raised reports inside 10 s (+1.2 / +1.8 under
    `relay_loss`).
  - It lowered sites found at R_COMM 50: −0.40 under `fail1` over 20 seeds, −1.4 under `relay_loss`. The spare it
    takes is an outer-search drone.
  - It exposed one pair at 17.18 m, at an open-ground landing spot next to an outer-search take-off. The same
    encounter was 23.17 m without the change; `main`'s 07 D228 is not on this branch. A retry is 08 I45.
- **20-seed table (task 3), pivot (`5439ba7`) against `main`'s band (`66f9f91`), paired by seed:**

| R_COMM | profile | sites found band → pivot (worse on) | inside 10 s band → pivot (worse on) | route to the mast | hard-constraint events |
|---|---|---|---|---|---|
| 50 | baseline | 7.90 → **8.75** (4 of 20) | 3.65 → **5.50** (0) | 0.788 → 0.827 | 0 / 0 |
| 50 | fail1 | 7.00 → **8.25** (2) | 3.50 → **5.05** (0) | 0.760 → 0.769 | 0 / 0 |
| 100 | baseline | 6.55 → **9.55** (0) | 3.40 → **7.15** (0) | 0.874 → 0.792 | 0 / 0 |
| 100 | fail1 | 6.40 → **9.50** (0) | 3.25 → **6.35** (0) | 0.838 → 0.756 | 0 / 0 |

  Closest pair 22.71 m (pivot) and 23.35 m (band); longest sortie 1174.6 s on both sides. G2 (≥ 95 % of reports
  inside 10 s) is missed: 63 % / 61 % at R_COMM 50 and 75 % / 67 % at R_COMM 100 (baseline / `fail1`).

## B14-5: takeover version 2 (08 I45), killed after two fixes

2026-11-25, branch `b14-takeover2` (cut from `b14-reports`, `main` merged in for 07 D228; not merged). **Twin only;
`uavsim`: not flown.** Evidence: `eval_results/b14_takeover2_20261125/` (README there). Every table is recomputed from
the raw logs by `gate_table.py`, against `5439ba7` (the code under the `uavsim` flights), paired by seed. The takeover
is behind `policy.takeover`, **off by default; the kill leaves it off**, so the branch flies as before.

- **Built (07 D233).** A drone switched off on station is known down, so a spare takes over its entry as 07 D195's checked
  rejoin and flies it to its end on the search layer. v1's two faults addressed:
  - (a) the outer search gets first call: the takeover is planned after it in each GCS cycle, books its take-off no
    further ahead than an outer piece, takes only a spare holding no outer-search order, and frees 07 D213's reserved
    spare while it flies (fix 1, `9211407`); fix 2 (`d955a9e`) also waits while an outer piece is ready for a drone.
  - (b) separation: with 07 D228 merged, v1's 17.18 m case (R_COMM 100 `fail3` seed 3) is 23.61 m; no takeover drone
    came closer than 25.00 m to another airborne drone in take-off, rejoin or the flight home, in any flight.
- **Gate, fix 1** (`gate_s1-10.md`, `gate_s11-20.md`; 120 flights). Seeds 1–10 passed everything but R_COMM 50
  reconnect; fresh seeds 11–20 failed sites at R_COMM 50:

| seeds | R_COMM | sites found per flight, relay_loss / fail1 / fail3 | inside 10 s, relay_loss | link-loss reconnect, relay_loss (median) | hard-constraint events |
|---|---|---|---|---|---|
| 1–10 | 50 | 8.50 → 8.40 / 8.50 → 8.40 / 7.80 → 7.80 | 3.10 → 4.00 | 892 → 880 s (4 of 10 taken over: 238–417 s) | 0 |
| 1–10 | 100 | 9.70 → 9.80 / 9.80 → 9.80 / 9.70 → 9.50 | 5.30 → 6.70 | 817 → 82 s | 0 |
| 11–20 | 50 | **8.90 → 7.60** (worse on 5 of 10) / 8.00 → 7.90 / 6.60 → 6.60 | 4.10 → 4.60 | 894 → 626 s | 0 |
| 11–20 | 100 | 9.20 → 9.30 / 9.20 → 9.30 / 9.00 → 9.00 | 4.90 → 6.30 | 845 → 148 s | 0 |

- **Gate, fix 2** (`gate_fix2_s*.md`; 66 flights, stopped at the kill): R_COMM 50 `relay_loss` sites 8.50 → 8.30
  (seeds 1–10) and **8.90 → 7.60** (11–20); R_COMM 100 as fix 1. 0 hard-constraint events.
- **Identity:** 20 undisturbed flights (R_COMM 50 and 100, seeds 1–10) event-identical with the switch on and off.
- **Why R_COMM 50 fails.** The apron gives an outer piece a clear take-off a few times a flight, from one pad at a time
  (about 865, 1224, 1817 s). A takeover at 853–889 s takes a drone idle then whose pad holds a later window (seed 11: the
  1224 s piece, which reported five sites, never flew; 9 → 4). Neither fix sees that future need. A rule that did (no
  takeover while an outer piece lands and could fly again before the takeover is down) would also remove nearly every
  takeover at R_COMM 100 before about 1300 s, where the takeover costs no sites.
- **Kill met** (two failed fixes, 2026-11-25 20:50 IST): result in 08 I45. No `uavsim` flight queued. What would
  reopen it: the takeover only where the outer search has no piece left to fly in the takeover's span, flown first at
  R_COMM 100 (twin, fix 1: sites held at both seed sets, reports inside 10 s +1.4, reconnect 817 → 82 s and 845 → 148 s).

## B14-6: takeover version 3 (08 I45), gate passed in the twin

2026-11-26, branch `b14-takeover3` (cut from `b14-takeover2`, `b14-pivot-line` merged for 07 D232; not merged). **Twin
only; `uavsim`: not flown** (queued: `docs/FLIGHTS_PENDING.md` row 0c). Evidence: `eval_results/b14_takeover3_20261125/`
(README there). Every table is recomputed from the raw logs by that folder's `gate_table.py`, paired by seed. The takeover
stays behind `policy.takeover`, **off by default**.

- **Rule (07 D234).** The brief's rule (only a spare the outer search never assigns a piece to) allows no takeover at
  either range: the outer search has no fixed assignment and gives a piece to every spare (twin, `5439ba7`: uav_18–23 at
  R_COMM 50, uav_14–23 at R_COMM 100; `outer_spares.txt`). Built instead: with an outer search, a takeover takes a spare
  only while the free spares number at least its own drone + 07 D213's bridge reserve + `policy.takeover_outer_spares`
  (1), highest sysid first (the spare the outer search tries last). It counts drones; no evaluator value is in it.
  `59239f8` flew it as a bare 3; `32a07ba` writes the sum from two role constants and the policy key (same flights).
- **Gate: switch on against switch off on `59239f8`, seeds 1–20, 240 flights** (`gate_on_off_59239f8.md`; same code, so
  07 D228 and D232 drop out):

| R_COMM | profile | sites found off → on (worse / better) | inside 10 s off → on (worse / better) | reconnect after a lost link drone, median off → on | takeovers | hard-constraint events off / on |
|---|---|---|---|---|---|---|
| 50 | fail1 | 8.25 → 8.25 (0 / 0) | 5.05 → 5.05 (0 / 0) | 440 → 440 s | 0 | 0 / 0 |
| 50 | fail3 | 7.20 → 7.20 (0 / 0) | 4.40 → 4.40 (0 / 0) | 724 → 724 s | 0 | 0 / 0 |
| 50 | relay_loss | 8.65 → 8.65 (0 / 0) | 3.55 → 3.55 (0 / 0) | 894 → 894 s | 0 | 0 / 0 |
| 100 | fail1 | 9.50 → 9.55 (0 / 1) | 6.35 → 6.75 (0 / 4) | 530 → 107 s | 9 | 0 / 0 |
| 100 | fail3 | 9.35 → 9.25 (2 / 0) | 5.85 → 6.30 (0 / 5) | 653 → 359 s | 15 | 0 / 0 |
| 100 | relay_loss | 9.45 → 9.50 (0 / 1) | 5.10 → 6.40 (0 / 12) | 832 → 96 s | 15 | 0 / 0 |

- **Against `5439ba7`** (`gate_vs_5439ba7.md`, the code under the `uavsim` flights): the same, except R_COMM 50
  relay_loss 8.70 → 8.65 sites and 3.60 → 3.55 inside 10 s, both from seed 4 (9/3 → 8/2), which the switch-off flight on
  `59239f8` loses too: the merged code, not the takeover.
- **What the takeover costs:** 1 site on 2 of 20 R_COMM 100 `fail3` seeds (4 and 9; 0.10 per flight, inside the gate's
  0.2). It took uav_22, the drone that flies the outer search's second-round piece (07 D226) at 1128–1148 s with the
  switch off; that piece waited for uav_23 (1234 s) and one site went unreported.
- **Separation:** no takeover drone closer than 25.00 m to another airborne drone in take-off, on its entry or home (39
  takeovers, each listed); closest pair 22.71 m on both sides (the line's gate at R_COMM 100); longest sortie 1174.6 s.
- **Identity:** 20 undisturbed flights (R_COMM 50 and 100, seeds 1–10) event-identical with the switch on and off; 9
  switch-on flights on `32a07ba` event-identical to `59239f8`'s (7 takeovers among them; `carry_32a07ba.md`).
- **Generality** (`gen_vs_5439ba7.md`, seeds 1–5, fail1 and relay_loss): R_COMM 75 (fleet 24) and fleet 20 at R_COMM
  100: sites unchanged (8.20, 8.40; 9.00, 9.00), 0 hard-constraint events, no takeover: 2–3 spares at R_COMM 75, and with
  fleet 20 all but 0–2 of the 5–6 spares are on outer pieces when the hole opens (`free_spares.txt`, an estimate).
- **Audits:** `python -m pytest -q` passes on `59239f8` and on `32a07ba` (680 passed, 1 skipped each), the hardcode and fair-play audits included.
