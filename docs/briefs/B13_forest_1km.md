# B13 · Fly the organisers' 1000 m × 1000 m forest well and safely (branch `forest-1km`)

Status: **in progress** (2026-11-23, branch `forest-1km`, twin only; nothing flown in `uavsim`) · written by the session
that does the work, from the hand-off of the session watching the organisers' repos (2026-11-23) · plan: mission
completion (25 %) and communication (25 %) on the 1 km world; no `W#` until the organisers say which world is judged.
Merge only if the organisers confirm 1 km (`docs/drafts/organiser_query_1km.md`, not answered); delete the branch if
they keep 500 m. B number: the next free one on `main` on 2026-11-23 (B12 was the last); recheck at merge.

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
2. **Sweep band, 07 D220** (`cdawn/autonomy/formation.py`: `ChainInputs.sweep_band`, `fit_band`, the last step of
   `design_start`): when no line flies over the whole area at the live range nor at any higher range (07 D209), the
   line sweeps only a strip of the sweep axis centred on the mast, the width (of `SWEEP_BAND_FRACTIONS` × the span) whose
   line covers most of the area. The geofence stays the whole area and the apron. No size constant, no scenario key:
   on 500 m the band is never reached. The analyser's output names the band.
3. **Residual sweep beyond the band** (`cdawn/autonomy/residual.py` `lanes`): B12's lanes were clamped to the line's
   sweep limits, so the area north and south of a band was never laned; they now reach the area's edge (identical
   with no band).
4. **Earlier rounds of the residual sweep, 07 D221** (`residual.Planner._order_early`): where B12's final round (after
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

(filled from `eval_results/km1000_20261123/` when the batch is in)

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
  while the line rotates (D221, above). Next step if 1 km is confirmed: let an excursion take a launch slot the line
  hands it (the GCS knows which spare it keeps for a moved turn), or a second band line flown in turn.
- **750 m**: a thin whole-area line (32 % at R_COMM 100) wins over a band, which might cover more; the band is tried only
  where no whole-area line flies (kept so 500 m stays identical).
- **Start-up cost**: refusing the whole 1 km area takes about 2.5 min of analyser time at R_COMM 50 before the band is
  chosen (memoised after). In `uavsim` that is wall time before the first take-off; not measured on the runner.
- Twin drone positions are not judged for "home or on its own named spot" (07 D214's H4) in this batch: the
  `all_home` count includes drones that ended on their open-ground spot by design.

## Merge steps if the organisers confirm 1 km

1. Ledger: a new `S#` row for `d7e9ca8` (extent, trees, GCS, pads) and a `C#` row closing S29's 500 m answer; update
   S1's area; CLAUDE.md §3 rule 1 and §3 rule 7 (the 1 km world leaves the frozen list).
2. `tools/upstream_pins.json`: pin `uavsim` to `d7e9ca8` / `bad46f6` (or later), so `check_upstream.py` stops reporting
   drift.
3. Rebase on `origin/main`; renumber 07 D220 to the next free `D#` everywhere it appears (code comments, tests, this
   brief, 07); B13 to the next free brief number if taken.
4. Re-run B04's check set on `main` and on the merge (event-identical expected, as here).
5. Default scenario: point `DEFAULT_SCENARIO` / runner `--scenario` defaults at `uavsim_forest_1000` and set its
   `console.in_panel: true`.
6. `docs/FLIGHTS_PENDING.md`: add the flight above. `docs/STATUS.md`: scoreboard rows for 1 km.

## Progress

- 2026-11-24: 500 m identity for the band (B04's check set, `main` `55bf9c0` against it merged with `c6f75d8`: 17 of 17
  result files, B04's table and gate item 2 at 50 / 75 / 100 identical; `check_set_band/`). D221 built (`e8cb84b`);
  check set and the 40-flight batch on `d470922` flying.
- 2026-11-23: mirror, refusal analysis, band (07 D220), lanes fix; full suite 623 passed, 1 skipped on `4fed035`
  (`eval_results/km1000_20261123/pytest_4fed035.txt`); frontier fallback batch (40 flights).
