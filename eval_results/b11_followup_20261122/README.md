# B11's commits after the merge, checked against `main` (2026-11-22)

After `main` merged B11 at `fdfe4e6` (07 D210, `eval_results/b11_merge_20261122/`), B11's worker rebased the branch
`b11-params` (in the team's private copy of the repository) onto `main` at `19ff025` and pushed four more commits:
`7cfbeac` (his D204), `5198c88` (his D205), `478b8ee` and `70ada9b` (docs and results). His decision numbers are his
branch's own: on `main`, D204 and D205 are other decisions (fault recovery), and his D200–D203 are `main`'s D206–D209.

## What `5198c88` does

When a run starts with no line at its R_COMM, the start-range fallback (`main`'s 07 D209) tries each larger R_COMM'.
`5198c88` makes it try, at each R_COMM', the planned spacing and every step of 0.02 up to the widest of
`policy.relay_spacing_fallback`, as well as those three, taking the narrowest that flies. `7cfbeac` adds: prefer a line
whose hops stay inside the live R_COMM, else the first that flies. The case it fixes: R_COMM 40 / R_SAFE 20 had
skipped to the R_COMM 50 line (hops of 40.0 m, at the edge of the live range). In his twin flights that gave
connectivity 0.314 and 1958 safety-layer actions a flight, against 0.525 and none for the R_COMM 45 line at 0.88.

## Is it on `main`

Yes. `main`'s `formation.design_start` (07 D210) tries, at each R_COMM', the planned spacing and then
0.8 + j x 0.02 up to the widest fallback, narrowest first. `compare_5198c88.py` runs both rules on the same inputs
(twin world, seed 1, every start of R_COMM 30–50 × R_SAFE 15–35 × T_MAX 10 / 20 min that has no line at its own range):

| File | His rule rebuilt with | Same as `main` |
|---|---|---|
| `compare_5198c88_as_built.txt` | `fit_spacing` as on `19ff025`, narrowest first (what he built against) | **20 of 21** |
| `compare_5198c88_on_main_fit_spacing.txt` | `main`'s `fit_spacing`, the spacing covering most (07 D200, `43f0de9`) | 4 of 21 |

* **As built, one start differs:** R_COMM 30 / R_SAFE 15 / T_MAX 20 (his A13). His rule flies the R_COMM 35 line at
  0.95 (33.25 m hops); `main` flies the R_COMM 40 line at 0.84 (33.6 m), because `main`'s grid stops at 0.94 and never
  tries 0.85 or 0.95. Both lines' hops are longer than 30 m. His own twin flights of the two lines (`main`'s line =
  his round 4, `6dcfd9f`): sites 8/7/8 against 8/6/8, connectivity 0.052 both. Nothing to gain; left as it is.
* **Applied as code onto `main`, his commit would undo its own fix.** `main`'s `fit_spacing` now picks the spacing
  covering most, not the narrowest. At R_COMM' 45 that is 0.95 (42.75 m hops). His hop check rejects it, and R_COMM 40
  falls back to the R_COMM 50 line at 0.80 (40.0 m hops). That is the very case `5198c88` was written to fix.
  R_COMM 45 / T_MAX 10 likewise goes one range further (R_COMM' 55 at 0.80, 44.0 m hops, against `main`'s 50 at 0.86,
  43.0 m). In 14 more starts it takes 0.95 at the same R_COMM' where `main` takes the narrowest grid spacing.
* His "prefer hops inside the live range" (`7cfbeac`) never picks a different line from `main`'s narrowest-first
  rule in this grid.

## Taken and left

* **Taken:** his test `test_r_comm_40_takes_the_nearest_range_at_a_finer_spacing`, into
  `tests/test_start_range_fallback.py`. `main`'s own test checked only that the spacing is the narrowest that flies.
  This one fails if R_COMM 40 ever goes back to the R_COMM 50 line. Passes on `main` (7 passed in that file).
* **Left:** the code of `7cfbeac` and `5198c88` (`main` already does this, and the patch would regress on `main`'s
  `fit_spacing`), the scenario key `policy.start_range_spacing_step` (`main` has `policy.relay_spacing_fraction_step`,
  0.02), and the docs and results of `478b8ee` and `70ada9b`. Those use his branch's numbering (D200–D205) and were
  flown on his rebase, not on `main`'s code. His before/after numbers are quoted above with their commits.
* No code changed, so no twin flights were flown for this check. The merge's 66 flights on `c3e6db1` stand
  (`eval_results/b11_merge_20261122/`).

Run: `python compare_5198c88.py <repo> <R_COMM> <R_SAFE> <T_MAX min> [--as-built]`, one start per call. Refused
starts try every range to the ceiling and take about a minute each.
