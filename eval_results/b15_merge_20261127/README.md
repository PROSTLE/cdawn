# B15 merge check against `main` (2026-11-27/28, twin only; `uavsim`: not flown) — gate FAILED, not merged

Every number here is the **twin's**. Branch `b15-merge` = `origin/main` `4fd3cee` (code = `a384b63`; `4fd3cee` adds
only the Q1-start docs) + `origin/fix` `1ef6369` (brief B15, the outer search). The merged tree flew on `3382683`; two runs
that stopped with an error were flown again on `8b2e0ce` (the fix below). `main` flew on a detached worktree of `a384b63`.

## What was checked

| Check | How | Result |
|---|---|---|
| Paired seeds | `run_gate.sh` → `km1000_20261123/fly.py` through `b15_20261125/fly15.py` (disk design cache); `uavsim_forest_1000`, fleet 24, conveyor, seeds 1–10, R_COMM 50 / 100, `baseline` / `fail1`: 40 flights per tree | `main_a384b63/`, `merged_3382683/`, `merged_8b2e0ce/` |
| Q1–Q6 dry runs | each tree's `flights_1km_20261127/fly_twin_combo.py` with the inject files there, flight A's layout, 2400 s; re-flown on `main`'s tip too, because `flights_1km_20261127/twin/` is on `4f860a0`, before 07 D246 and D247 | `q_main_a384b63/`, `q_merged_3382683/`, `q_merged_8b2e0ce/` |
| Table and verdict | `python gate.py main_a384b63 merged_3382683 merged_8b2e0ce > gate_table.md` | [`gate_table.md`](gate_table.md) |
| `pytest` | full suite on `3382683` (macOS arm64, `.venv`) | 736 passed, 3 skipped, 1 xfailed (B15's strict xfail, the late wave at R_COMM 100), 0 failed; [`pytest_3382683.txt`](pytest_3382683.txt). After `8b2e0ce`: the residual, GCS, skip, turn, hardcode and fair-play files, 103 passed, 1 xfailed |

The run logs stay local (07 D39): `runs/km1000/` in each worktree, `q_*/twin_logs_*/` here (not committed).

## Gate (from the session that asked for the merge) and result

| Condition | Result |
|---|---|
| 0 hard-constraint events | **FAIL**: 0 in 40 of 40 seeded flights, but **1 in Q2** (`uav_22` flat, below) |
| sites found ≥ `main`'s mean in every cell | pass: 8.60 → 9.80, 8.40 → 9.70, 9.80 → 9.80, 9.80 → 9.80 |
| reports inside 10 s no worse than `main`'s in any cell | **FAIL**: R_COMM 100 `baseline` 7.20 → 6.60 |
| no Q dry run worse than on `main` (fewer sites, fewer inside 10 s, more hard events) | **FAIL**: Q2 4 → 3 sites and 0 → 1 hard event; Q4 10 → 9 sites |

## Paired table, `main` → merged (twin, seeds 1–10)

| R_COMM | profile | sites found | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | hard events |
|---|---|---|---|---|---|---|---|
| 50 | baseline | 8.60 (7–10) → **9.80** (9–10) | 5.50 → 5.60 | 0.826 → 0.797 | 25.00 / 25.00 | 1174.6 / 1174.6 | 0 / 0 |
| 50 | fail1 | 8.40 (6–10) → **9.70** (9–10) | 5.00 → 5.10 | 0.785 → 0.757 | 25.00 / 25.00 | 1174.6 / 1174.6 | 0 / 0 |
| 100 | baseline | 9.80 (9–10) → 9.80 (9–10) | 7.20 → **6.60** | 0.793 → 0.800 | 22.77 / 23.81 | 1174.6 / 1174.6 | 0 / 0 |
| 100 | fail1 | 9.80 (9–10) → 9.80 (9–10) | 6.30 → 6.40 | 0.759 → 0.781 | 22.77 / 23.81 | 1174.6 / 1174.6 | 0 / 0 |

Per seed and per Q run: [`gate_table.md`](gate_table.md). At R_COMM 100 `baseline` the merged tree reports fewer inside
10 s on seeds 1, 4, 7, 8 (7→5, 9→7, 6→5, 8→7) and on none more.

## Q dry runs, `main` → merged (twin, n = 1 each)

| run | sites | inside 10 s | route to the mast | closest pair (m) | hard events |
|---|---|---|---|---|---|
| Q1 outage + BER + new region | 7 → 10 | 6 → 6 | 0.793 → 0.764 | 25.0 / 25.0 | 0 / 0 |
| Q2 live T_MAX 20 → 10 → 20 min | 4 → **3** | 0 → 0 | 0.637 → 0.614 | 25.01 / 24.73 | 0 / **1** |
| Q3 two switch-offs, R_COMM 100 | 9 → 9 | 6 → 6 | 0.649 → 0.664 | 21.86 / 25.0 | 0 / 0 |
| Q4 R_SAFE 15 at R_COMM 100 (overlap apron) | 10 → **9** | 8 → 8 | 0.828 → 0.836 | 20.05 / 18.97 | 0 / 0 |
| Q5 T_MAX 10, rise at 300 s | 4 → 7 | 3 → 5 | 0.824 → 0.825 | 25.02 / 25.01 | 0 / 0 |
| Q6 R_SAFE 25 | 5 → 5 | 5 → 5 | 0.899 → 0.899 | 30.01 / 30.01 | 0 / 0 |

## What failed and why (twin)

1. **A flat battery after a live T_MAX drop (Q2).** `uav_22` launched an early-wave piece at 14.2 s (ordered to land on its
   pad at 966.4 s, 20-minute battery). At the drop to 10 min (300 s), `residual.recall` cut its lane, flew it home on the
   cruise layer by about 450 s, then held it at 70 m over its climb point: no pad descent clear of the new schedule was
   found inside the new limit, so `recall` took "the first clear one", landing at 684.4 s, 670 s after launch. The drone ran
   flat at 590.2 s (sortie 576.0 s, `out_of_charge`). The piece had no open-ground spot (`spot: null`: B15-2's late wave
   needed the drone back on its pad), so the recall had no landing but the pad. On `main` the same drone's recall landed at
   396.1 s. Extract: [`q2_flat_battery.txt`](q2_flat_battery.txt). Likely fix (not built, not flown): `recall` falls back
   to an open-ground spot (`free_spots`, as `abort` does) when no pad descent fits the new limit, rather than to a pad
   descent past it.
2. **Fewer reports inside 10 s at R_COMM 100 undisturbed** (7.20 → 6.60, four seeds worse, none better); route to the mast
   is up slightly (0.793 → 0.800), so the cause is not traced; B15's own records showed the same drop against B14 on
   seeds 1–5 (7.8 → 7.0).
3. **One site fewer in Q2 and in Q4** (n = 1 each).

## Merge-integration bug found and fixed on the branch (`8b2e0ce`)

`main`'s `GCSBrain._routes_clear_with` (07 D242 skips, used again by D247's turn check) builds `residual._RouteCheck` with
`memo=`; B15 rewrote `_RouteCheck` without that argument, so on the merged tree `3382683` the GCS stopped with a
`TypeError` at the first skip or emergency turn while a piece flew: R_COMM 100 `fail1` seed 7 and the Q1 dry run (at the
1300 s new region). `8b2e0ce` gives the argument back and forwards it to `bridge._Check` as `main`'s version did; test
`tests/test_residual_waves.py::test_the_gcs_route_check_takes_a_shared_memo`. Only those two runs reach that call (every
other run would have stopped too), so they alone were flown again; the stopped records stay in `merged_3382683/`.

## Other checks

- **B15-1's lane speed** (`residual.lane_mps`) = max(`policy.search_speed_mps` 6.0, `vehicle.v_max_mps` 10.0 /
  `formation.SLIDE_MARGIN` 1.1) = 9.09 m/s on this manifest: inside the 0–10 m/s that `uavsim_w15_20261116/` measured
  the marker decode over. It would pass 10 m/s only if `vehicle.v_max_mps` were above 11.
- **Conflict resolution** (`a85160f`): `gcs.py` keeps `main`'s `_never_launch` (07 D242) and adds B15's excursion filter;
  both `TurnKeeper.update` hand-over filters keep `main`'s `pad_fits` (07 D236) and add B15's `blocked`. Every B15 order
  (early and late wave) goes through `Planner._order`, which carries D236 and D240; D242's `down_out` is set in the
  shared books loop. STATUS and FLIGHTS_PENDING are `main`'s; B15's 06 and 07 rows appended.
