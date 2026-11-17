# Review of brief B03 — scripts and output (2026-11-17)

The review is in [the brief](../../docs/briefs/B03_apron_and_fleet_scaling_in_uavsim.md) under `## Review`
(07 D107). Run from the repository root with the project's virtualenv; the archives are in
`../uavsim_runs/` (outside the repository, 07 D53).

| File | What | Command |
|---|---|---|
| `bag_check_all.txt` | `tools/uavsim_bag_check.py <archive> --r-safe 20 --t-max-s 1200` on all 14 B03 archives: samples, closest airborne pair, exit code, longest sortie, end offset | the tool, per archive |
| `recompute.py`, `recompute_scale.txt` | real-time factor of the hold window from the `clock` rows, every drone airborne in the hold from the pose bag, and the organisers' own start and end stamps | `python eval_results/b03_review_20261117/recompute.py scale <evidence folder> <archive>` |
| `recompute_apron.txt` | per landing, from the pose bag alone: over the pad on the return layer, descent start, on the ground; lift-off to lift-off | `… recompute.py apron <evidence folder> <archive>` |
| `takeoff_delay.py`, `takeoff_delay.txt` | launch command → NAV_TAKEOFF → velocity control for the 87 take-offs in B03's `summary.json` files | `python eval_results/b03_review_20261117/takeoff_delay.py` |
| `overshoot.py`, `overshoot.txt` | how far each drone ran past its hold point, from the pose bag, by braking rate | `… overshoot.py <evidence folder> <archive>` |
| `budget_timing.py`, `budget_timing.txt` | `formation.design` and `formation.step_timing` for landing budgets 34–45 s and take-off 19 and 27 s at `R_COMM` 50, 75, 100 (analyser output, not a flight), and where a step's time goes | `python eval_results/b03_review_20261117/budget_timing.py` |
| `verify_all.txt` | `python tools/verify_all.py` at `cd4cc01` | |

The packaging gate was re-run on the simulator machine in a new container of the organisers' image
(their repository mounted read-only; the container removed afterwards): `import scipy.spatial` fails
before the install; `bash scripts/install_in_container.sh /tmp/deps` takes 3.7 s; then
`python3 -m pytest -q -p no:cacheprovider tests/test_uavsim_*.py` gives 34 passed.
