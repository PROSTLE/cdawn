# B15 · Find more sites beyond the relay line on the 1 km forest

Status: **open** (written 2026-11-24 for a separate worker on branch `b15-outer-search`, brought up to date with `main` `9ff166d`, where B13's 1 km work is merged) ·
criteria: mission completion (25 %), then reports inside 10 s (25 %), on the scored 1 km world (03 S68, S69, C13) ·
machine: any (twin; no `uavsim` needed).

You have a direction and room to ideate. Look at the logs, find where time and drones are wasted, try ideas, keep what
the numbers support. A clear "this does not help, because …" is a useful result too.

## Goal: win

We are competing to win: top 10 at the Stage 2 hand-in on 2026-12-02, top 5 at the finale. Good enough is not the aim;
the best result you can measure is. The project's targets (`docs/02_GOALS_AND_METRICS.md`): **at least 9 of 10 sites
found** (G1) and **at least 95 % of reports inside 10 s** (G2), with **0 hard-constraint events**. Today's twin numbers
on 1 km are 5.6 of 10 sites and about 3 reports inside 10 s, so there is a lot to gain. Aim high, go for the idea with
the biggest expected gain first, and keep a change only if it moves these numbers on the twin table. Report misses
honestly: a target missed is written down as missed.

## Read first

`CLAUDE.md` (§3 rules, §6 git), `docs/briefs/B13_forest_1km.md`, `docs/briefs/B12_search_beyond_the_chain.md`,
`cdawn/autonomy/residual.py` (module docstring; `Planner`, `plan`, `split`, `_order`, `_order_early`), and the twin table
`eval_results/km1000_20261123/table_d470922.md`. Setup: `python -m venv .venv && source .venv/bin/activate && pip
install -r requirements.txt` (or symlink an existing `.venv`).

## Why

On the organisers' 1000 m × 1000 m forest our relay line covers about 28 % of the area. The rest is searched by
excursions (B12, 07 D212/D213/D223): spare drones fly checked routes over the uncovered lanes and carry what they find
home. In the twin this gives 5.6 of 10 sites, about 3 inside 10 s, with 0 hard-constraint events. A frontier planner
finds more (7.5 at R_COMM 50) but breaks separation 15–43 times per 10 flights, so it is no option. Each excursion today
spends a lot of its battery in transit and flies its lanes at 6 m/s.

## Direction (pick, combine, or find better)

- **Faster lanes.** Our test on the organisers' simulator found the marker decodes at 15–20 m height whatever the
  speed (`eval_results/uavsim_w15_20261116/`). Excursion lanes at 8–10 m/s would cover more per battery.
- **Search the edge of the chain first.** A find within about R_COMM + v × (10 s − margins) of a chain drone can still
  reach the GCS inside 10 s (`cdawn/autonomy/relay.py` `tether_band_m`). Lanes there first would turn late finds into
  10 s reports.
- **Less waste per sortie**: transit order, where it hovers to report, where it lands, how lanes are split into pieces.
- **More passes late**: sites appear from 30 s to 1800 s and stay, so a pass after the last appearance sees all of
  them. Use the time from 1800 s to the end better.

Another session is fixing *when* spare drones may launch while the line rotates (the apron, branch `forest-1km`). Leave
that part to it; work on *how much each excursion finds* once it flies. If you need its change, rebase on
`origin/forest-1km`.

## How to measure

Twin flights with `eval_results/km1000_20261123/fly.py` (one flight 5–25 min; run several in the background) and the
table with `summarise.py`. Use `uavsim_forest_1000`, fleet 24, R_COMM 50 and 100, `baseline` and `fail1`, seeds 1–5 or
more, before and after each change on the same seeds.

## Rules (the ones that matter)

- **Hard constraints are zero-tolerance**: no collision, no pair below R_SAFE, no fence exit, no flat battery, no sortie
  over T_MAX_BATTERY. A change that adds one is out, whatever it finds.
- **One logic for every area**: no `if` on the forest's size. New behaviour is chosen from the numbers (area left
  uncovered, battery, range), and values come from the manifest, `scenarios/params.yaml` or the scenario (`docs/04`).
  Policy keys are fine.
- **Fair play**: the autonomy sees only its own camera, telemetry, the radio and the manifest; no site positions, no
  ground truth (CLAUDE.md §3 rule 2). Never RTL.
- `python -m pytest -q` passes before you push code. Label every number "twin". Nothing is proven until `uavsim`.
- **Git**: work and push only on `b15-outer-search`; never push to `main`. Commit often; one line with a prefix such as
  `feat:`; no mention of Claude or AI; no Co-Authored-By line. Decision rows get branch labels (`B15-1`, …); `D#` numbers
  are taken at merge. Evidence goes in `eval_results/b15_<yyyymmdd>/`.

## Result (fill in and push)

What you tried, the before/after table per change (twin; `uavsim`: not flown), what you kept and why, what you dropped
and why, and what is not done.
