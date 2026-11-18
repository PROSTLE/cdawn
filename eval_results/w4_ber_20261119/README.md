# Bit-error curve (brief B04 step 3, W4.1, W4.2; 07 D149)

Twin, `uavsim_forest_500`, profiles `bercurve_<rate>` (the operator's rate set from the start of the flight), `R_COMM` 50 and 100,
varied seeds 1-3 (07 D139), fleet `fleet_needed` + 1 (07 D144), flown with
`eval_results/b04_worker2_20261118/fly_ber.sh` from a worktree of a fixed commit; tables from
`eval_results/b04_worker2_20261118/ber_table.py` (logs kept locally under `runs/`).

| folder | code | flights |
|---|---|---|
| `before/` | `7209701` (1e-5, 1e-4, 1e-3, 1e-2, 1e-1) and `162b85a` (3e-3, 3e-2): today's radio | 42 |
| `after/` | `340991c`: fragments and repetition from the measured delivery, lean repeated beacons, launch holds and loss judgements that never trust an explained silence | 42 |

Each `table.md`: one row per flight, then the curve (sums over seeds). "Sites reported": distinct sites detected whose report
reached the GCS; "images whole": detections whose whole image arrived; "inside 10 s": the batch's `in_deadline` (image delivered
inside the report deadline); "launches into a live turn": a bridge ordered or a handed-over turn flown while the turn's owner had
not failed (the gate: none).
