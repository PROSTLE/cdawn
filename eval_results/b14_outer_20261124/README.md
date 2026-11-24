# Outer search and the relay line: more reports inside 10 s (2026-11-24/25)

Twin only (macOS arm64, `uavsim_forest_1000`, fleet 24, varied seeds). **Nothing here has flown in `uavsim`.** Branch
`b14-outer-link`, cut from `b14-pivot-line` `d8d99c7` (docs only beyond `5439ba7`). Decisions: 07 D229, D230. Options:
08 I52–I56. Verdict: **gate missed by every variant; both switches stay off.**

## The task and its gate

Get more reports to the GCS inside 10 s (and shorter late reports) without losing sites, by changing the outer search
and how outer drones relate to the relay line. Gate (twin, `km1000_20261123/fly.py` + this folder's `outer_table.py`,
against `5439ba7`, R_COMM 50 seeds 1–10 and R_COMM 100 seeds 1–5, `baseline` and `fail1`): one range gains ≥ 0.5 reports
inside 10 s a flight or halves its median late wait; neither range loses more than 0.3 sites or any reports inside
10 s; 0 hard-constraint events.

## Ideation (cdawn-ideate), ranked by weight x expected gain / days

Problem as a number: late reports are outer-search drones with no route at detection (B14-3: 31 of 31 at R_COMM 50,
median wait 342 s; 10 of 10 at 100, 185 s). Geometry (`probe_geometry_r*_s1.txt`): at R_COMM 50 the ray's tip runs
494–665 m from the GCS and the outer lanes lie 400–1190 m out, against a 42.5 m report reach; 0–1.3 % of outer search
time is in reach. At 100: 0–12 %.

| rank | option | expected (before flying) | result |
|---|---|---|---|
| 1 | Rendezvous planned by the GCS mid-piece (08 I52, 07 D229) | shorter late waits at both ranges; few new on-time reports | +0.40 / +0.40 inside 10 s at 100; −0.30 under `fail1` at 50; waits not halved |
| 2 | Lanes ordered to stay in reach (08 I53, 07 D230; the parallel session's note) | on-time reports at 100 (bound 5–29 % in reach, no delay) | sites −0.2 / −0.3 at 50; no on-time gain at 100 |
| 3 | Launch phased with the ray (08 I54) | 20–60 % in reach at 100, but 30–340 s idle per piece | not built (cost lands on sites and on planning time) |
| 4 | Data ferry (08 I48) | shorter waits, one searcher fewer | not built (fewer sites) |
| 5 | Detour on a find (08 I49) | 1–2 of 18 late reports on time | rejected before; also unsafe: a drone out of reach would fly a route nobody checked |
| — | Do nothing (08 I46) | — | the outcome |
| parked | Landing field (08 I50) | — | out of scope (the user parked it) |

## Gate table (`gate_table.md`, from the raw logs)

| R_COMM | profile | variant | sites | inside 10 s | route to the mast | late / flight | median late wait (s) | rendezvous / flight | hard-constraint events |
|---|---|---|---|---|---|---|---|---|---|
| 50 | baseline | base `5439ba7` | 8.60 | 5.50 | 0.827 | 3.10 | 342 | 0 | 0 |
| 50 | baseline | rendezvous | 8.60 | 5.50 | 0.822 | 3.10 | 342 | 2.0 | 0 |
| 50 | fail1 | base | 8.50 | 5.00 | 0.771 | 3.50 | 342 | 0 | 0 |
| 50 | fail1 | rendezvous | 8.50 | **4.70** | 0.735 | 3.80 | 310 | 2.3 | 0 |
| 100 | baseline | base | 9.80 | 7.80 | 0.792 | 2.00 | 185 | 0 | 0 |
| 100 | baseline | rendezvous | 9.80 | **8.20** | 0.793 | 1.60 | 201 | 1.0 | 0 |
| 100 | fail1 | base | 9.80 | 6.20 | 0.740 | 3.60 | 152 | 0 | 0 |
| 100 | fail1 | rendezvous | 9.80 | **6.60** | 0.740 | 3.20 | 175 | 1.0 | 0 |

Rendezvous with gap 60 s (`rv60_ef85a33/`) is identical to gap 120 s (`rv_c03894d/`) in every cell: a piece's spare
battery fits one meeting either way. In-range order and both: `gate_table.md`. Closest pair 25.00 m (R_COMM 50) and
22.77 m (100) in every variant, as on the baseline; closest outer-search / line pair in the 1 s snapshots 25.0–25.5 m
and 23.3 m.

## Why rendezvous loses reports at R_COMM 50 under `fail1`

`fail1` switches off a random airborne drone, so with rendezvous a different drone can be hit. `fly_pinned.py` loses the
same drone on both sides (`pinned_base/`, `pinned_rv/`, seeds 1 and 9): the loss stays (route to the mast 0.78 → 0.64,
0.80 → 0.62; seed 9 inside 10 s 7 → 5). Longer outer flights leave fewer drones on their pads when the lost drone's later
line turns are handed over: seed 9 flies 36 line entries instead of 37 (entry 33 unflown). The guard in `ef85a33` (no
spot landing where the plain route lands on its pad) does not change it.

## Planning time (08 I55)

`plan_wall_r100_off.txt` / `_on.txt`: on the baseline code `residual.plan` takes 1.8–6.6 s wall per successful order
at R_COMM 100 (load-dependent) and GCS steps of 6–9 s around the early orders; rendezvous add little once capped
(`RV_CHECKS`; uncapped, one round of orders took 91 s, `plan_profile_uncapped.txt`). A `uavsim` GCS step that long stalls the
runner (07 D178). This is the baseline's, not this change's, and needs its own fix before the pivot line flies there.

## Files

| file | what |
|---|---|
| `run_gate.sh`, `run_r100.sh` | the gate set, one runner (and the R_COMM 100 half) |
| `outer_table.py`, `gate_table.md` | the table above from the records and raw logs |
| `base_5439ba7/`, `rv_c03894d/`, `rv60_ef85a33/`, `inrange_c03894d/`, `both_c03894d/` | records (30 flights each) |
| `rv_g120_r20_92d915e/` | rendezvous with 20 % battery held back, 7 flights before it was stopped (08 I56) |
| `try_rv120/` | the first trial flight |
| `fly_pinned.py`, `pinned_base/`, `pinned_rv/` | the same drone lost on both sides |
| `off_ef85a33/` | switches off on the final code: identical to the baseline records |
| `probe_geometry.py`, `probe_geometry_r*_s1.txt` | the line and the outer pieces, in reach as flown |
| `probe_order.py`, `probe_order_r*_s1.txt` | the reorder / launch-phase upper bound |
| `plan_wall_r100_*.txt` | `plan` wall time per order |

Raw logs stay on the development Mac (`runs/` is gitignored) and replay from seed and commit.
