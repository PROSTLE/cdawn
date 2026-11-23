# B16 · Open design: beat the band line on the 1 km forest, any way you can

Status: **open** (written 2026-11-24 for a separate worker on branch `b16-open-design`, brought up to date with `main` `9ff166d`, where B13's 1 km work is merged) ·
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

Your ranked ideas (one line each, with the estimate), what you built, the table (twin; `uavsim`: not flown), what you
recommend, and what is not done.
