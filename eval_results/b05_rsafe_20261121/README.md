# R_SAFE raised live while the line is in the air (twin; owed to B06)

2026-11-21, macOS arm64, `.venv`, code `beaf146` (`ed63bd4` + 07 D195; nothing in it touches the line's geometry).
Twin only: separation is proven only in `uavsim` (CLAUDE.md §3 rule 1); these figures say what the schedule does.

B06's console run (`../cdawn_b06/runs/uavsim_forest_500_s1310420345_20261120T213929`, outside the repository) raised
`R_SAFE` to 28 m at 190.8 s (after `R_COMM` 50 → 100 at 189.8 s; the change was announced at 191.0 s, successor line
from 1746.1 s). Batch logs carry no periodic positions, so `rsafe_rise.py` flies one flight per case and takes every
pair of airborne drones at every tick (0.2 s) against the live `R_SAFE` (the twin's own `_airborne` set, as its
separation check). Fleet `fleet_needed` + 1 (20 at `R_COMM` 50, 19 at 100), conveyor, `R_SAFE` set at 190.0 s with
the twin's `set_param` (the console's slider), nothing else changed. Tables: `analyse_rsafe.py` → `table_fixed.md`
(no `--vary`) and `table_vary.md` (`--vary`, the seed varying the flight as in B04's gate set). Per flight:
`summary.json` and `below.jsonl` in `fixed/`, `vary/`, `hold/` (the 1 s pose logs, 16 MB, are not kept).

## Why 25 m

The line is built for `R_SAFE` + `policy.separation_buffer_m` = 20 + 5 = **25 m**: every pair the schedule plans is at
least that far apart (`formation.ChainInputs.min_sep_m`), and the return layer is that far above the search layer
(`return_agl_m` = `search_agl_m` + `min_sep_m`: 45 m over 20 m). After a live rise the drones in the air keep flying
that schedule (07 D111, `Schedule.with_change`), and the schedule keeps launching on it until the effect step
(`T_eff` after the announcement); the successor line at the new value flies only after the old one has landed.

## (i) Largest rise with no violation, at 190 s

| R_SAFE from 190 s | `R_COMM` 50 (20 drones) | `R_COMM` 100 (19 drones) |
|---|---|---|
| 22, 23, 24, 25 m | no pair below, closest 25.00 m | no pair below, closest 25.01 m |
| 26 m | 12 pairs (twin events), 10.8 s with a pair below | 3 pairs, 3.6 s |
| 27 m | 15 pairs, 19.8 s | 13 pairs, 73.4 s |
| 28 m | 19 pairs, 28.4 s | 28 pairs, 112.0 s |

**Without the seed varying the flight: 25 m at both ranges (a rise of the 5 m buffer).** Seeds 1310420345 (B06's),
1 and 2 give the same flights (the seed moves the sites, not the schedule), so this is one flight per case.

**With the seed varying the flight (take-off delays as in `uavsim`, 07 D139; seeds 1–3; `table_vary.md`):**

| R_SAFE from 190 s | `R_COMM` 50: closest pair, pairs below | `R_COMM` 100: closest pair, pairs below (seeds 1 / 2 / 3) |
|---|---|---|
| 20 (unchanged, control) | — | 23.91 m, 0 (seed 1) |
| 21 | — | **18.23 m**, 1 (seed 1) |
| 22 | 25.00 m, 0 in all 3 | **18.28 m**, 2 / 24.32 m, 0 / **20.84 m**, 1 |
| 23 | 25.00 m, 0 in all 3 | **19.77 m**, 1 / 24.32 m, 0 / 21.25 m, 1 |
| 24 | 25.00 m, 0 in all 3 | 24.43 m, 0 / 24.32 m, 0 / 24.49 m, 0 |
| 25 | 25.00 m, 0 in all 3 | 24.43 m, 5 / 24.32 m, 1 / 24.49 m, 2 |

So **at `R_COMM` 50 the answer stays 25 m; at `R_COMM` 100 no rise is free of violations in every seed**: a rise of
1 m (to 21 m) brought two drones on station to **18.23 m, below the original 20 m as well**, at the sweep turn at the
area's west edge (uav_6 and uav_7, 254–256 s; seed 1, and seed 3 at 22–23 m). At 24 m none of the three seeds went
below; at 25 m the line's own jitter (closest 24.32–24.49 m) is below.

**Why (diagnosed, `hold_sep.py`, `hold_air.py`, `table_hold.md`):** the events of the 20 m and 21 m flights are
identical apart from the announcement, and the paths part at 247 s. Holding each agent's own `sep` at 25 m changed
nothing (18.23 m); holding the **shared airspace's `sep`** (`safety.Airspace.sep`, which the GCS sets to the live
`R_SAFE` + buffer, `gcs.py` lines 504 and 801, and the safety layer's deconfliction uses) at 25 m removed it: 0 violations,
closest 24.11 m. The safety layer then deconflicts at 26 m a line planned at 25 m, and its corrections at the sweep
turn (vertical moves of 1–2 m on drones that otherwise hold 20 m) carried uav_6 and uav_7 to 18.23 m. In the twin
one `Airspace` object is shared by the GCS, every agent and the safety layer (`twin/sim.py` lines 138–140, 225), so
the GCS's value reaches the agents without the radio; whether `uavsim`'s runner shares it the same way is not checked.

## (ii) At 28 m (B06's seed; seeds 1 and 2 identical)

| | `R_COMM` 50 | `R_COMM` 100 |
|---|---|---|
| time with at least one pair below 28 m | **28.4 s** (from 485.8 s to 1220.8 s) | **112.0 s** (113.0 pair-seconds; 201.8–1022.6 s) |
| longest continuous stretch | **2.6 s** | **18.2 s** |
| worst distance | **25.0 m** (1220.0 s: uav_11 flying home at 45 m over uav_17 on station at 20 m) | **25.01 m** (930.2 s: uav_7 home at 45 m over uav_9 on station at 20 m) |
| phase (pair-seconds) | home over station 27.4, enter / station 1.0 | station / wait 63.8, enter / station 22.4, station / station 11.0, home / station 8.0, station / take-off 7.8 |
| pairs both in the air at 190 s (the line in the air) | 4.8 pair-s | 11.0 pair-s |
| a drone launched after the change (still on the old schedule) | 23.6 pair-s | 102.0 pair-s |

So most of it is not the line that was in the air at 190 s but drones the old schedule still launches after the
change, and the home legs: at 50, a drone flying home 25 m vertically over a slot; at 100, the waiting point and the
entry beside the first slots.

## (iii) Cheapest fix: unwind and relaunch when R_SAFE rises above the line's spacing (estimate, not built)

The diagnosis above adds one item to it: until the line in force is replaced, the safety layer must not deconflict
at more than the spacing that line was planned for (`min(live R_SAFE + buffer, the schedule's min_sep_m)`), or it
fights the schedule; an estimate of 1 h more, inside the half day.

**Estimate: half a day of code and twin checks, plus one `uavsim` flight.** In `Schedule.with_change`: when the new
`R_SAFE` + buffer exceeds the schedule's `min_sep_m`, stop launching from the effect step as today (`T_eff`, D99: a pad
drone that missed the announcement must not launch after it) and unwind the airborne line through the `T_MAX_BATTERY` drop's path
(`_unwind_order`, `_space_unwind`, 07 D117, D130, D181–D183), with the home legs on a return layer raised to
`search_agl_m` + the new `min_sep_m`; build the successor at the new values from the unwind's last landing. The
drones build the same schedule from the roster's announcement (D111), so no new message. About 2 h code, 1 h a
property test (no two scheduled positions closer than the new `R_SAFE` + buffer from the effect step), 1–2 h twin
(these cases at 22–28 m, B04's gate set and B02's check set identical, since no flight there changes `R_SAFE`).
Cost to the score: no line from the unwind to the successor's fill (an estimate of 5–8 min without a route to the
mast for the outer area), against 3.6–112 s below `R_SAFE` today. Risks: the unwind's own landings at the apron were
planned for 25 m pads clearance (the apron column check would need the new value), and a bridge in the air must be
recalled as at a drop (`bridge.recall`).
