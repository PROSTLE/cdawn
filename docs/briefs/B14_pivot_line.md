# B14 · A relay line that pivots about the GCS: find out whether it covers the 1 km forest

Status: **open** (written 2026-11-24 for a separate worker on branch `b14-pivot-line`, cut from `forest-1km` `7f72966`) ·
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

## Result (fill in and push)

What you tried, the table (twin and analyser columns; `uavsim`: not flown), which checks each variant passed or failed
with the number, what you recommend, and what is not done.
