# Emergency dispatch on the hand-in design (07 D264), 2026-12-01: twin gates

**All numbers are twin.** Nothing here was flown in `uavsim`.

## What changed

On `91f002d`, an operator's emergency mark in conveyor mode only logs `emergency_task`, boosts the belief and tries a `sweep_turn`. A region the line never passes over waits for whichever drone happens to fly there.

The fix is on branch `emergency-dispatch`:
- code `ab2a26b`;
- unit tests `d7f56d8`;
- test stub fix `5696954`.

How it works:
- `gcs.emergency` passes the mark to the outer search (`residual.Planner.mark`). The mark carries the region and the radius of the belief boost (`2 × found_r`), plus a way to ask when the line's footprint is first over it (`_first_over`).
- On each cycle, `Planner._dispatch` asks the existing launch rule (`_order`) for the drone it would launch next. That drone gets one piece: a lane along the sweep axis through the region, footprint-wide, clamped to the area and the fence (`emergency_lane`).
- The route passes through every check an outer-search route passes: separation, battery `t_max_s − landing_reserve_s`, landing and reserve spots, the climb points, and the organisers' geofence. One more check is added: the route is accepted only if its footprint is over the region at least 1 s before the line's is.
- Line drones are never taken: `_order`'s candidate list and its bridge-spare rule are unchanged.
- If the line is over the region first, the outer search logs `emergency_dispatch` with `dispatched false` and orders nothing.
- With no mark, `_marks` is empty, `_dispatch` is never called and `_order` gets `accept=None`, so every decision is the one `91f002d` makes (gate 2).
- No coordinates and no branch on area size: the lane comes from the area's grid, the footprint and the fence.
- Every try logs `emergency_dispatch` with the drone, part, `t0`, `eta_s`, the time over the region and the line's time over it.

## Gates (all pass)

| Gate | Result |
|---|---|
| 1 Tests | Full `pytest` on `5696954`: see the line below. 4 new tests (`tests/test_emergency_dispatch.py`): fires for a region beyond the line, its lane over the region and its route checked; does not fire when the line is over it sooner; never looked at without a mark (to 1200 s); the GCS marks the region. The first full run, on `d7f56d8`, had 4 failures, all in `tests/test_sweep_turn_pieces.py`: its stub `residual` had no `mark`. Fixed in the stub only, so `cdawn/` is byte-identical to the flown `ab2a26b`. |
| 2 Identity | 24 flights: baseline, fail1, fail3 and gcs_outage × R_COMM 50/100 × seeds 1–3. Code tree built as `run.sh` (`git archive ab2a26b cdawn scenarios tools`, `duration_s` 3500, `fence_watch.py`, `B15_CACHE`). `metrics`, `schedule_flown` and `dist_events` are equal to `final_twin_91f_20261130/rec_1km/` in **24 of 24** (`identity_result.txt`). 0 drones outside the fence. |
| 3 Effect | 40 flights: emergency and combined × R_COMM 50/100 × seeds 1–10, each paired with `91f002d`. Covered 1 in 40 of 40. 0 collisions, 0 separation violations, 0 out of charge, 0 geofence exits. 0 drones outside the fence in every `fence_*.json`. Sites and inside-10 s are equal or better in every cell (table below). `effect_full.txt` has the per-seed lines. |
| 4 `uavsim` inject dry run | `flights_1km_20261127/fly_twin_combo.py`, `inject_q3r_ab.jsonl` (outage 600–690 s, switch-offs at 900 and 1500 s, 20 % loss 1050–1200 s, region (−300, −300) at 1300 s), R_COMM 100, `--duration 3500`, on `ab2a26b` and on `91f002d`. 0 hard-constraint events on both. Details below. |

Gate 1, full `pytest` on `5696954` (4 parallel shards over the 104 test files): **783 passed, 3 skipped, 1 xfailed, 0 failed** (shards 178 + 236 + 135 + 234 passed; `pytest/summary.txt`; the first run's failures in `pytest/first_run_d7f56d8.txt`).

### Before and after (twin, means over seeds 1–10, paired seeds)

| Profile (region) | R_COMM | `emergency_response_s` 91f002d → ab2a26b | Sites found | Inside 10 s | Dispatch |
|---|---|---|---|---|---|
| emergency (300, 300) at 900 s | 50 | **1828.6 → 561.6** | 10.0 = 10.0 | 5.6 = 5.6 | uav_19 at 1329 s, ETA 181 s, all 10 seeds |
| emergency (300, 300) at 900 s | 100 | **546.0 → 198.0** | 10.0 = 10.0 | 7.4 → 7.6 | uav_18 at 964 s, ETA 178 s, all 10 seeds |
| combined (200, −200) at 900 s | 50 | **2003.8 → 1175.2** | 10.0 = 10.0 | 4.4 = 4.4 | 8 seeds uav_21 at 2016 s, s9 uav_18 at 2069 s, s3 uav_19 at 1329 s |
| combined (200, −200) at 900 s | 100 | 140.6 = 140.6 | 10.0 = 10.0 | 6.9 = 6.9 | none: the line is over it first (`line over it`), all 10 seeds |

Notes:
- In all 30 dispatched flights, the judge's `emergency_covered` names the dispatched drone (`emergency_events.jsonl`).
- At R_COMM 50, no outer-search drone can fly the region until 1329 s. Every earlier try finds no candidate whose route passes the checks, so the response stays above 500 s.
- Inside 10 s at R_COMM 100 is +1 on seeds 3 and 7. Every other seed is equal.
- The 91f002d references come from the final twin batch (`final_twin_91f_20261130/rec_1km/`). That batch was stopped by an outside SIGTERM at 00:12 before its R_COMM 100 seed 10 flights, so those two were flown here on the same `91f002d` tree (`records/91f002d_s10/`).

### Gate 4 detail (twin dry run of `inject_q3r_ab`, R_COMM 100, 3500 s)

| | 91f002d | ab2a26b |
|---|---|---|
| Hard-constraint events | 0 | 0 |
| Closest pair | 22.57 m | 24.34 m |
| Sites | 9 | 9 |
| Inside 10 s by 2400 s | 7 | 8 |
| Outer launches | 25 | 28 |
| Region (−300, −300) at 1300 s: line's footprint over it | 1650.5 s (`sweep_turn` `over_s` 350.5, no turn) | same |
| Emergency dispatch | none | ordered at 1480.2 s: uav_18, part 100000000, `t0` 1490 s, ETA 144 s, over at 1624.5 s; tries from 1300 s found no candidate whose route passed the checks |
| First drone within 20 m of the region | 1765 s (uav_6, a line drone) | 1588 s (uav_18) |
| First drone within 10 m | 3335 s (uav_13) | 1624 s (uav_18) |

The losses and their recoveries are the same on both trees: uav_11 at 900 s, recovered in 454.3 s; uav_9 at 1500 s, recovered in 0 s. In this harness an emergency spawns no site (`spawn_site=False`), so it has no `emergency_covered`; the distances above come from the pose log.

### After the merge: R_COMM 100 seed 10 on `35b0e74` (twin)

Six more flights without a mark, on a tree built from `35b0e74` (same `cdawn/`, `scenarios/`, `tools/` as `ab2a26b`): baseline, fail1, fail2, fail3, gcs_outage and ber_1e-4 at R_COMM 100, seed 10. All six equal the final 91f002d batch (`final_twin_91f_20261130/rec_1km/`, committed in `78657d5`) in metrics, `schedule_flown` and `dist_events` (`identity_s10_result.txt`, records in `records/35b0e74_s10/`). That includes fail2 and ber_1e-4, which gate 2 did not fly. 0 hard-constraint events and 0 drones outside the fence. Counting gate 2, that makes 30 of 30 flights without a mark identical. The two 91f002d seed 10 references flown here (`records/91f002d_s10/`) also equal that batch's own.

## Files

- `build.sh`: builds a code tree from a commit.
- `run2.sh` and `job.sh`: the batch runners. The 24 identity flights and the first 7 effect flights flew with `run2.sh`. After the outside SIGTERM at 00:12 IST stopped both batches, the remaining jobs flew from `queue.txt` with `job.sh`: 33 effect flights, the two gate 4 runs and the two 91f002d seed 10 flights. Every finished record was kept; the four half-flown run dirs were removed and flown again.
- `identity.txt`, `effect.txt` and `gates23.txt`: the flight lists.
- `compare_identity.py` and `compare_effect.py`: the gate checks.
- `records/ab2a26b/`: the 64 records and their fence files.
- `records/91f002d_s10/`: the two 91f002d seed 10 references.
- `gate4/`: the two dry-run summaries.
- `emergency_events.jsonl`: the emergency events of the 40 effect flights.
