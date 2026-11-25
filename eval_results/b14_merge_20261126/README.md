# B14 merged into `main` (07 D235): the twin check on the merged tree

`main` (`f2be581`: D228's two-separation landing spots, the team name, the console title) merged into
`b14-pivot-line` as `c120f9e`. The only code change the merge brings is `residual.free_spots` (D228); the conflicts
were in docs only. Twin only, macOS arm64; `../km1000_20261123/fly.py` on an export of `c120f9e`, fleet 24,
`uavsim_forest_1000`, conveyor, seeds 1–5, varied take-offs. Records in [`records/`](records/).

| twin, `c120f9e` | sites found | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | hard-constraint events |
|---|---|---|---|---|---|---|
| R_COMM 50, baseline | 8.20 | 4.40 | 0.826 | 25.00 | 1174.6 | 0 |
| R_COMM 50, fail1 | 8.00 | 3.40 | 0.723 | 25.00 | 1174.6 | 0 |
| R_COMM 100, baseline | 9.80 | 7.80 | 0.793 | 22.77 | 1174.4 | 0 |
| R_COMM 100, fail1 | 9.80 | 6.20 | 0.741 | 22.77 | 1174.4 | 0 |

- **0 hard-constraint events in 20 flights**, no errors.
- Against the pre-merge tree (`518649d`) on baseline seeds 1–3 (records of `../uavsim_b14_20261124/d232/`):
  - sites, reports inside 10 s and the closest pair are identical in all 6 flights;
  - route to the mast moves 0.827 → 0.8265 at R_COMM 50 and 0.7924 → 0.793 at 100: the landing spots D228 spaces
    further apart.
- R_COMM 100 matches B14-2's table (9.80 / 9.80 sites). At R_COMM 50 these are seeds 1–5 only; B14's 10-seed means
  were 8.60 / 8.50.

Tests on the merged tree: 160 passed (the `uavsim`, residual, bridge, pivot, design-cache, hardcode and fair-play
files). The full suite exceeds 30 min on the Mac.
