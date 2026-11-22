# B11 merged onto `main` (07 D210), twin only

Brief B11 (evaluator parameters at the start and mid-run) was finished on branch `b11-params` in a copy of the repo
(tip `fdfe4e6`, code `6dcfd9f`, based on `7cf05c6`). By then `main` (`a1a4cf3`) had moved 18 commits, including its own
fallback for the same problem (07 D199, D200: a raised `R_SAFE` at the start takes the spacing of
`policy.relay_spacing_fallback` that flies and covers most). This folder is the evidence for the merge, done by the B06
session on 2026-11-22. **Not a review of B11** (CLAUDE.md §8): the checks below are the merge's.

## What B11 brings, and what overlapped

| B11 change (branch id → merged id) | On `main` before? | Kept as |
|---|---|---|
| a loosening live change (R_COMM up, R_SAFE down) keeps the line (D197 → **D206**) | no | B11's |
| an R_COMM drop with no line keeps it searching (D198 → **D207**) | no | B11's |
| no line at the planned spacing: stretch the hop by 0.02 up to 0.95, smallest that fits (D200 → **D208**) | **yes, at the start**: D199/D200 take the fallback that covers most | `main`'s rule at the live R_COMM, now also for a live `T_MAX` drop's successor (B11's part) |
| no line at the start's R_COMM: the line of the next range that has one (D201 → **D209**) | no (refused: no mission) | B11's, with B11's 0.02 grid narrowest first for that line (D210) |

IDs: `main` already held D197–D205 with other meanings, so B11's four are D206–D209 in code, tests, 06, 07, STATUS, its
brief and this folder's text. B11's commit messages and its evidence files keep the branch ids (as the fault-recovery
review did, 07 change log 2026-11-22).

## The one rule chosen (07 D210)

- **At the live R_COMM** (start or live change): `fit_spacing`, `main`'s reviewed rule. Every fallback hop is inside the
  range there, and coverage decides (`main`'s flights: route to the mast up at 0.95).
- **A line built for a higher R_COMM** (D209): the narrowest spacing that flies on B11's grid
  (`relay_spacing_fraction` + k × `policy.relay_spacing_fraction_step`, 0.02, up to the widest fallback). A metre of hop
  above the live range is a link that cannot close. With `main`'s list there, R_COMM 40 got 0.9 at 45 m, hops 40.5 m:
  no link closes at 40 m; the grid gives 0.88, hops 39.6 m, all inside (B11's own line). First merge attempt used the
  list; `tests/test_start_range_fallback.py` caught it.
- `starts.py` prints the line each tree starts with: `starts_main_a1a4cf3.txt`, `starts_b11_fdfe4e6.txt`,
  `starts_merged.txt`. Merged = `main` wherever a line flies at the live range; = B11 wherever the line is built for a
  higher range; T_MAX 10 at 50 is `main`'s (0.95, covers 0.319; B11 0.86, 0.270).

## Results (twin, macOS arm64, merged `c3e6db1`)

**B11's set, 23 cases × seeds 1–3** (`fly_param.py`, as B11 flew round 4, plus A16/A17: R_SAFE 27 and 30 m at
R_COMM 50, refused on `main`), against B11's round 4 on `6dcfd9f`: `compare_round4.md`, flights in `b11set_c3e6db1/`.

- **0 hard-constraint events in all 66 flights flown**; A15 (T_MAX 8) refused by the console on both trees.
- **Identical in every metric: 45 of the 60 flights flown on both.** The 15 that differ are A13 (geolocation error
  only, 0.91 → 1.10 m) and the four cases where the spacing rule acts:
  - A8 (R_SAFE 21, R_COMM 50): connectivity 0.758 → **0.957**, reports inside 10 s 6/7/7 → **10/10/10**, sites 10/10/10
    both (`main`'s 0.95 against B11's 0.82);
  - A3 (R_SAFE 25): 0.868 → **0.893**, inside 10 s 10/10/10 → 9/10/10, sites 10 both;
  - A6 (T_MAX 10 start): sites 2/1/5 → **4/2/5**, connectivity 0.959 → 0.954;
  - B2 (T_MAX 20 → 10 at 300 s): sites 4/2/5 both, connectivity 0.830 → 0.826.
- **A16, A17 (new starts):** 10 of 10 sites on all six flights, connectivity 0.211 and 0.133, reports inside 10 s 0–2:
  the line is built for 55 / 60 m, so its hops (50.6 / 52.8 m) are longer than 50 m and finds come home by
  store-and-forward. Closest pair 32.02 / 35.01 m against R_SAFE 27 / 30. `main` refuses both: no mission.
- `all_home` is false in every flown flight on **both** trees (57 of 57 on B11's): `fly_param.py` stops at mission time
  2400 s with drones on their last sortie; homecoming is judged by B04's check set below.

**Full suite and audits** (`verify_all.txt`): 597 passed, 1 skipped; hardcode, fair-play, ledger and upstream pass.

**T_MAX_BATTERY 8 min at R_COMM 50, as the `uavsim` runner starts it** (no console check; `fly_direct.py`, fleet 20,
seeds 1–3, `direct_tmax8/`): **refused on the merged tree as on `main`** (`no relay spacing from 0.8 to 0.95 x R_COMM
flies; at 0.95: apron`), and `schedule_from_scenario` refuses on manifests of 19 and 20 drones too. A line (built for
90 m, 8 drones) exists only on the twin's full 24 pads, which no organiser fleet has; the console refuses it there (B11
A15). So D209 adds no start the organisers' runner could fly untested.

**Identity where B11 does not act: B04's check set** (`eval_results/b04_worker1_20261118/check_set.sh`: B02's 17
flights, `fail1` at 450 / 675 / 900 s, gate item 2 at 50 / 75 / 100) on `main` `a1a4cf3` and on the merge `c3e6db1`,
each from its own worktree: **20 of 20 result files identical** (`compare_check.py`, paths and wall times ignored),
B04's table identical but for the folder name (`check_set/table_main_a1a4cf3.md`, `table_merged_c3e6db1.md`), gate
item 2's 368 / 352 / 352 runs identical but for wall time; 0 hard-constraint events, every drone home (F10) where the
table judges it. `check_set/compare.txt`.

**Console** (`python -m cdawn.server` from the merged tree, browser): New run at `R_COMM` 30 (refused on `main`) starts;
the feasibility line reads "fleet 20 at R_COMM 30 m: line built for R_COMM 45 m, its 39.6 m hops longer than the range:
finds reported by store-and-forward" (it would have said "86% of the area held connected"); flown to mission time 4:17,
drones launching, closest pair 27.2 m, 0 collisions. A start built for the live range reads as before
(`tests/test_b11_merge_spacing.py`).

## Owed

- **`uavsim`**: none of B11's behaviours has flown there (B11's own note for B05: D206–D209). Separation and timing are
  proven only in `uavsim` (CLAUDE.md §3.1). The cheapest flight that shows most: a start at `R_COMM` 40 (D209, a line
  built for 45 m), with a live `R_COMM` 40 → 100 at 300 s (D206).
- **Review** of B11 and of this merge's D210 by a session that wrote neither (CLAUDE.md §8).
