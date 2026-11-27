# Pad-only landing for the outer search (twin, 2026-11-26/27)

Question: can the outer-search drones land back on their own pad at the GCS, never on open ground, without losing
sites? The organisers' documents assume drones return (uavsim MANUAL §1 "fly an explicit leg to your spawn point ...
and land there"; QA Q9 "when a UAV returns to the ground station"; FAQ GC1 Q6 "UAVs returning to recharge"; problem
statement "return to home for recharging"). No rule says a drone must end on its pad (07 D214), so this is an
interpretation risk, not a rule.

Switch: `policy.residual_land_out` (default `true`, today's behaviour, unchanged). With `false`, `residual.plan` takes no
open-ground spot, pieces are sized for the pad landing and up to one line period of waiting for a gap, the wait and the
launch search are bounded to one period, and the hover/descent checks are cached per plan call (exact).

All flights: twin, `uavsim_forest_1000`, fleet 24, `baseline`, seeds 1-5, driver `../km1000_20261123/fly.py`.

| folder | what | script |
|---|---|---|
| `landout/` | today's behaviour (switch on) | `run.sh` |
| `padonly/` | pad-only, first try: pieces sized for a spot landing | `run_pad.sh` |
| `padonly2/` | + pieces sized for the pad landing (R_COMM 50 only: R_COMM 100 froze in planning at mission t ~350 s and was stopped) | `run_pad2.sh` |
| `padonly3/` | + bounded pad-gap wait and launch search, cached landing checks (code `f00584c`) | `run_pad3.sh` |
| `padonly4/` | + early pieces cut to 2/3 or 1/3 of their lanes when no pad landing exists (rejected, not kept) | `run_pad4.sh` |

`compare.py` pairs `landout/` with `padonly/`.

## Results (means over seeds 1-5)

| | R_COMM 50 sites | R_COMM 100 sites | inside 10 s (50 / 100) | route to the GCS (50 / 100) | open-ground landings per flight (50 / 100) | hard-constraint events |
|---|---|---|---|---|---|---|
| landout (today) | 8.2 | 9.8 | 4.4 / 7.8 | 0.826 / 0.793 | 5 / 9 | 0 |
| padonly | 5.8 | (seeds 1-3 only: 9.33; seeds 4-5 froze, stopped) | 4.6 / - | 0.870 / 0.835 | 0 / 0 | 0 |
| padonly2 | 8.4 | froze | 4.6 / - | 0.815 / - | 0 / - | 0 |
| **padonly3** | **8.8** | **9.0** | 4.6 / 7.6 | 0.820 / 0.819 | **0 / 0** | 0 |
| padonly4 (cuts) | 8.0 | 9.0 | 4.6 / 7.6 | 0.820 / 0.819 | 0 / 0 | 0 |

Closest pair: 25.0 m at R_COMM 50 in every flight; at R_COMM 100 landout 22.77-23.61 m, padonly3 21.97-25.01 m
(`R_SAFE` 20). Longest sortie 1174.6 s of 1200 everywhere.

## Why pad-only loses sites at R_COMM 100

Probe at mission t ~244 s on seed 1 (`padonly3` code): drones 15-17, idle on their pads with a battery that allows
362-373 s of waiting over the climb point at the end of their piece, find no clear descent onto their pad anywhere in
that wait. From about 1100 s to 1700 s the line's first relays come home and their successors launch, and their
take-offs and landings fill the apron (pads 6 m apart, every one within `R_SAFE` + buffer of another). A full-battery
piece launched after about 100 s lands in that window, so it cannot fly: in `landout/` drones 15 and 16 launch at
247 / 269 s and land on open ground; in `padonly3/` those two pieces fly late (one at 674 s) or not at all, and their
lanes are searched later or never (markers 6 or 9 missed). Waiting longer cannot help (the window is about 600 s),
and cutting the pieces (`padonly4/`) did not launch them at R_COMM 100 and cost sites at R_COMM 50.

Keeping those sites with every drone ending on its pad would need a drone that lands out to fly home later (a short
hop when the apron frees, its battery sized for it): not built.
