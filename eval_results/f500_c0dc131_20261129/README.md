# 500 m twin check of `main` `c0dc131` (2026-11-29) — twin only, `uavsim`: not flown

**Why:** 03 S69 (the organisers' 1 km confirmation) is informal and says "final evaluation", so it may cover the
finale only and leave Stage 2 on the 500 m forest (S29). Every 500 m result before this was flown on older code (the
conveyor and split chain, B05/B09/B10); the hand-in code (B14 pivot line + B15 outer search) had never flown 500 m.
This checks that the one hand-in commit does well on both areas (one logic for every area, no branch on area size).

**What was flown:** `uavsim_forest_500` (our mirror; the organisers' repository no longer has it, S68), fleet 24,
`policy.mode conveyor`, seeds 1–5 with `--vary`, R_COMM 50 and 100, `baseline` and `fail1`: 20 flights, 0 errors.
`fly.py` is `km1000_20261123/fly.py` with only the scenario and the log folder changed; `fly15.py` is
`b15_20261125/fly15.py` (disk design cache) pointing at it. Rerun: `bash eval_results/f500_c0dc131_20261129/run.sh`
from the repo root; table: `python eval_results/f500_c0dc131_20261129/summarise.py > table.md`. Run logs stay local
(`runs/f500/`, 07 D39). Every record's `provenance.code_version` is `c0dc131`.

## Result ([`table.md`](table.md))

| R_COMM | profile | sites found | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | hard-constraint events |
|---|---|---|---|---|---|---|---|
| 100 | baseline | 10.00 (10–10) | 10.00 | 0.978 | 23.77 | 1174.6 | 0 |
| 100 | fail1 | 10.00 (10–10) | 10.00 | 0.973 | 23.77 | 1174.6 | 0 |
| 50 | baseline | 10.00 (10–10) | 10.00 | 0.920 | 25.00 | 1174.6 | 0 |
| 50 | fail1 | 10.00 (10–10) | 9.20 | 0.862 | 25.00 | 1174.6 | 0 |

The analyser designs a 15-slot line at R_COMM 50 and 14 at 100 (`conveyor_schedule` in each record), which covers the
500 m area, and the outer search flies on top. `all_home` is False in every record as on 1 km: drones may end on an
open-ground spot of their own (07 D214), which the hard-constraint check allows.

## Against earlier numbers (twin unless stated)

| | R_COMM 50: sites / inside 10 s | R_COMM 100: sites / inside 10 s |
|---|---|---|
| 500 m, old conveyor (`w33_20261118/gate4.md`, `8d8df0a`, fleet 20 / 18, seeds 1–10) | 7.7 / 7.6 | 10.0 / 10.0 |
| 500 m, split chain (`b02_worker7_20261118/pair50.txt`) | 9.80 / — | — |
| **500 m, `c0dc131` (this folder)** | **10.0 / 10.0** | **10.0 / 10.0** |
| 1 km, B15 merged (`b15_merge_20261127/`, seeds 1–10) | 9.80 / 5.60 | 9.80 / 6.60 |
| 500 m `uavsim`, old code (B05 `flight_9907dca/`, fleet 20) | 10 / 10 | — |

Limits: twin only, 5 seeds per cell, fleet 24 (the old rows flew 18–20); no `uavsim` flight of this code on 500 m.

## Fleet curve (2026-11-29, [`table_fleet.md`](table_fleet.md))

Fleets 19, 20 and 22 flown as above (`run_fleet.sh`, records in `records_fleet/`, 60 flights, 0 errors), with fleet 24
from `records/`. Why: fleet size is ours to choose, but "unnecessarily large fleets are discouraged" and scalability is
assessed (03 S34). The line needs 19 drones at R_COMM 50 and 18 at 100 (`fleet_needed`).

| R_COMM | profile | fleet 19 | fleet 20 | fleet 22 | fleet 24 |
|---|---|---|---|---|---|
| 100 | baseline | 10.00 / 10.00 | 10.00 / 10.00 | 10.00 / 10.00 | 10.00 / 10.00 |
| 100 | fail1 | 10.00 / 10.00 | 10.00 / 10.00 | 10.00 / 10.00 | 10.00 / 10.00 |
| 50 | baseline | 10.00 / 10.00 | 10.00 / 10.00 | 10.00 / 9.80 | 10.00 / 10.00 |
| 50 | fail1 | 10.00 / **9.00** (route 0.838) | 10.00 / 9.20 (0.863) | 10.00 / 9.20 (0.863) | 10.00 / 9.20 (0.862) |

(sites found / reports inside 10 s, means over seeds 1–5; 0 hard-constraint events in all 80 flights.) **On 500 m the
smallest fleet that loses nothing is 20**, the line's 19 plus one spare: fleet 19 loses reports inside 10 s and route to
the mast when a drone fails at R_COMM 50, and 22 or 24 add nothing. That is the console's 500 m default (`spares: 1`,
07 D144). On 1 km every drone up to the 24 pads still added sites in the last 1 km curve (`km1000_20261123/fleet_d470922/`, on the band line `d470922`, before B14 and B15; not re-run on today's code), so 1 km keeps 24.
The rule is the same on both areas: the smallest fleet past which sites and reports inside 10 s stop improving.
