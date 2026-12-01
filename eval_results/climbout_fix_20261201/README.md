# Climb-out fix (07 D265) and bridge legs inside the geofence (07 D266), 2026-12-01: twin gates

**All numbers are twin** (our simulator on the Mac). Nothing here was flown in `uavsim`. Branch `climbout-fix`, cut from
`35b0e74`; not merged.

## What broke

- **The breach (T3 re-run of `35b0e74`):** T3 R_COMM 100, R_SAFE 25, seed 1, `baseline`. uav_18 and uav_6 came 22.94 m
  apart at 136.6 s.
- **Cause:** since 07 D263 the outer-search climb points lie in the corridor. So the leg from an outer-search drone's pad
  to its climb point crossed the pad row at the search layer (20 m). That is the height the line's entrants climb to and
  fly out at.
- **Why the route check did not catch it:** the route was clear as planned. A probe (`diag/plan_probe.py`) puts uav_18 at
  (−588, 19, 20) at 136.6 s, 35 m from uav_6's pad. In flight, the safety layer slowed it beside entrant uav_5, which took
  off 2.73 s late on the same layer. uav_18 fell about 30 m behind its clock and was over uav_6's take-off. The route
  check models the plan, not a lag.

## Fixes

| Commit | Change |
|---|---|
| `1d5a61d` (D265) | `residual._out_legs`: climb over its own pad to the cruise layer (search layer + 2 separations), then across to the climb point. The cruise layer is the first one clear of both the take-off band and the return layer. Same two legs in the other order: route time, length and climb unchanged (battery and T_MAX checks unchanged). |
| `6407166` (D265) | `residual._to_spot`: a T_MAX recall over the apron whose reserve spot is not reachable straight flies on along its planned way out until a straight leg there stays inside the fence. Found by `test_residual_waves` once the drone spends longer over the apron. |
| `8e6ceb9` (D266) | `bridge.leg_inside`: a bridge, refill or rejoin is launched only if its straight legs at the cruise layer stay inside the organisers' geofence. That is pad to join point, and for a bridge also leave point to pad, by the rule `land_out.reachable` applies (D263). Otherwise it tries the next launch time or the other layer. |
| `f88dc44`, `9907739`, `0fb07a2`, `7172bde` | Tests. `tests/test_climb_out.py` fails on `35b0e74`'s leg order at R_SAFE 15/20/25. `tests/test_bridge_fence.py` fails on `35b0e74`'s `bridge.py`. A 1 km mission check in `tests/test_residual_waves.py`. Emergency-dispatch line-sooner window 1100 → 1500 s (first clear launch 960 → 1120 s). D261's refill case moved to a spare whose leg stays inside. |
| `747332d` | docs/07 D265, D266. |

**How D266 was found:** gate 3 on `9907739` (D265 only), flight `fail2` R_COMM 100 seed 1.

- A D259 refill from pad (−618, 15) planned its leg to the slot across the apron's north side.
- The safety layer's fence slid it east along the edge at 45 m, off its checked route.
- It met line drone uav_9 coming home on that layer: 18.38 m at R_SAFE 20. uav_9 was pushed 4.43 m outside the apron
  (`diag/fail2_r100_s1_9907739_trace.txt`).
- `bridge.py` is the same in `35b0e74` and `91f002d`. That flight on `91f002d` had 0 events (different timing).

## Gates (all twin, code `747332d` unless stated)

| Gate | Result | Evidence |
|---|---|---|
| 1. Full `pytest` | **pass**: 794 passed, 5 skipped, 1 xfailed, 0 failed on `7172bde` (its `cdawn/` is byte-identical to `747332d`'s). On `9907739` (D265 only): 792 passed | `gate1_pytest_7172bde/`, `gate1_pytest/` |
| 2. The breaching flight and the T3 set | **pass**. fail2 R_COMM 100 seed 1 (the flight that showed D266's defect on `9907739`): 0 events, closest pair 25.00 m, 10 sites, 7 inside 10 s; uav_13's slot gets no refill now (`bridge_none`). T3 R_SAFE 15 / 25 / 30 x R_COMM 50 / 100 x seeds 1-3 (18 flights, the breaching T3 R_COMM 100 R_SAFE 25 seed 1 among them): 0 hard-constraint events, 0 drones outside; identical to `9907739`'s flights (on `9907739` the breaching flight's closest pair was 29.98 m, was 22.94 m on `35b0e74`) | `gate2_747332d/`, `gate2_t3/` |
| 3. The 160-flight final batch under `fence_watch` | **Safety passes: 0 hard-constraint events, 0 drones outside in 160 of 160.** **"Not worse than `final_91f_20261130` in any cell" is missed**: sites equal in every flight; reports inside 10 s lower in all 8 cells at R_COMM 100; route to the mast lower in 6 of 8 cells at R_COMM 50 (table below) | `gate34_747332d/table_vs_91f002d.md`, `paired_seeds_vs_91f002d.md`, `rec_1km/` (`conveyor_*.json` metrics, `fence_*.json`, `ev_*.jsonl`) |
| 4. Emergency dispatch | **pass**: covered 40 of 40 (emergency and combined x R_COMM 50 / 100 x seeds 1-10), 0 hard-constraint events, 0 drones outside. Mean response: emergency 464.1 s at 50 (`91f002d` 1828.6 s), 546.0 s at 100 (546.0); combined 835.3 s at 50 (2003.8), 140.6 s at 100 (140.6) | `gate34_747332d/gate4_emergency_vs_91f002d.txt` |

The 39 flights of the stopped gate-3 batch on `9907739` (D265 only) are kept in `gate3_partial_9907739/`.

### Gate 3 per cell against `91f002d` (means over seeds 1-10; paired per seed: better / equal / worse)

| R_COMM | profile | sites | inside 10 s new / 91f (paired) | route to the mast new / 91f (paired) | closest pair new (91f) m |
|---|---|---|---|---|---|
| 50 | baseline | 10.00 / 10.00 | 5.60 / 5.60 (0/10/0) | 0.8298 / 0.8294 (2/8/0) | 23.97 (22.91) |
| 50 | fail1 | 10.00 / 10.00 | 5.50 / 5.50 (1/8/1) | 0.8009 / 0.8164 (1/1/8) | 23.97 (22.91) |
| 50 | fail2 | 10.00 / 10.00 | 5.30 / 5.00 (3/6/1) | 0.7728 / 0.7786 (2/0/8) | 23.97 (22.91) |
| 50 | fail3 | 10.00 / 10.00 | 4.70 / 4.40 (2/8/0) | 0.7476 / 0.7605 (3/0/7) | 23.97 (20.74) |
| 50 | gcs_outage | 10.00 / 10.00 | 5.30 / 5.30 (0/10/0) | 0.7989 / 0.8001 (1/6/3) | 23.97 (22.91) |
| 50 | ber_1e-4 | 10.00 / 10.00 | 5.60 / 5.60 (0/10/0) | 0.8298 / 0.8294 (2/8/0) | 23.97 (22.63) |
| 50 | emergency | 10.00 / 10.00 | 5.60 / 5.60 (0/10/0) | 0.8284 / 0.8294 (0/0/10) | 22.28 (22.91) |
| 50 | combined | 10.00 / 10.00 | 4.70 / 4.40 (4/5/1) | 0.7610 / 0.7728 (3/1/6) | 22.30 (22.91) |
| 100 | baseline | 10.00 / 10.00 | 7.20 / 7.40 (2/5/3) | 0.7835 / 0.7551 (10/0/0) | 24.38 (22.26) |
| 100 | fail1 | 10.00 / 10.00 | 6.90 / 7.20 (2/5/3) | 0.7546 / 0.7368 (10/0/0) | 24.38 (21.89) |
| 100 | fail2 | 10.00 / 10.00 | 6.60 / 7.00 (2/4/4) | 0.7299 / 0.7176 (7/0/3) | 22.38 (21.89) |
| 100 | fail3 | 10.00 / 10.00 | 6.10 / 6.70 (1/4/5) | 0.7135 / 0.7117 (6/1/3) | 22.38 (22.17) |
| 100 | gcs_outage | 10.00 / 10.00 | 6.90 / 7.10 (2/6/2) | 0.7584 / 0.7283 (10/0/0) | 24.38 (22.66) |
| 100 | ber_1e-4 | 10.00 / 10.00 | 7.20 / 7.40 (2/5/3) | 0.7835 / 0.7552 (10/0/0) | 24.38 (22.00) |
| 100 | emergency | 10.00 / 10.00 | 7.20 / 7.40 (2/5/3) | 0.7788 / 0.7551 (10/0/0) | 24.38 (22.26) |
| 100 | combined | 10.00 / 10.00 | 6.50 / 6.90 (2/4/4) | 0.7166 / 0.7198 (5/0/5) | 23.98 (22.17) |

Over all 160 flights, per flight against `91f002d`: sites 0 better / 160 equal / 0 worse; inside 10 s 25 / 105 / 30;
route to the mast 82 / 25 / 53. The same signs hold against `ab2a26b` (`35b0e74`'s flying code, 64 flights,
`paired_flights_vs_ab2a26b.md`), so the change is D265 + D266's, not `35b0e74`'s.

### Cost in outer-search launches (64 flights paired with `ab2a26b`, which kept its events)

`outer_launches_vs_ab2a26b.md`: 1168 launches against 1152; 28 fewer, summed over flights that lost some, all at
R_COMM 100 (3 baseline, 7 combined, 10 emergency, 3 fail1, 2 fail3, 3 gcs_outage over 3 / 10 / 10 / 3 / 3 / 3
flights). At R_COMM 50 every flight launched as many or more, and earlier (median k-th launch 92-249 s sooner). At
R_COMM 100 the k-th launch is later in 332 of 874 pairs; the median shift is still earlier (-1.5 to -38.5 s).
Why inside 10 s falls at R_COMM 100 and route to the mast at 50 was not traced.

## How to re-run

Each code tree is `git archive <commit> cdawn scenarios tools eval_results/geofence_20261130/fence_watch.py` with a
COMMIT file and `mission.duration_s` 3500. Scripts in `harness/`: `run_gate2.sh`, `run_gate3c.sh` (6 workers, one
`fence_watch` per flight, flight log deleted after its record), `summarise_gate2.py`, `summarise_gate3.py <new rec>
<91f rec> <91f fence>`, `paired_seeds.py <new rec> <91f rec>`, `paired_vs_ab2a26b.py <new rec> <ab2a26b records>`,
`compare_launches.py <new rec> <ref ev dir>`; gate 4 by `eval_results/emergency_dispatch_20261201/compare_effect.py
<new rec> <91f rec>`. `91f002d`'s records: `eval_results/final_91f_20261130/` on `main`.
