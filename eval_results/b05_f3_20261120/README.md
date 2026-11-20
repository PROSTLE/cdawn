# B05 review F3: a line after a live `T_MAX_BATTERY` drop (07 D182, gate restated in D191)

Twin only, macOS arm64, `.venv`. Scripts run from the repository root.

## The cases

`fly_f3.py`: a drop to 15 min at mission time 900 s (`f3drop900`) or 1250 s (`f3drop1250`), `R_COMM` 50 and 100,
seeds 1–5 (20 flights), every site appearing after the drop (the case sets `sites.timing.window_s` [drop, 1800 s]).
The flight runs until the last landing of any schedule a drone holds plus 30 s. Fleet: `fleet_needed` + 1 (20 at
`R_COMM` 50, 19 at 100).

- **Before:** D181 alone (`d97c648` + the exact caching of `50982ac`, which is event-identical to `d97c648`,
  `../b05_drop_20261120/gate_diff.txt`). Its successor line is cut at the old line end.
- **After:** `50982ac` (D181, D182, D183).

On the code before D182 the driver's run-end rule called `Schedule.last_landing_s()` on a successor cut to no entry
(`max()` of an empty range) and crashed all ten 1250 s flights; the driver now treats such a successor as having no
landing (`fly_f3.py`, `_last_landing`), and the ten were flown again. `Schedule.last_landing_s` on `50982ac` cannot meet
that case: D182 gives every successor at least one pass of entries.

## Result (`f3_table.py <before>/runs/f3 <after>/runs/f3` → `f3_table.md`)

| drop s | `R_COMM` | mean sites found before → after | reported to the GCS by mission time 2400 s, before → after |
|---|---|---|---|
| 900 | 50 | 4.60 → 5.20 | 4.60 → 5.20 |
| 900 | 100 | 7.00 → 7.20 | 7.00 → 7.20 |
| 1250 | 50 | 1.80 → **5.40** | 1.80 → 4.40 |
| 1250 | 100 | 1.60 → **5.60** | 1.60 → 4.00 |
| all 20 | | 3.75 → **5.85** (+2.10) | 3.75 → 5.20 |

- 0 hard-constraint events in all 40 flights (collisions, separation below `R_SAFE`, fence exits, flat batteries,
  sortie overtime). Every drone ends home or on its own land-out spot (the landed point within 1 m of the spot its
  last `conveyor_land_out` named): 16 + 4 or 17 + 3 at 50, 15 + 4 or 16 + 3 at 100.
- Tolerated overtime sorties (07 D50: already past the new limit when it dropped): 5 per flight at 1250 s / 50, 4 at
  1250 s / 100, none at 900 s; the same before and after.
- Before, at 1250 s, no line flies after the drop: the last drone is down at 1709–1802 s. After, the successor flies
  until 3075–3195 s (900 s: 2674–2710 → 2786–2839 s), past the scenario's 2400 s; finds after 2400 s are counted in
  the first column and not in the second.
- One case found fewer (900 s, seed 3, `R_COMM` 50: 5 → 4); the flights differ from the drop on.

## On the code that goes in (`50982ac` + 07 D192 + D193; `f3_table.py` before → `f3_table_final.md`)

The table above is F3 on `50982ac`, whose GCS still raised false battery faults at the drop. Those faults handed turns
around, and at 900 s / `R_COMM` 50 that moved, by accident, the successor turns of the three drones that had landed out
(`../b05_drop_20261120/README.md`, last section). With the false faults gone (D192) and land-out drones' turns handed
over on purpose (D193), against the same tree before F3:

| drop s | `R_COMM` | mean sites found before → after | reported by mission time 2400 s, before → after |
|---|---|---|---|
| 900 | 50 | 4.60 → 5.80 | 4.60 → 5.80 |
| 900 | 100 | 7.00 → 7.20 | 7.00 → 7.20 |
| 1250 | 50 | 1.80 → **5.40** | 1.80 → 4.40 |
| 1250 | 100 | 1.60 → **6.80** | 1.60 → 6.80 |
| all 20 | | 3.75 → **6.30** (+2.55) | 3.75 → 6.05 |

0 hard-constraint events, every drone home or on its own spot (both sides). No case is lower than before.

## Why the written gate cannot be met (`analyser_15min.txt`)

The analyser (`tools/conveyor_estimate.py --t-max-min 15`, the same `formation.design` the drones run; analyser
output, not a simulation) gives the line at 15 min: 11 slots covering **55.2 %** of the area at `R_COMM` 50 (limited by
the apron), 10 slots covering **67.1 %** at 100 (limited by the step), fleets 20 and 19 alike. With every site appearing
after the drop, a site outside the band the line sweeps is never passed over, so "mean ≥ 9 of 10" asks for more than
any line at that limit covers. The measured after-figures (5.2–7.2 on `50982ac`, 5.4–7.2 on the final code) sit near those bands (5.5, 6.7 sites of 10 if the
sites fall uniformly over the area: estimate). Restated in 07 D191 (D184 was taken by B06 meanwhile).

## No drop, no change

B04's gate set (`eval_results/w4_20261119/fly_b05gate.sh`, 50 flights) and B02's check set
(`eval_results/b02_worker7_20261118/check_set.sh`, 17 flights), each flown on the tree before (D181) and on `50982ac`,
compared event by event with `nodrop_diff.py <before> <after>` (07 D178's comparison; provenance and wall-time fields
dropped). A flight counts as holding a drop when its `events.jsonl` has a `conveyor_tmax` event; its `judge.jsonl` is
classed with it (the first version of the script classed each file by its own text, so the judge log of a drop flight
was reported as a differing flight without a drop).

| set | flights without a drop | identical | flights with a drop | identical |
|---|---|---|---|---|
| B04 gate (`nodrop_gate.txt`) | 30 (60 logs, 251017 lines) | **60 of 60 logs** | 20 (`drop_rot900`, `drop_rot1200`) | 0 of 40 (they differ from the drop on, as D182 and D183 intend) |
| B02 check set (`nodrop_checkset.txt`) | 11 (22 logs, 92183 lines) | **22 of 22 logs** | 6 (`drop_rot900`, `drop_rot1200`, `endurance_drop`) | 0 of 12 |

So F3 changes nothing where no drop happens: the third gate item passes.

Flown 2026-11-20/21 on macOS arm64 in two worktrees of the commits above (the before tree's sets on 2026-11-20, the
after tree's gate and check set on 2026-11-21 02:00–03:23 IST; the after tree's first attempt was stopped at 21:56 IST
on 2026-11-20 with 15 gate flights done, and was flown again whole).
