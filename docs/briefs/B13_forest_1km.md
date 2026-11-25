# B13 · Fly the organisers' 1000 m × 1000 m forest well and safely (branch `forest-1km`)

Status: **merged onto `main` 2026-11-24** (twin only, nothing flown in `uavsim`; not reviewed); follow-up work in progress ·
**the 1 km forest is the scored world** (03 S68, S69, C13: `uavsim`'s author, 2026-11-23 23:59 IST, "the final
evaluation will happen on the 1km by 1km forest region") · the user's top priority to the hand-in (2026-12-02) · plan:
mission completion (25 %) and communication (25 %) on 1 km. No internal freeze or timebox any more (07 D221, the user,
2026-11-24): only the hand-in on 2026-12-02 is fixed. Decisions on this branch were first numbered D220 / D221, then
D221 / D222 after the first rebase; they are **07 D222 / D223** (`main` took D220 and D221). Evidence files and the
earlier commit messages keep the old numbers.

## Why

`uavsim` `d7e9ca8` (2026-11-23, "increased forest size to 1km*1km"; `bad46f6` after it changes only the Gazebo GUI)
makes the forest 1000 m × 1000 m (x, y ∈ [−500, 500]), 1452 trees, the GCS at x = −615 and the pads at x = −624 … −606
(100 m of open ground before the forest, as before). `meity_grand_challenge`'s `params.yaml` is unchanged. This
contradicts QA Q6 of 2026-10-29 (03 S29: "500 m x 500 m … and not 1 km x 1 km"). On it the conveyor designer refuses
every line, and the GCS falls back to the frontier planner (`gcs.py`, `self.turns = None`), which breaks separation in
the twin (below).

Rules the user and the hand-off set (2026-11-23): up to all 24 drones (fleet is team-defined, QA quick reference);
**one logic for every area**: no branch on the forest size and no "1 km mode" key; the designer picks its shape from
the manifest and `params.yaml`, and on 500 m it must pick exactly today's line (check sets event-identical). No
batches at 750 m, one unit test only.

## Why the designer refuses the whole 1 km area (analyser, `eval_results/km1000_20261123/why_refused.txt`)

The line lies along x (east), 1000 m long, and sweeps y over 1000 m; its arm runs from the gate near the mast to the
line's near end. Over a 1 km sweep that reach goes from about 50–110 m (line in front of the gate) to 480–490 m (at the
sweep's ends): ×4.3–10.3, against ×2.4–3.9 on 500 m.

- **R_COMM 100** (hop 80–95 m): the shape passes every distance check, but the folding arm's fastest relay must move
  at 9.39–9.65 m/s at the 6 m/s sweep (×1.56–1.61) against the 9.09 m/s a slot may use (v_max / 1.1): "the slots alone
  move at the vehicle's top speed: no speed left to slide", at every spacing 0.8–0.95.
- **R_COMM 50** (hop 40–47.5 m): at 0.8–0.9 two relays of the folded arm come within 19.1–20.4 m, below R_SAFE +
  buffer 25 m; at 0.95 the shape passes but no point near the gate lets the entering drone wait clear of the pads and
  slots (`entry_point`).
- **Fleet, independently:** the full line needs 19 search slots at R_COMM 100 and 21–25 at 50 (lane 53 m), plus 6–13
  arm relays: 26 or more drones airborne, more than 24 even before rotation spares. So no full-width line exists for
  this apron at any fleet the organisers allow; more drones do not help. A slower sweep (4 m/s would leave the arm
  about 6.4 m/s) lifts the speed limit at R_COMM 100 but not the fleet one (25–26 airborne at fleet 24), so it is not a
  plan on its own either.

## What was built (twin and analyser; code the same in `uavsim`)

1. **Mirror** `scenarios/uavsim_forest_1000.yaml`: extends `uavsim_forest_500.yaml`, overrides only what `d7e9ca8`
   changed (extent ±500, GCS −615, 14.52 stems/ha = 1452 / 100 ha, oak 871 / pine 581); the twin's pads come out at
   x −624 … −606 as their `site.py` says. Not in the console's New run list until the organisers answer.
2. **Sweep band, 07 D222** (`cdawn/autonomy/formation.py`: `ChainInputs.sweep_band`, `fit_band`, the last step of
   `design_start`): when no line flies over the whole area at the live range nor at any higher range (07 D209), the
   line sweeps only a strip of the sweep axis centred on the mast, the width (of `SWEEP_BAND_FRACTIONS` × the span) whose
   line covers most of the area. The geofence stays the whole area and the apron. No size constant, no scenario key:
   on 500 m the band is never reached. The analyser's output names the band.
3. **Residual sweep beyond the band** (`cdawn/autonomy/residual.py` `lanes`): B12's lanes were clamped to the line's
   sweep limits, so the area north and south of a band was never laned; they now reach the area's edge (identical
   with no band).
4. **Earlier rounds of the residual sweep, 07 D223** (`residual.Planner._order_early`): where B12's final round (after
   the last site appears, down by the mission's end) cannot fly every uncovered lane, the same lanes are cut into
   full-battery pieces flown from the start by drones idle on their pads, round after round, each searching what has
   appeared by then; 07 D213's last free spare stays for a bridge. 1 km, R_COMM 100: 19 lanes in 5 pieces (the final
   round alone: 6 of 19, 161.5 s of search per drone). **In practice two pieces fly**, launched before the line's fill
   (14 s / 38 s or 60 s / 82 s): while the line rotates no spare's take-off is clear, because the route check lets any
   later turn move to any spare's pad (07 D99) and every pad is within R_SAFE + buffer of another. Lifting that needs
   the hand-over model to know which spare a moved turn would take: not done (B05's files, freeze).

Analyser on the 1 km mirror, fleet 24 (`tools/conveyor_estimate.py uavsim_forest_1000 --fleet 24`):

| R_COMM | spacing | band | link + search slots | fleet needed | area under the line |
|---|---|---|---|---|---|
| 50 | 0.95 | 0.6 of the span (±300 m) | 7 + 7 | 18 | 28.2 % |
| 100 | 0.8 | 0.5 (±250 m) | 4 + 10 | 18 | 26.7 % |

750 m (unit test only, analyser): a line over the whole area flies at both ranges, so no band; 54.2 % of the area at
R_COMM 50 (fleet 15), 32.2 % at 100 (one search slot, limited by the step timing). Known weakness: the band is tried
only where no whole-area line flies, so a thin whole-area line wins over a wider band there.

## Results

Twin only (CLAUDE.md §3 rule 1). `uavsim` column: **not flown**.

| mode | R_COMM | profile | fleet | flights | sites found mean (min–max) | inside 10 s mean | route to the mast mean | closest pair min (m) | longest sortie max (s) | fence margin min (m) | hard-constraint events | runs not all home |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| conveyor | 50 | baseline | 24 | 10 | 5.60 (3–10) | 3.50 | 0.857 | 25.01 | 1174.6 | 27.75 | 0 | 10 |
| conveyor | 50 | fail1 | 24 | 10 | 5.30 (3–9) | 3.20 | 0.829 | 25.01 | 1174.6 | 27.76 | 0 | 10 |
| conveyor | 50 | relay_loss | 24 | 5 | 4.80 (3–6) | 2.20 | 0.762 | 25.01 | 1174.4 | 27.76 | 0 | 5 |
| conveyor | 100 | baseline | 24 | 10 | 5.60 (4–8) | 3.10 | 0.908 | 23.77 | 1174.6 | 27.75 | 0 | 10 |
| conveyor | 100 | fail1 | 24 | 10 | 4.80 (2–7) | 3.10 | 0.907 | 23.77 | 1174.6 | 27.76 | 0 | 10 |
| conveyor | 100 | relay_loss | 24 | 5 | 4.40 (2–6) | 2.80 | 0.907 | 23.77 | 1174.6 | 27.76 | 0 | 5 |
| frontier | 50 | baseline | 24 | 10 | 7.50 (6–9) | 0.00 | 0.120 | 9.84 | 1121.4 | 15.67 | 43 | 10 |
| frontier | 50 | fail1 | 24 | 10 | 7.40 (5–9) | 0.00 | 0.119 | 10.06 | 1119.0 | 15.92 | 38 | 10 |
| frontier | 100 | baseline | 24 | 10 | 5.50 (1–9) | 0.20 | 0.434 | 8.53 | 1103.2 | 9.89 | 15 | 10 |
| frontier | 100 | fail1 | 24 | 10 | 5.30 (2–9) | 0.50 | 0.440 | 13.70 | 1095.0 | 14.90 | 23 | 10 |

Code `d470922` (band + earlier rounds), fleet 24, seeds 1–10 (`relay_loss` 1–5), varied take-offs; records in
`batch_d470922/`, frontier records in `frontier_runs.jsonl`. "runs not all home": every run ends with drones on their
open-ground spots by design (07 D214's H4 is not judged here). The closest pair 23.77 m at `R_COMM` 100 is above
`R_SAFE` 20 and below the 25 m spacing the line plans (take-off jitter at the gate).

Fleet curve (baseline, seeds 1–5, `fleet_d470922/table.md`): sites found 3.0 / 3.6 / 4.8 at fleet 18 / 20 / 22
(`R_COMM` 50) and 2.8 / 3.8 / 5.8 (100), inside 10 s about 3 at every fleet, 0 hard-constraint events: the line needs
18, so the extra drones are the outer search and the sites follow them.

## The `uavsim` flight that would show it

One flight on the 1 km `uavsim` (after `uavsim up` on `d7e9ca8` or later), fleet 24, `R_COMM` 50, undisturbed, the
console's conveyor start: shows the band line's separation and timing on ArduCopter (closest pair, longest sortie,
fence margin, landings) and the residual excursions' take-offs from a busy apron. Judge with
`tools/uavsim_bag_check.py --r-safe 20 --t-max-s 1200` and `tools/uavsim_pad_check.py --events`. Add it to
`docs/FLIGHTS_PENDING.md` at merge.

## Not done

- **Not flown in `uavsim`.** Separation, timing, take-off and landing are proven only there (CLAUDE.md §3 rule 1).
- **Most of the forest is searched once, late.** The line holds 27–28 % of the area with reports inside 10 s; the rest
  waits for two early full-battery pieces and B12's final round, reported by store-and-forward. More spares cannot fly
  while the line rotates (D223, above). Next step if 1 km is confirmed: let an excursion take a launch slot the line
  hands it (the GCS knows which spare it keeps for a moved turn), or a second band line flown in turn.
- **750 m**: a thin whole-area line (32 % at R_COMM 100) wins over a band, which might cover more; the band is tried only
  where no whole-area line flies (kept so 500 m stays identical).
- **Start-up cost**: refusing the whole 1 km area takes about 2.5 min of analyser time at R_COMM 50 before the band is
  chosen (memoised after). In `uavsim` that is wall time before the first take-off; not measured on the runner.
- Twin drone positions are not judged for "home or on its own named spot" (07 D214's H4) in this batch: the
  `all_home` count includes drones that ended on their open-ground spot by design.

## Merge steps (1 km is confirmed)

1. Ledger: already on `main` (`97a8460`): S68 (the `d7e9ca8` geometry), S69 (the confirmation), C13, CLAUDE.md rules 1
   and 7. Nothing to add; the scenario cites S68.
2. `tools/upstream_pins.json`: `uavsim` pinned to `bad46f6`, the GCS pose and the forest's extent, tree count and
   generator arguments under S68 (done on the branch; `check_upstream.py`: no drift).
3. Rebase on `origin/main`, renumber the branch's `D#` (done once: D222, D223), recheck the B number.
4. 1 km check set (replaces B04's 500 m set, the user's call 2026-11-24): undisturbed, `fail1` and `relay_loss` at
   R_COMM 50 and 100 on `uavsim_forest_1000`, 0 hard-constraint events; `pytest` passes.
5. Defaults: `uavsim_forest_1000` in the console (`DEFAULT_SCENARIO`, New run list), the runner's and the batch's
   `--scenario`, the `uavsim` tools; the console draws their 1452 trees from `../upstream/uavsim` at `bad46f6`
   (done on the branch). `uavsim_forest_500` stays as a regression scenario. CLAUDE.md §5's example commands still say
   `uavsim_forest_500`: for the user to change (a session does not edit CLAUDE.md on another session's request).
6. `docs/FLIGHTS_PENDING.md`: the 1 km flight at the top, on the organisers' new Docker image (2026-11-24), its manifest
   checked against S68, with a real-time-factor check (1452 trees). `docs/STATUS.md`: the 1 km rows.

500 m behaviour: not gated any more (the user, 2026-11-24). Measured anyway before that call: B04's check set identical
on `main` `55bf9c0` and on the band merged (`eval_results/km1000_20261123/check_set_band/`).

## Progress

- 2026-11-24: **07 D228 merged:** outer-search landing spots two separations from every spot taken. 40 twin flights
  `spots_126428b/`: closest pair 25.01 m at R_COMM 50 (was 23.35), sites unchanged, 0 hard-constraint events.

- 2026-11-24: **07 D226 + D227 merged.** Pieces fly again as soon as they are down, until the mission's end (D226; alone it
  ran one battery flat per R_COMM 50 flight, `roll_5f9506b/`), with each metre of climb charged to the battery (D227).
  40 twin flights `roll_66f9f91/`: sites 7.8 / 7.2 (R_COMM 50), 6.9 / 6.6 (100), route to the mast −0.03 to −0.08 against
  D225, closest pair 23.35 m (two pieces landing out on neighbouring spots), 0 hard-constraint events.

- 2026-11-24: **07 D225 merged** (outer-search lanes stop where the line's coverage cuts them). Probe (`launch_probe/`):
  the hand-over filter D224 changed nothing because take-off was not the limit; every early route met a line drone
  inside the band, where B12's lanes crossed it on the search layer. 40 twin flights `lanes_c8047fa/`: sites +0.2 to
  +1.5 per cell, route to the mast −0.01 to −0.06, 0 hard-constraint events. D224 recorded as not kept.

- 2026-11-24: merged onto `main` (rebased on `f33d6fa`, 07 rows D222 / D223). Gate: full `pytest` of `7f72966` 654
  passed, 1 skipped, 2 failed (the organisers' forest tests still expected the 500 m checkout: fixed, 10 of 10 pass);
  slowest test 836.7 s (the console's 1 km start). Fleet curve records in `fleet_d470922/`.

- 2026-11-24: 500 m identity for the band (B04's check set, `main` `55bf9c0` against it merged with `c6f75d8`: 17 of 17
  result files, B04's table and gate item 2 at 50 / 75 / 100 identical; `check_set_band/`). D223 built (`e8cb84b`);
  check set and the 40-flight batch on `d470922` flying.
- 2026-11-23: mirror, refusal analysis, band (07 D222), lanes fix; full suite 623 passed, 1 skipped on `4fed035`
  (`eval_results/km1000_20261123/pytest_4fed035.txt`); frontier fallback batch (40 flights).
