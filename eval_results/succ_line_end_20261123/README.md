# The successor after a live R_COMM / R_SAFE change flies (07 D211), twin only

**Found by** the twin dry run for FLIGHTS_PENDING row 2 (R_COMM 40 at the start, 100 at 300 s, R_SAFE 20 → 21 at 900 s).
After the 900 s change the GCS announced a successor line (last entry 28, first take-off 2439.9 s), but
`Schedule.with_change` cut it at the old line end (1897.7 s), so it never launched and nobody flew from 2408 s.
**In `uavsim` it was worse:** row 2 flew on `f6d5fe4` and the runner crashed at mission 900.15 s
(`ValueError: max() arg is an empty sequence`). The runner's end check (`Runner.last_landing_s`) walks every successor,
and the cut successor had `last_entry` 0. The twin batch never calls that check, so the twin did not crash.

**Fix** (`cdawn/autonomy/conveyor.py`):
1. `with_change` ends the successor at `max(old line end, sweep_t0 + pass_s)`, the rule 07 D182 already uses for the
   successor after a `T_MAX_BATTERY` unwind (`_with_tmax`).
2. `last_landing_s` returns None when `last_entry < 1`: a schedule that launches nobody has no landing.

Tests: `tests/test_change_successor_flies.py`. All four fail on `b03d590` (the same autonomy code as `f6d5fe4`) and
pass with the fix. They cover the late change, an early change (R_COMM 100 → 50 at 60 s is also whole only after the old
line end), the runner's end check on row 2's case (raises on `f6d5fe4`), and the guard on its own.

## Results

**Row 2's case** (`uavsim_forest_500`, conveyor, seed 1, fleet 20, R_COMM 40, R_SAFE 20, T_MAX 20 min, inject
`inject_fq2.jsonl`, flown to 4200 s so the successor lands: `fly_twin_fq2.py`, from the B05 session's dry run, with
optional duration and `--patch`):

| | before (`probe_base_4200`) | with the fix (`twin_fq2_fixed_4200`) |
|---|---|---|
| events identical | — | up to 2414.0 s (`same_before.py`: the first successor take-off) |
| take-offs after 2400 s | 0 | 10 (2414.0–2616.0 s) |
| last landing | 2408.2 s | 3791.2 s |
| hard-constraint events (sep / coll / fence / flat / overtime) | 0 | 0 |
| closest airborne pair <300 / 300–900 / >900 s | 27.22 / 25.01 / 25.02 m | same (none below the live R_SAFE: 20, 20, 21 m) |
| sites / inside 10 s | 10 / 9 | 10 / 9 |
| connectivity | 0.729 | 0.788 |
| safety-layer actions | 0 | 88 |
| all home | yes | yes |

The late report was a site found at 1825.8 s while the old line was unwinding, delivered at 2088 s. The fix does not
touch that. The connectivity rise comes from the successor's connected airborne time being added to the average.
`probe_patched_4200` is the same flight with the fix applied by wrapping (`patch_d182.py`), flown before the user
agreed to change the code. It is event-identical to `twin_fq2_fixed_4200`, which runs on the committed tree (with
`fb7ec58`).

**B11's announced-change cases** (`fly_param_long.py` = B11's `fly_param.py` flown to 4200 s, console fleet, seeds 1–3;
`run_b11cases.sh`, table `b11cases_table.md` from `b11cases_table.py`; base `b03d590`, new = the fix on `fb7ec58`):
- R_COMM 100 → 50 at 300 s: the successor now flies (launches 20 → 35). Sites 9/8/8 → **10/10/10**, inside 10 s
  0/0/0 → 1/2/2, connectivity 0.197 → 0.514.
- R_SAFE 20 → 25 at R_COMM 100: launches 20 → 34. Sites 9/8/8 → **10/10/10**, inside 10 s 9/4/8 → 10/6/10,
  connectivity 0.627 → 0.772.
- R_SAFE 20 → 25 at R_COMM 50: no line fits after the change (no successor), so identical.
- All 18 flights: 0 hard-constraint events, closest pair ≥ the live R_SAFE, every drone home. The last landing moves
  from 2041.6 / 2053.2 s to 3414.8 / 3410.2 s.
- The `last_sortie_end_t` field in these JSON files holds the sortie's `end` label ("landed"); the table reads the time
  from each flight's judge log instead (the driver is fixed for any later run).

**Identity where no change is announced: B04's check set** (`eval_results/b04_worker1_20261118/check_set.sh`) on
`b03d590` and on `b03d590` + the `with_change` part of the fix, each from its own worktree. **20 of 20 result files
identical**, B04's table identical but for the folder name (`check_set/table_base.md`, `table_new.md`), and gate item 2
identical at 50 / 75 / 100 (`check_set/compare.txt`). The `last_landing_s` guard acts only where the code raised
before, so it cannot change a flight that finished.

## Cost and what is owed

- A late tightening change makes the mission longer: the last landing moves to about 3400–3800 s. The `uavsim` runner
  stops at `mission.duration_s` (2400) or `--duration`. Row 2's script used 3600, which would end the run with the
  successor in the air. **Re-fly row 2 on the fixed commit with `--duration 4200`.** Whether the runner should extend
  its own end to the last landing is a separate question (B09's file, not changed here).
- Separation of the successor in `uavsim` is unproven until that re-flight (CLAUDE.md §3 rule 1).
- Raw logs (`twin_logs/`, `b11cases/*/logs/`) are not committed: they hold absolute paths in `provenance` and are
  about 14 MB a flight.
