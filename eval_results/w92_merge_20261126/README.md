# W9.2 fixes merged into main (2026-11-26, twin)

`main` `9e0bb76` (mission log, console labels) merged with branch `w92-f5-landout-skip` `859fe73` (W9.2 F1, F2, F3, F5 and
the F5 follow-up, 07 D236–D240, D242–D244) as `b37383d`. Conflicts: `cdawn/twin/sim.py` (the mission log's start and
F2's `mission_not_possible` event added at the same place, both kept) and appended rows in docs/06, docs/07, STATUS (both
kept). F5's "no rise after a drop" was D241 on its branches; `main` had given D241 to the mission log, so it is D244 here
(code, tests, docs/06, docs/07, STATUS). `eval_results/w92_params_1km_20261126/` keeps D241 as flown.

**Check (twin, macOS arm64):** `run_check.sh` flies seed 1, `baseline`, fleet 24, `uavsim_forest_1000` on the merge
(`../cdawn_w92merge`) and on the branch tip (`../cdawn_w92tip`, detached at `859fe73`): R_COMM 50, R_COMM 100,
R_COMM 100 + R_SAFE 15, and T_MAX 10 → 20 min at 300 s. `main`'s extra commits only add logging and console labels, so
each pair must be event-identical. `pair_merge.py` recomputes the table from each run's events.jsonl + judge.jsonl.
The first queue lost four records to a full disk (`check_try1.log`); those four were flown again.

Twin, W9.2 merge into main against the W9.2 branch tip, recomputed from each run's events.jsonl + judge.jsonl.

| flight | merge commit | tip commit | events | sites found | inside 10 s | route to the mast | closest pair (m) | hard-constraint events | hash merge / tip | event-identical |
|---|---|---|---|---|---|---|---|---|---|---|
| rc100_rs15_tm20_n24_baseline_s1_chk | b37383d | 859fe73 | 6786 / 6786 | 8 / 8 | 6 / 6 | 0.8281 / 0.8281 | 20.02 / 20.02 | 0 / 0 | 3eb02dd99362 / 3eb02dd99362 | yes |
| rc100_rs20_tm20_n24_baseline_s1_chk | b37383d | 859fe73 | 6757 / 6757 | 10 / 10 | 7 / 7 | 0.7930 / 0.7930 | 23.55 / 23.55 | 0 / 0 | 7f113767b2d5 / 7f113767b2d5 | yes |
| rc50_rs20_tm10_n24_baseline_s1_chk_tm10to20 | b37383d | 859fe73 | 7005 / 7005 | 6 / 6 | 4 / 4 | 0.8240 / 0.8240 | 24.71 / 24.71 | 0 / 0 | 08cf78f03a5c / 08cf78f03a5c | yes |
| rc50_rs20_tm20_n24_baseline_s1_chk | b37383d | 859fe73 | 6688 / 6688 | 8 / 8 | 5 / 5 | 0.8265 / 0.8265 | 25.0 / 25.0 | 0 / 0 | 5bf7018f4c09 / 5bf7018f4c09 | yes |

All event-identical with 0 hard-constraint events: yes

Full `pytest` on `b37383d`: 707 passed, 3 skipped, 1 warning in 2903.95s (0:48:23)
