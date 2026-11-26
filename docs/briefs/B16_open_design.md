# B16 · Open design: beat the band line on the 1 km forest, any way you can

Status: **done, awaiting review** (worker 2026-11-26, twin only; written 2026-11-24 for a separate worker on branch `b16-open-design`, brought up to date with `main` `9ff166d`, where B13's 1 km work is merged) ·
criteria: the whole score on the scored 1 km world (03 S68, S69, C13): mission completion 25 %, communication (reports
inside 10 s, connectivity) 25 %, relay and roles 20 %, fault recovery 15 %, safety 10 %, innovation 5 % · machine: any
(analyser and twin; no `uavsim` needed).

This brief is deliberately open. Ideate first, then build and measure the idea the numbers favour. If your best idea
fails, write down why and try the next. Two other workers have other directions, so stay off these two:
**B14** (a relay line that pivots about the GCS, branch `b14-pivot-line`) and **B15** (making the outer-search
excursions find more, branch `b15-outer-search`).

## Goal: win

We are competing to win: top 10 at the Stage 2 hand-in on 2026-12-02, top 5 at the finale. Good enough is not the aim;
the best result you can measure is. The project's targets (`docs/02_GOALS_AND_METRICS.md`): **at least 9 of 10 sites
found** (G1) and **at least 95 % of reports inside 10 s** (G2), with **0 hard-constraint events**. Today's twin numbers
on 1 km are 5.6 of 10 sites and about 3 reports inside 10 s, so there is a lot to gain. Aim high, go for the idea with
the biggest expected gain first, and keep a change only if it moves these numbers on the twin table. Report misses
honestly: a target missed is written down as missed.

## Read first

`CLAUDE.md` (§3 rules, §6 git), `docs/briefs/B13_forest_1km.md` (where the 1 km work stands and why),
`docs/00_STRATEGY.md` §4, `docs/08_BACKLOG.md` §7 (I38–I41: options already weighed for 1 km),
`cdawn/autonomy/formation.py` (module docstring), `cdawn/autonomy/residual.py` (module docstring),
`eval_results/km1000_20261123/why_refused.txt` and `table_d470922.md`. Setup: `python -m venv .venv && source
.venv/bin/activate && pip install -r requirements.txt` (or symlink an existing `.venv`).

## The problem in numbers

- **The world:** a 1000 m × 1000 m forest, GCS 115 m west of the edge, 24 drones on 24 pads (one landing and one launch
  per ~74 s at today's apron timing), a 20 min battery, 10 m/s. R_SAFE 20 m and R_COMM 50–100 m are changed by the
  evaluators (read them from `scenarios/params.yaml`).
- **The sites:** 10, which appear between 30 s and 1800 s and stay. A report counts as "inside 10 s" only if it reaches
  the GCS within 10 s of detection, so the finder must be connected through relays (or fly into range that fast).
- **Today's best (twin):** a conveyor line in a band covering 27–28 % of the area, plus excursions carrying finds home.
  5.6 of 10 sites, about 3 inside 10 s, route to the mast 0.86–0.91, **0 hard-constraint events** in 50 flights.
- **The frontier planner:** finds 7.5 of 10 but breaks separation 15–43 times per 10 flights, so it is out.
- **Why the line is small:** its arm folds up to ×10 over a 1 km sweep, and the apron and battery hold the chain to
  about 14 airborne slots.

## Directions to think about (not a list to follow)

Two lines or a line plus a second structure sharing the apron; a band that moves between strips over the mission; drones
that carry reports from searchers to the chain (data mules); searchers tethered to the chain within its 10 s reach;
using the time before 1800 s and after it differently; a different apron rhythm that lets the chain be longer; anything
from the swarm-coverage or relay-chain literature that fits (cite what you use). Rank your ideas by weight of the
criterion × expected gain ÷ days before building one.

## How to measure (so the three workers' results compare)

Twin flights with `eval_results/km1000_20261123/fly.py` (5–25 min each; run several in the background) and the table
with `summarise.py`: `uavsim_forest_1000`, fleet ≤ 24, R_COMM 50 and 100, profiles `baseline` and `fail1`, seeds 1–5
or more. Compare against `table_d470922.md` on the same seeds. Analyser-only estimates are fine for ranking, labelled
"estimate".

## Rules (the ones that matter)

- **Hard constraints are zero-tolerance**: no collision, no pair below R_SAFE, no fence exit, no flat battery, no sortie
  over T_MAX_BATTERY. A design that adds one is out, whatever it finds.
- **One logic for every area**: no `if` on the forest's size and no "1 km mode" key. A new shape is chosen from the
  numbers, as `formation.fit_spacing` and `fit_band` choose. Values come from the manifest, `scenarios/params.yaml` or
  the scenario (`docs/04`).
- **Fair play**: the autonomy sees only its own camera, telemetry, the radio and the manifest; no site positions, no
  ground truth (CLAUDE.md §3 rule 2). Never RTL.
- `python -m pytest -q` passes before you push code. Label every number "twin", "analyser" or "estimate". Nothing is
  proven until it flies in `uavsim`.
- **Git**: work and push only on `b16-open-design`; never push to `main`. Commit often; one line with a prefix such as
  `feat:`; no mention of Claude or AI; no Co-Authored-By line. Decision rows get branch labels (`B16-1`, …); `D#` numbers
  are taken at merge. Evidence goes in `eval_results/b16_<yyyymmdd>/`. Other sessions are working in
  `cdawn/autonomy/residual.py`, `gcs.py` and `conveyor.py`: prefer new modules, keep edits there small, and say so.

## Result (fill in and push)

Worker, 2026-11-26, branch `b16-open-design` (`1f9a512` … `2583ae0`). **Twin only; nothing flown in `uavsim`.**
Evidence: `eval_results/b16_20261126/` (its `README.md` lists every directory, the code each was flown on and what
was not used). New module `cdawn/autonomy/spine.py`; small hooks in `cdawn/twin/sim.py`, `cdawn/autonomy/agent.py`,
`cdawn/autonomy/gcs.py` (one `if` in `step`, `_spine_plan`, three lines in `switch_off`) and `tasks.py` (one field),
all inactive outside `policy.mode: spine` (the conveyor re-flown on `5204547` equals the clean `a27dab6` record metric for
metric, `identity_conveyor/`). Nothing in `residual.py` or `conveyor.py`.

### Ideas, ranked (criterion weight × expected gain ÷ days; estimates unless marked twin)

1. **Spine and crossbar, flown once late** (built, 07 B16-1). A static relay spine from the mast straight into the area
   and a row of searchers hanging off it, sweeping along it; one full crossbar cycle after the last site appears (S12).
   Analyser: connected union 97 % of the area at R_COMM 100, 49 % at 50 (band line 26.7 / 28.2 %). Expected R100
   ~9.7 found / ~9.7 inside 10 s, R50 ~5 / ~5. About 1.5 days. **Twin: 10.0 / 10.0 at R100, 5.0 / 5.0 at R50.**
2. **Early sweep beyond the shape** (built, B16-2): the outermost crossbar searchers sweep the part the shape never reaches
   once, land, and relaunch into it. Expected +2.1 found at R50 (0.45 of the area × 0.46 of the sites appeared by the
   pass), inside 10 s unchanged, nothing at R100. Half a day. **Twin R50: 6.8 found, 5.0 inside 10 s.**
3. **Spares for lost drones** (built, in B16-1): the lost drone flies home on a checked route, a spare takes its station.
   Gain only under a loss. Half a day. **Twin, one loss at 1500–2100 s: see the third table.**
4. Two shifts of the shape for detection latency (a small early spine relaunched into the late one): ~8 % of the sites
   seen earlier (24 % union × ~35 % of sites before 700 s). One day. Not built.
5. Late outer searchers at R50 in place of 4 crossbar searchers: found +2.4, inside 10 s −2.1. Rejected: idea 2 gets the
   found without the loss.
6. A tail of non-rotating searchers beyond the band line's far end: +30 % band at R100 (+0.9 inside 10 s), but they can
   launch only before the line rotates (08 I39), so about +0.45. Rejected (small; B15's files).
7. Leavers land out so the apron only launches (shorter period, longer chain): bounded by the fleet (24 drones per ~58 s,
   +4 slots, no outer search): found −2.8, inside 10 s +0.8. Rejected.
8. Data mules between searchers and the chain: inside 10 s counts from detection (S24), so a mule cannot make a far find
   timely. Rejected.
9. A band that moves (08 I40): each move unwinds and refills the line (~14 steps of 74 s), ≤ +2 inside 10 s, 1–2 days.
   Not chosen: idea 1 dominates it.

### What was built (07 B16-1 … B16-3)

`policy.mode: spine`. **Shape:** spine relays one hop apart (`policy.spine_hop_fraction` 0.9 × R_COMM; the first moved
out until it clears the pads), all hovering still at the search layer; crossbar searchers one lane apart (never wider
than a hop), the root one separation plus a buffer beside the spine; the split between them is the one whose connected
union covers most (no size branch). **Motion:** the crossbar sweeps out to the far edge or the last relay's reach,
climbs one layer gap (R_SAFE + 2 buffers), translates across the spine, comes down and sweeps back. Out and home on the
layers above; launches ordered so no drone passes over one still coming down; every drone lands on its own spot on open
ground beside the area along a lane of its own. **Time:** one sortie per drone; a full cycle starts at 1800 s; the
shape forms as early as the battery allows (each track's energy from `RotorPowerModel`, inside T_MAX less the landing
reserve less 15 s); of the formation times and launch orders that fit, the one connected longest. **Proof on the
schedule** (`spine.check`, before a plan is returned): every airborne pair ≥ R_SAFE + buffer sampled every 0.5 s,
energy, launches one apron cycle apart, fence. **Faults:** a switched-off drone flies home on a route the GCS checks
against every track and hands over the panel's channel (07 D145); a spare takes its station at its own height; one spare
is always kept (`policy.spine_spares` 1). **Early shift** (`policy.spine_early`, on by default after the twin set).
**Fallback:** no plan for the parameters → the conveyor flies. Tests `tests/test_spine.py` (21). Analyser across the
evaluators' parameters (`param_grid.md`): plans at R_COMM 50–100, R_SAFE 20–25 (and 30 at R_COMM 100), T_MAX 15–20 min,
fleets 12–24, closest planned pair ≥ 30 m in every one; **no plan** (the conveyor flies) at R_COMM 40 (no point in the
mast's range clears the pads), R_SAFE 30 at R_COMM 50, T_MAX 10 min.

### Twin results (`uavsim`: not flown)

Fleet 24, seeds 1–5, B13's `fly.py` unchanged; tables by `summarise.py` and `extra_table.py` (`table_b16.md`).

| design | R_COMM | profile | sites found mean (min–max) twin | inside 10 s twin | route to the mast twin | closest pair (m) twin | longest sortie (s) twin | hard-constraint events twin | `uavsim` |
|---|---|---|---|---|---|---|---|---|---|
| band line (conveyor, `a27dab6`) | 50 | baseline | 5.00 (3–6) | 3.00 | 0.829 | 25.01 | 1174.4 | 0 | not flown |
| band line | 50 | fail1 | 4.80 (3–6) | 2.40 | 0.781 | 25.01 | 1174.4 | 0 | not flown |
| band line | 100 | baseline | 5.60 (4–7) | 2.80 | 0.908 | 23.77 | 1174.6 | 0 | not flown |
| band line | 100 | fail1 | 4.40 (2–6) | 2.80 | 0.906 | 23.77 | 1174.6 | 0 | not flown |
| spine (`aba1042`) | 50 | baseline | 5.00 (3–6) | **5.00** | 0.813 | 30.00 | 1049.8 | 0 | not flown |
| spine | 50 | fail1 | 5.00 (3–6) | **5.00** | 0.813 | 30.00 | 1049.8 | 0 | not flown |
| **spine + early** (`b566d3d`, the default now) | 50 | baseline | **6.80 (6–7)** | **5.00** | 0.682 | 30.00 | 1050.2 | 0 | not flown |
| spine + early | 50 | fail1 | **6.80 (6–7)** | **5.00** | 0.679 | 30.00 | 1076.8 | 0 | not flown |
| **spine** (`aba1042`; early plans nothing here) | 100 | baseline | **10.00 (10–10)** | **10.00** | **0.944** | 30.00 | 1131.6 | 0 | not flown |
| spine | 100 | fail1 | **10.00 (10–10)** | **10.00** | **0.944** | 30.00 | 1131.6 | 0 | not flown |

B13's table on seeds 1–10 (`table_d470922.md`, code `d470922`): 5.6 / 3.5 at R_COMM 50 and 5.6 / 3.1 at 100; the band
line on today's code and seeds 1–5 is above.

**`fail1` is not a test of the spine's fault recovery.** Its loss (450–1050 s, a drone airborne then) was injected in
0 of 10 spine flights (nothing airborne yet) and in 2 of 5 with the early shift (both early drones, a spare did their late
work); the band line lost a drone in 10 of 10. The fault test is profile `fail1_late` (07 B16-3, one drone switched off at
1500–2100 s), flown for both designs on the same seeds:

| design | R_COMM | profile | sites found mean (min–max) twin | inside 10 s twin | route to the mast twin | closest pair (m) twin | hard-constraint events twin | `uavsim` |
|---|---|---|---|---|---|---|---|---|
| band line (conveyor, `b566d3d`) | 50 | fail1_late | 5.00 (3–6) | 3.00 | 0.815 | 25.01 | 0 | not flown |
| spine (`aba1042`) | 50 | fail1_late | 5.00 (3–6) | **5.00** | 0.801 | 30.00 | 0 | not flown |
| band line | 100 | fail1_late | 5.40 (4–7) | 2.80 | 0.900 | 23.77 | 0 | not flown |
| spine | 100 | fail1_late | **9.40 (8–10)** | **7.80** | 0.895 | 30.00 | 0 | not flown |

What the spine did with each loss (`late_spine_aba1042/`, events): at R_COMM 100 the lost drone went home and a spare
took its station in 3 of 5 (losses at 1692, 1722, 2063 s; in seed 2 a spine relay, six finds 29–80 s late until the
spare was on station ~100 s after the loss, every site found); in 2 of 5 a crossbar searcher was lost after ~2060 s,
when no spare can reach its next rest point (seed 1: 8 of 10, the lost drone's own find and one from the searcher
outboard of it never delivered; see Not done). At R_COMM 50 two losses were replaced (1692, 1722 s) and three came after
the shape's last sweep (2061–2097 s), so changed nothing. The band line lost a drone in all 10.

Further figures (same records). The cost of searching late is **time to detection**: a site waits on average about
860–1080 s from appearing to being seen, against 290–380 s for the band line; under the time-decayed priority score of
02 §3 (τ 600 s, our grade-A definition, not the organisers') the spine is lower at R_COMM 50 (0.161; 0.184 with the
early shift; band line 0.243) and level at 100 (0.262 against 0.257). Reports are timely when they come: detection →
GCS p95 1.1–1.3 s against 370–410 s.

| design | R_COMM | profile | appearance → detection mean (s) | detection → GCS p95 (s) | priority-weighted score |
|---|---|---|---|---|---|
| band line | 50 | baseline | 321.9 | 387.46 | 0.243 |
| band line | 100 | baseline | 381.1 | 412.22 | 0.257 |
| spine | 50 | baseline | 858.7 | 1.28 | 0.161 |
| spine + early | 50 | baseline | 772.7 | 221.25 | 0.184 |
| spine | 100 | baseline | 1076.3 | 1.11 | 0.262 |

Found and fixed during the work, each on a logged flight (all in `README.md`): a flat battery in both first flights
(time-only sortie limit → energy budget); a spine built far-first left most drones out of range while it formed (route
to the mast 0.77 → 0.94 at R100 with the spine built outward); **R_COMM 50 `fail1` seed 3 found 0 of 10** when the first
relay, then the only drone airborne, was switched off (→ vacate and replace, one spare kept); **one separation violation
(19.97 m, R_SAFE 20)** in an early-shift flight, a spare launching beside an early drone landing (`spine_early_5204547/`,
→ spares checked against the early sorties; that seed re-flown: 0 events).

### Recommendation

**At R_COMM 100 (and 75: analyser union 89 %) fly the spine:** every site found and every report inside 10 s in 10 of 10
twin flights, route to the mast 0.94 (band line 0.91), closest pair 30.0 m, 0 hard-constraint events; G1 and G2 met in
the twin, against 5.6 and 2.8 of 10. **At R_COMM 50 the spine with its early shift** finds more (6.8 against 5.0) and
reports more inside 10 s (5.0 against 3.0) on the same seeds, but routes fewer drones to the mast (0.68 against 0.83),
sees sites later, and is still far from G1 (9) and G2 (95 %): no connected structure of 24 drones reaches the far half
at R_COMM 50 (a 1.1 km chain needs 24 hops of 47.5 m). Choosing between the two by the numbers is one rule (fly the spine
where its connected union exceeds the band line's `covered_fraction`; both analysers exist): not built. The judge's
weighting of time to detection is unknown (00 §5): if it weighs heavily, the band line keeps an edge at R_COMM 50.
**Before relying on it: fly it in `uavsim`.** Separation (planned 30 m, flown 30.0 m in the twin), the 80 m out
layer, take-offs, the landings on open ground and the real-time factor with 21–24 drones airborne at once are proven only
there.

### Not done

- **Not flown in `uavsim`**, and the runner is not wired: the spine plan needs the runner's clock shift (as
  `Schedule.shifted`), the landing spot passed as `land_xy`, `--policy-mode spine`, and a switched-off drone's route
  instead of NAV_LAND where it is. Not written because the runner's tests need `pymavlink` (not in `requirements.txt`)
  and could not run here. The flight that would show it: fleet 24, R_COMM 100, undisturbed, judged by
  `tools/uavsim_bag_check.py --r-safe 20 --t-max-s 1200` and `tools/uavsim_pad_check.py --events`; then one with a
  relay switched off at about 1700 s.
- Nothing flies before about 950–1100 s (the early shift at R_COMM 50 from 160 s): detection latency as above.
- A searcher lost late in the final sweep cannot be replaced in time, and the searchers outboard of it carry their finds
  home but land 90 m from the mast: at R_COMM 100 the chain of landed drones breaks at the lost drone's empty spot
  (106 m), so those finds are never delivered (`fail1_late` R_COMM 100 seed 1: 2 of 10 lost this way). Fix (not built):
  land the crossbar on spots half a row apart so one gap stays in range.
- A replacement relay takes about 100 s from the loss to its station (climb to 80 m, out, down): finds in that window
  wait (seed 2 of `fail1_late` at R_COMM 100: six reports 29–80 s late, every site found).
- Crash-type losses (silent, not switched off) are not detected by the spine GCS (no silence rule); only the panel's
  switch-off is handled. A live change of R_COMM, R_SAFE or T_MAX after the start is not replanned (the plan holds).
- Full `pytest -q` at the repository root stops at collecting `tools/uavsim_apron_test.py` (`pymavlink` missing);
  `pytest -q tests` result in `pytest_step1.txt`.
