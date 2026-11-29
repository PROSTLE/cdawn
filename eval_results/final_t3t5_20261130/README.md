# T3 evaluator settings sweep and T5 comparison (twin, 1 km, 2026-11-30): SUBMISSION_PLAN §4

**Twin only**: our simulator on the Mac, never `uavsim`. Tables `table_t3.md` and `table_t5.md` are made by
`summarise_t3t5.py` from `rec_t3/`, `rec_t5/` and T1's records in `../final_20261129/rec_1km/`.

## Set-up

Same code, world, fleet and harness as `../final_20261129/` (`217af60`, flying code of the hand-in `81beeb5`,
`uavsim_forest_1000`, fleet 24, `policy.mode conveyor`, varied seeds, 3500 s, logs deleted after each record).
- **T3 harness:** `harness/fly_t3.py` is T1's `fly.py` plus two things: the overrides JSON may carry `params`
  (R_SAFE in m, T_MAX_BATTERY in min, given to the twin at the start, as an evaluator's `params.yaml` would), and the
  record keeps the twin's `mission_not_possible` event. `harness/fly15_t3.py` is T1's `fly15.py` pointed at it.
- **Settings** (baseline profile, seeds 1-3; one value changed from R_COMM 50 / R_SAFE 20 / T_MAX 20 unless listed):
  R_COMM 40, 75; R_SAFE 15, 25 (at R_COMM 50 and 100); T_MAX 10 (at 50 and 100) and 8 (at 50); R_COMM 40 with
  R_SAFE 35. R_COMM 50 and 100 at the defaults are T1's records for seeds 1-3.
- **T5:** no fixed-role mode exists in the code (B06 step 7's `baseline_fixed` never landed), so this is B06's
  fallback: **`policy.mode frontier`, "our earlier frontier design"; never call it a fixed-role baseline.** T1's harness
  (`h1km/fly15.py ... frontier ...`), baseline and fail1, seeds 1-5, R_COMM 50 and 100; the conveyor rows are T1's
  records on the same seeds.
- **Commands** (in `final_twin_20261129/` beside the repository): `harness/run_after.sh` (waited for T1/T4, then
  `harness/job.sh` over `harness/jobs_a.txt` with 3 workers and `jobs_b.txt` with 6; it also re-flew T1/T4's pre-patch
  records, see `../final_20261129/README.md`), and `jobs_c.txt` (R_SAFE 35) with 1 worker. `rec_t3/conveyor_baseline_r40_s1_t3.json`
  is the first harness test (identical harness except it lacks the network/event fields). 0 flights errored.

## Results (twin, mean ± std over the seeds)

**T3** (`table_t3.md`): **0 hard-constraint events in all 30 new flights** (and in T1's 6). The plan adapts its line
to each setting: the closest pair is R_SAFE + 3.48 to 5.04 m in every flown setting (20.00 m at R_SAFE 15, 30.00 m at 25), and
the longest sortie stays under T_MAX (574.6 s of 600 at T_MAX 10, 454.4 s of 480 at T_MAX 8).
- **R_COMM 40 is flown, not refused** (3 of 3): the hand-in code starts with the R_COMM 45 line at the live 40 (B15-9,
  `9db3ce0`; 07 D209). Sites 3.67 ± 0.58, inside 10 s 2.33, route to the mast 0.559. Q0's `uavsim` refusal at R_COMM 40
  was on pre-B15 code (`352382e`; twin on `352382e` refuses it too, design-only check, 2026-11-29).
- **The refusal case: R_COMM 40 with R_SAFE 35 is refused cleanly** (3 of 3): `mission_not_possible` at t 0 with the
  sentence "no conveyor line fits at R_COMM 40 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: slot
  spacing would be below R_SAFE + buffer ...)", no take-off, every drone on its pad, no error.
- Weak settings, reported as they are: T_MAX 8 at R_COMM 50 finds 1.67 ± 1.15 sites; R_SAFE 25 at R_COMM 50 finds
  5.00 ± 1.73 (10.00 at R_COMM 100); T_MAX 10 finds 7.33 ± 1.53 at 50 and 9.67 ± 0.58 at 100.

**T5** (`table_t5.md`): the conveyor finds 10.00 ± 0.00 sites at both ranges with 0 hard-constraint events; the earlier
frontier design finds 7.20-8.40, reports 0.00-0.40 inside 10 s, holds a route to the mast 0.14 (R_COMM 50) and
0.37-0.42 (100) of airborne time, and **breaks separation in 19 of 20 flights** (20-27 separation violations per cell
of 5, closest pair 2.38 m at R_SAFE 20). Its detection-to-GCS median is 52-88 s (conveyor 161-183 s at R_COMM 50,
8 s at 100), with 0.00-0.40 reports inside 10 s against the conveyor's 4.00-6.80.
