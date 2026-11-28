# Live R_COMM drop 100 → 50 m: hand over to the 50 m line (twin only, 2026-11-29) — **gate failed**

Branch `rcomm-drop`, code `6decd8a` (on `main` `e065d31`), against `main` (`d0d35e3`, the same code; docs-only commits
after `e065d31`). Every number here is the **twin's** (`uavsim_forest_1000`, fleet 24). Nothing was flown in `uavsim`.

## What was tried

On `main`, when R_COMM drops 100 → 50 m in the middle of a run on the 1 km forest, the GCS asks whether a line fits at
50 m using the R_COMM 100 line's own inputs (its pivot at spacing 0.95). That line does not fly at 50 m, so the GCS
answers "no line fits" (07 D207) and the R_COMM 100 line flies on with 94.86 m hops, out of radio range.

The branch asks instead for the line a run would **start** with at 50 m (`Schedule.line_for`: `formation.design_start`
on the scenario's own inputs, so the spacing, band and pivot are chosen for 50 m, as a T_MAX drop's successor is
designed for its limit, 07 D208). That line exists (pivot 1 + 13 slots, 47.5 m hops), so the GCS announces the change
(07 D111, `conveyor_change_announced`) and the R_COMM 50 line becomes the successor. A change of R_SAFE alone, or a
schedule built by hand, designs as before. Tests: `tests/test_rcomm_drop_handover.py` (5 pass, the 1 km one is `slow`).

## Result

`table.md` (from `pair.py`, recomputed from each flight's `events.jsonl` + `judge.jsonl`). `w92` = 
`../w92_params_1km_20261126/fly_w92.py` (varied seeds), `combo` = `../flights_1km_20261127/fly_twin_combo.py` (flight
A's layout, 2400 s, inject `inject/inject_rcomm_drop.jsonl`; flown from a copy with the same content under
`../flights_1km_20261127/inject/`, since removed). Columns are branch / `main`.

| twin flight | sites found | inside 10 s | route to the mast | hard-constraint events |
|---|---|---|---|---|
| w92 100 → 50 at 300 s, seed 1 / 2 / 3 | 7 / 9, 8 / 9, 8 / 9 | 0 / 1, 1 / 1, 2 / 0 | 0.388 / 0.143, 0.388 / 0.144, 0.387 / 0.144 | 0 |
| combo 100 → 50 at 300 s, seed 1 / 2 / 3 | 6 / 8, 5 / 8, 6 / 8 | 3 / 1, 2 / 1, 3 / 1 | 0.385 / 0.145 each | 0 |
| w92 100 → 50 at 300 s → 100 at 900 s, seed 1 (the D207 case) | 7 / 9 | **0 / 4** | **0.417 / 0.608** | 0 |
| 7 runs with no live R_COMM change (R_COMM 100, 50, 40 starts; R_SAFE 24 and T_MAX 10 live; Q1's three disturbances; R_COMM 100 on A's layout) | equal | equal | equal | 0 |

The 7 runs with no live R_COMM change are **event-identical** to `main` (same hash of both logs).

**Gate (brief): route to the mast and reports inside 10 s at or above D207's 0.619 and 4 — failed.** The hand-over
raises route to the mast after a pure drop (0.14 → 0.39) and adds 0–2 reports inside 10 s on A's layout, but:

1. **It costs sites: 1–3 fewer in every drop flight** (mission completion, 25 %).
2. **If R_COMM comes back up (the D207 case), it is worse than `main`**: 0.417 against 0.608, 0 against 4 inside 10 s.
   `main` keeps the R_COMM 100 line, which is valid again at 900 s; the branch has already committed to the 50 m line.
3. D207's 0.619 / 4 came from that drop-and-back run; a pure drop on `main` scores 0.14 and 0–1, so the gate compared
   two different cases. Neither reading passes.

## Why (traced in the logs)

- **The hand-over takes about 25 minutes.** D111 stops launches T_eff (360 s) after the change and lets the old line
  rotate out on its own clock, because the airborne drones (94.86 m apart, out of radio range at 50 m) cannot hear the
  change; the 50 m line starts after the old line's last landing: `successor_t0` 1789.8 s in every flight, against
  a change at 300 s. A T_MAX drop can unwind at once only because every drone sees it in its own battery.
- **The outer search stops while a successor waits** (`residual.Planner.step` orders nothing while `s.successor` is
  set): 11 outer launches against 15 on `main` (w92, all three seeds). That is where the sites go.

## What could still work (not built, estimates)

- Keep the outer search going while the successor waits (each piece checked against the old line and the successor):
  would recover most of the lost sites; the routes' separation check against two lines is new work.
- Only hand over if R_COMM stays down: there is no way to know that; the evaluators may restore it (S22).
- Do nothing (keep D207): `main`'s behaviour; route to the mast 0.14 after a pure drop, sites kept.

## Also measured

Design time at the drop (`Schedule.line_for`, Mac, warm design cache): about 22 s in one GCS step on a process that
has not designed 50 m before (20.5 s of it `fit_spacing`). In `uavsim` that is a 22 s runner stall at the change
(D178 / D232 class); it would need fixing before any flight.

## Files

`jobs.txt`, `one.sh`, `run_all.sh` (7 at a time, venv inside), `pair.py` → `table.md`; `records/w92_branch|base/`,
`records/combo_branch|base/` (per-flight records); logs under `logs/` and each worktree's `runs/w92/` (gitignored).
