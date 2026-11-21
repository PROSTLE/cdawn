# Airspace per drone (07 D197), 2026-11-21

Twin only, macOS arm64, `.venv` (Python 3.13). Not a `uavsim` claim: separation is proven only in `uavsim`
(CLAUDE.md §3 rule 1); the flight that must show it is at the end.

## What was wrong

One `cdawn.autonomy.safety.Airspace` was shared by the GCS, every agent and the safety layer, in the twin
(`cdawn/twin/sim.py`, `_spawn_vehicle`) and in the `uavsim` runner (`cdawn/backends/uavsim/runner.py`). The GCS
writes `air.sep = R_SAFE + buffer` from the live parameters every plan period, so a live `R_SAFE` reached every
drone's deconfliction at once, without the radio (fair play, CLAUDE.md §3 rule 2: a drone sees only its camera, its
telemetry, the radio and the manifest). And after a live rise to 21 m the safety layer deconflicted at 26 m against a
line planned at 25 m: it fought the line, and two drones on station came to 18.23 m at a sweep turn
(`eval_results/b05_rsafe_20261121/`, R_COMM 100, seed 1).

## The change

- `Airspace.copy()`; each drone gets its own copy and its own `SafetyLayer(cfg, its copy)`, the GCS keeps its own,
  in the twin and in the runner. The fence cache is not carried (it is rebuilt from the copy's own `sep`).
- The drones' layers append to one shared intervention list (`SafetyLayer(..., log=)`), so every reader of
  `sim.safety.interventions` / the runner's `safety_interventions()` (the twin's `mission_end`, B02's check-set
  `fly.py`, eval scripts) still sees all of them in order. No autonomy code reads it. The runner counts each log
  once (by the list, not the layer).
- Conveyor mode (`agent.py`, `on_plan`): `air.sep = min(R_SAFE + buffer from the plan, the line's min_sep_m)`. The
  drone keeps the new value as its own `sep`; the successor line, planned at the new value, brings its own spacing.
  Frontier mode unchanged (`air.sep` = the plan's value).
- `tests/test_airspace_per_drone.py`, four tests, all failing on 7cf05c6 (`newtests_on_7cf05c6.txt`).

## Results

| Check | Result | File |
|---|---|---|
| Full suite (`tools/verify_all.py`) on 7cf05c6 + the fix | 530 passed, 1 skipped; audits PASS | `verify_all.txt` |
| New tests on 7cf05c6's code | 4 of 4 fail (shared Airspace ×2, the GCS's value reached a drone, 26 ≠ 25) | `newtests_on_7cf05c6.txt` |
| B04's gate set (50 flights) and B02's check set (17), 7cf05c6 against 7cf05c6 + the fix | event-identical: 100 / 100 and 34 / 34 logs, 50 / 50 and 17 / 17 result files, table.md and sortie durations identical | `compare_7cf05c6.txt` |
| The same on 84525cb (before B05's I35 merge) | event-identical | `compare_84525cb.txt` |
| Live `R_SAFE` rise at 190 s, `--vary`, R_COMM 100 at 21 / 22 / 23 m and R_COMM 50 at 25 m, seeds 1–3, on the fix | **0 pairs below the live `R_SAFE` in 12 of 12**; closest 24.11 / 24.32 / 24.13 m at 100, 25.0 m at 50 | `rsafe_7cf05c6/table.md` |
| Same rise, 7cf05c6 without the fix, R_COMM 100, R_SAFE 21 | seed 1: **18.23 m** (2.0 s below, both on station); seed 2: none; seed 3: **20.54 m** (0.8 s) | `rsafe_7cf05c6/table.md` |
| Added (not one of the brief's gates): R_COMM 100, R_SAFE 25, seeds 1–3, fix against 7cf05c6 | **both break 25 m** by the same pairs (5 / 1 / 2); worst 24.11 m with the fix, 24.43 m without; time below 5.4 / 1.0 / 2.4 s against 3.6 / 1.0 / 2.0 s | `rsafe_7cf05c6/table.md` |

The `rsafe_84525cb/` flights gave the same numbers on 84525cb.

The gate sets are identical because without a live `R_SAFE` change the GCS's `sep` equals the line's `min_sep_m`
(same `R_SAFE`, same `policy.separation_buffer_m`), and the drones only read the shared value after a plan had
set it to the same number. The 26 m-against-25 m effect needs a live change; Flight 1 (no change) does not fly it.

## Still open

A rise to **25 m or more** (the line's spacing) still needs the unwind of `eval_results/b05_rsafe_20261121/README.md`
§(iii): the line keeps its 25 m spacing to its end. At 25 m and `R_COMM` 100 the line's own closest pair (24.11 m,
seed 1, also the closest pair at 21-23 m) is below the live value. Without this change the drones' layers
deconflicted at 30 m against the line and pushed that pair to 24.43 m; that is the same fight that gave 18.23 m at
21 m, so it is not kept. Both break 25 m; the unwind is the fix. Not this change.

## The `uavsim` flight that must show it (waits for the user)

R_COMM 100, R_SAFE 20 → 21 at about 190 s mission time, fleet from the analyser; judged from the pose log: no
airborne pair below the live `R_SAFE` (20 before the change, 21 after), with `tools/uavsim_bag_check.py`.
