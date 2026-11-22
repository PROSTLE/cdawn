# B11 sizing: the area the relay chain cannot reach (2026-11-22, code `e4f1c63`, Mac, twin + analyser)

Evidence for brief [B11](../../docs/briefs/B11_search_beyond_the_chain.md).

| File | What |
|---|---|
| `coverage_map.py` | From a run's `events.jsonl` + `judge.jsonl`: 10 m cells any airborne drone (z > 15 m) came within 15 m of (an approximation of the camera's reach), each site found or missed, an SVG map |
| `coverage_s1051866444.txt`, `.png` | That script on the twin console run `runs/uavsim_forest_500_s1051866444_20261122T141431/` (not committed: `runs/` is gitignored). `R_COMM` 50, 20 drones; the user switched `uav_0` off at 143.6 s and set bit-error rate 1e-5 from 358.4 to 519.6 s. 8 of 10 found; sites 9 (174, 205) and 2 (166, 191) missed, both in cells never covered; closest airborne approach 56.0 m and 40.1 m. 0 hard-constraint events (closest airborne pair 25.0 m, longest sortie 1174.4 s) |
| `reach_settings.py`, `.txt` | **Estimate.** B05's `reach_layouts.py` rule (`eval_results/uavsim_b05_20261119/`) over 500 site layouts drawn with the organisers' `place_rois` (pinned upstream clone in `../upstream/uavsim`, read-only), at seven evaluator settings. The manifest has 19 vehicles, so every row flies 19. Spatial reach only; timing not modelled |

Re-run (repo root, `.venv` active):
`python eval_results/b11_corner_20261122/reach_settings.py ../upstream/uavsim eval_results/uavsim_b05_20261119/flight_affc43e/b04check_flight_20261118T190034Z_manifest.json 500`
