# B05: the runner stall after a loss, measured and fixed (07 D178)

Twin only, macOS arm64, `.venv`. Every script runs from the repository root; `<scratch>` is any directory outside the
repository.

## The cause (code before D178, `c5acba9`)

B05 step 2's `uavsim` switch-off flight (`../uavsim_b05_20261119/switchoff/flight_e65d962/`) froze the runner for
10–21 s of simulation time four times after the loss while ArduPilot flew on. The same case in the twin (fleet 20,
`R_COMM` 50, seed 1, entry 17's drone switched off at 700 s):

| File | What it shows |
|---|---|
| `time_steps.py` → `time_steps_old.txt` | every GCS step after the switch-off took **44.6–91.9 s** wall (25.2 s, then 2.6 s once the hole moved on); no agent step over 0.5 s |
| `prof_bridge.py <scratch>/case17.pkl` → `profile_old.txt` | one `bridge.plan` call 180 s, all of it in `clear_span` → `hits` → `Schedule.where`; it also writes the case (`case17.pkl`) the other scripts read |
| `stage2.py` → `stage_counts_old.txt` | 99 % of the samples checked are the landing loop's: for 68,138 descent times it re-checked the whole wait over the pad |

## The fix (exact: the same routes)

- `plan`'s landing loop and `recall`'s pad descent: the samples before a descent time `td` (waiting over the pad) do not
  depend on `td`, so they are checked once, in order, and a blocked one ends that leave's search (every later descent
  waits through it); each `td`'s descent column is checked once per search.
- `_Traffic.at`: a scheduled drone seen back on its pad after its take-off stays there (`Schedule.where`), so later
  samples use the pad setpoint without calling `where`.
- `_Memo`: `where` memoised per (time, entry, pad) for one search, and `conflicts_low`'s per-sample answer memoised: a
  search asked for the lost entry's slot point at the same samples once per launch time and leave tried.
- The runner logs `runner_slow_step` (`part` "gcs" or the drone, `wall_s`, `sim_s`) when a GCS or agent step takes
  more than `SLOW_STEP_S` (1.0 s wall). Logging only.

## Evidence that it is exact and fast

| File | Result |
|---|---|
| `xcheck.py <scratch> 6` → `xcheck.txt` | new `plan` and `recall` against `c5acba9`'s (written from `git show`): **53 of 53 identical** (35 `plan` cases at `R_COMM` 50 and 100 plus step 2's case; 18 `recall` cases, `T_MAX_BATTERY` dropped to 10 or 15 min at 780–1300 s); slowest new search **2.34 s** against 134.8 s old, six cases at a time. `xcheck_split_only.txt`: the same on the landing split alone (35 of 35 identical, slowest 11.8 s) |
| `time_steps_new.txt` | GCS steps after the switch-off **1.3–2.0 s** wall (were 44.6–91.9 s), 0.6 s later (were 2.6 s) |
| `tests/test_bridge_search_cost.py` | the old route for a recorded case with ≤ 20,000 separation checks (`hits` calls): 9,063 new, 717,854 on `c5acba9`; two `recall` cases 5,473 and 3,244 new, 488,605 and 242,164 old; `_Traffic.at` equal to `where` at every sample asked out of order. Fails on `c5acba9`, passes on the fix |
| `diff_runs.py <old out> <new out>` → `gate_diff.txt` | B04's gate flights (`../b05_recall_20261119/fly_b05gate.sh`, 50 flights) on `c5acba9` and on `c5acba9` + the fix: **100 of 100 logs event-identical** apart from provenance and wall-time fields (19 bridges flown, 2,011 searches with none); result files and sortie table identical |
| `checkset_diff.txt`, `checkset_table.md` | B02's check set (17 flights) on both: **tables identical**, 34 of 34 logs event-identical |
| `verify_all.txt` | `python tools/verify_all.py` on the fix: PASS, 470 passed, 1 skipped |

## After D178: the `T_MAX_BATTERY` drop (2026-11-20)

The combined `uavsim` flight (`../uavsim_b05_20261119/combined/flight_9c1bffc/`) logged no `state` for 2.0 s and 2.64 s
just after its drop. `time_drop.py <code root>` flies that case in the twin (fleet 20, `R_COMM` 50, seed 1, the flight's
`inject_combined.jsonl`) and prints every step over 0.5 s wall from 1200 s. At the drop every agent's step takes 0.5–3.5 s
(the unwind, the land-outs and the recall, each drone on its own). They sum to **13.9 s on `9c1bffc` (`time_drop_old.txt`)
and 14.0 s on `8815fa2` (`time_drop_new.txt`)**; the GCS step takes 0.7 s. D178 does not change this cost. Not fixed here.
