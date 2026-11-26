# W9.2 on the 1 km forest: evaluator parameters at the start and live (twin only)

2026-11-26, development Mac (macOS arm64, `.venv`), branch `w92-params-1km` cut from `origin/main` `0f7bbf6` (B14
merged, 07 D235); every record's provenance says `code_version 0f7bbf6`. **Every number below is the twin's**
(`cdawn/twin`, world `uavsim_forest_1000`). A twin result is a claim about the twin until `uavsim` flies it (CLAUDE.md
§3 rule 1); separation and sortie times are proven only in `uavsim` (07 D72). The twin predicted both 1 km `uavsim`
flights of B14 closely (`../uavsim_b14_20261124/`).

## Why

The evaluators set `R_SAFE`, `R_COMM` and `T_MAX_BATTERY` in `params.yaml` at the start of a run ("we will modify
these", 03 S22) and want live changes from the panel without a restart (S25); an infeasible input may be flagged (S32).
On 1 km only the defaults had been checked (R_SAFE 20, R_COMM 50 and 100, T_MAX 20 min, fleet 24). Plan W9.2, gate:
"mission runs or flags infeasible with numbers; never crashes, never stalls".

## How

`fly_w92.py` is `../km1000_20261123/fly.py` (same metrics, fence margin, record fields, `vary` seeds, conveyor) plus
R_SAFE, T_MAX_BATTERY, fleet and a list of live changes applied through the twin's own panel method
`sim.set_param(name, value)` (`r_comm`, `r_safe`, `ber`, `loss`, `t_max_battery_min`) before the step they fall in.
It also records, per flight:

* `console`: the panel's New run for the same inputs (`cdawn.server.app.console_run`): accepted with a fleet, or the
  sentence it flags (S32), and its wall time on this Mac (design time; cold cache unless the line was designed before);
* `line`: the line the GCS flies (`relay.feasibility_of`): pivot or band, link + search slots, `fleet_needed`, share of
  the area covered, the R_COMM it was built for;
* `changes`: per live change, whether the console's sliders would offer it (scenario `console:` block; the live
  R_SAFE top `server.r_safe_live_top(s.air.sep, 40)` and `r_safe_refusal`, 07 D215, the expression `app.py:634`
  uses), the value in force, and the reactions logged after it (`conveyor_change_kept` / `_announced`,
  `conveyor_tmax_gcs`, each drone's `conveyor_change`, `sortie_limit_drop`);
* `phases`: closest airborne pair between consecutive changes against the R_SAFE in force (the twin judges separation
  against the live R_SAFE).

```bash
cd eval_results/w92_params_1km_20261126
./run_all.sh                 # every line of jobs.txt, 6 flights at once (xargs -P 6 -L 1); records/ , logs runs/w92/
python summarise.py > tables.md
```

Step 2: seeds 1 and 2, profile `baseline`, fleet 24 unless stated, plus the defaults (R_COMM 50 and 100) as reference
rows from the same harness. Step 3: seed 1, a change at 300 s and its reverse at 900 s (BER and loss: 600 s to 900 s).
33 flights, 4.0–14.1 min wall each; the twin stops at `mission.duration_s` 2400 s, where the 1 km line is still
unwinding, so "all home at 2400 s" is False in every flight, as in `fly.py`'s records (07 D231 (3)).

## Step 2: start values (twin)

R_COMM / R_SAFE / T_MAX / fleet; "design wall" is the console New run's wall time on this Mac (warm cache: 5–34 s).

| R_COMM / R_SAFE / T_MAX min / fleet | seed | console New run (S32 flag), design wall | line the GCS flies | sites found | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | fence margin (m) | hard-constraint events | all home at 2400 s | wall (min) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 / 20 / 20 / 24 | 1 | accepted, fleet 24 (33.9 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 8/10 | 5 | 0.827 | 25.0 | 1174.2 | 27.37 | 0 | False | 4.1 |
| 50 / 20 / 20 / 24 | 2 | accepted, fleet 24 (31.4 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 10/10 | 3 | 0.827 | 25.0 | 1174.2 | 27.88 | 0 | False | 4.0 |
| 100 / 20 / 20 / 24 | 1 | accepted, fleet 24 (5 s) | pivot ±82.7°, 1+10 slots, needs 14, 68.7% | 10/10 | 7 | 0.793 | 23.55 | 1174.4 | 24.93 | 0 | False | 7.5 |
| 100 / 20 / 20 / 24 | 2 | accepted, fleet 24 (5 s) | pivot ±82.7°, 1+10 slots, needs 14, 68.7% | 10/10 | 8 | 0.793 | 23.27 | 1174.4 | 25.58 | 0 | False | 7.5 |
| 30 / 20 / 20 / 24 | 1 | FLAG: fleet 24 cannot fly the conveyor line at R_COMM 30 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: gate relay cannot stand R_SAFE + buffer clear of the pads within the radio spacing) (312.8 s) | none: `Simulation()` raises ValueError, no flight | — | — | — | — | — | — | — | — | — |
| 30 / 20 / 20 / 24 | 2 | FLAG: same sentence | none: `Simulation()` raises ValueError, no flight | — | — | — | — | — | — | — | — | — |
| 40 / 20 / 20 / 24 | 1 | FLAG: fleet 24 cannot fly the conveyor line at R_COMM 40 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: two drones come within 17.6 m, below R_SAFE + buffer) (488.0 s) | none: `Simulation()` raises ValueError, no flight | — | — | — | — | — | — | — | — | — |
| 40 / 20 / 20 / 24 | 2 | FLAG: same sentence | none: `Simulation()` raises ValueError, no flight | — | — | — | — | — | — | — | — | — |
| 75 / 20 / 20 / 24 | 1 | accepted, fleet 24 (496.7 s) | pivot ±48.7°, 1+15 slots, needs 21, 72.4% | 6/10 | 5 | 0.900 | 24.3 | 1174.4 | 27.76 | 0 | False | 11.8 |
| 75 / 20 / 20 / 24 | 2 | accepted, fleet 24 (494 s) | pivot ±48.7°, 1+15 slots, needs 21, 72.4% | 10/10 | 10 | 0.900 | 24.45 | 1174.4 | 27.89 | 0 | False | 11.7 |
| 50 / 15 / 20 / 24 | 1 | accepted, fleet 24 (379.4 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 9/10 | 5 | 0.813 | 20.0 | 1171.8 | 27.45 | 0 | False | 9.6 |
| 50 / 15 / 20 / 24 | 2 | accepted, fleet 24 (382.4 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 10/10 | 4 | 0.814 | 20.0 | 1172.0 | 27.89 | 0 | False | 9.7 |
| 50 / 25 / 20 / 24 | 1 | accepted, fleet 24 (636.5 s) | pivot ±47.3°, 1+15 slots, needs 21, 44.4% | 3/10 | 3 | 0.897 | 30.01 | 1176.8 | 33.2 | 0 | False | 13.8 |
| 50 / 25 / 20 / 24 | 2 | accepted, fleet 24 (632.7 s) | pivot ±47.3°, 1+15 slots, needs 21, 44.4% | 6/10 | 6 | 0.897 | 30.0 | 1177.0 | 33.2 | 0 | False | 13.8 |
| **100 / 15 / 20 / 24** | 1 | accepted, fleet 24 (343.4 s) | pivot ±83.8°, 1+11 slots, needs 16, 75.2%, **apron overlap** | 10/10 | 4 | 0.823 | **12.0** | 1172.0 | 26.34 | **13 separation violations** | False | 9.4 |
| **100 / 15 / 20 / 24** | 2 | accepted, fleet 24 (343.9 s) | same line | 9/10 | 7 | 0.823 | **12.0** | 1172.0 | 27.79 | **13 separation violations** | False | 9.4 |
| 100 / 25 / 20 / 24 | 1 | accepted, fleet 24 (421.8 s) | pivot ±83.8°, 1+10 slots, needs 14, 67.9% | 9/10 | 6 | 0.785 | 30.0 | 1176.8 | 24.55 | 0 | False | 13.0 |
| 100 / 25 / 20 / 24 | 2 | accepted, fleet 24 (422.9 s) | pivot ±83.8°, 1+10 slots, needs 14, 67.9% | 10/10 | 8 | 0.785 | 30.0 | 1177.2 | 27.77 | 0 | False | 13.0 |
| 50 / 20 / 15 / 24 | 1 | accepted, fleet 24 (390.2 s) | pivot ±78.8°, 1+10 slots, needs 15, 32.8% | 8/10 | 4 | 0.755 | 24.73 | 874.4 | 25.84 | 0 | False | 10.0 |
| 50 / 20 / 15 / 24 | 2 | accepted, fleet 24 (388.1 s) | pivot ±78.8°, 1+10 slots, needs 15, 32.8% | 8/10 | 2 | 0.755 | 24.81 | 874.4 | 27.76 | 0 | False | 10.0 |
| 50 / 20 / 10 / 24 | 1 | accepted, fleet 24 (333.5 s) | pivot ±78.8°, 1+6 slots, needs 11, 11.5% | 5/10 | 1 | 0.734 | 25.0 | 574.4 | 27.76 | 0 | False | 9.1 |
| 50 / 20 / 10 / 24 | 2 | accepted, fleet 24 (330.5 s) | pivot ±78.8°, 1+6 slots, needs 11, 11.5% | 2/10 | 1 | 0.734 | 25.0 | 574.4 | 27.79 | 0 | False | 9.0 |
| 50 / 20 / 20 / 12 | 1 | accepted, fleet 12 (680.3 s) | pivot ±78.8°, 1+8 slots, needs 12, 20.9% | 3/10 | 3 | 0.956 | 25.01 | 1174.4 | 28.36 | 0 | False | 13.3 |
| 50 / 20 / 20 / 12 | 2 | accepted, fleet 12 (678.3 s) | pivot ±78.8°, 1+8 slots, needs 12, 20.9% | 2/10 | 2 | 0.956 | 25.01 | 1174.6 | 28.36 | 0 | False | 13.3 |
| 50 / 20 / 20 / 18 | 1 | accepted, fleet 18 (758.9 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 5/10 | 1 | 0.611 | 25.0 | 1174.4 | 28.36 | 0 | False | 14.1 |
| 50 / 20 / 20 / 18 | 2 | accepted, fleet 18 (756.7 s) | pivot ±78.8°, 1+13 slots, needs 18, 50.2% | 3/10 | 2 | 0.611 | 25.01 | 1174.4 | 27.79 | 0 | False | 14.1 |

Every hard-constraint count is collisions + separation violations + fence exits + flat batteries + sorties over
`T_MAX_BATTERY`; no flight had a tolerated overtime sortie. `summarise.py` prints the same table from `records/`.

## Step 3: live changes (twin, seed 1)

Reference: the undisturbed seed-1 flight at R_COMM 50 found 8/10, 5 inside 10 s, route to the mast 0.827, 37 line
take-offs; at R_COMM 100, 10/10, 7, 0.793.

| change | applied at (s), value in force | console slider offers it (bounds) | reactions logged | closest pair per phase vs R_SAFE in force (m) | sites found | inside 10 s | route to the mast | longest sortie (s) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|---|
| R_COMM 50 → 100 → 50 | 300 s 100, 900 s 50 | yes, yes [10, 100] | 300.2 s `conveyor_change_kept` "still valid"; 900.2 s `conveyor_change_kept` "still valid" | 25.97 / 25.01 / 25.0 vs 20 | 8/10 | 5 | 0.838 | 1174.2 | 0 |
| R_COMM 100 → 50 → 100 | 300 s 50, 900 s 100 | yes, yes [10, 100] | 300.2 s kept "no line fits" (07 D207); 900.2 s kept "still valid" | 22.3 / 25.0 / 25.01 vs 20 | 10/10 | 4 | 0.619 | 1174.4 | 0 |
| R_COMM 50 → 30 → 50 | 300 s 30, 900 s 50 | yes, yes [10, 100] | 300.2 s kept "no line fits"; 900.2 s kept "still valid" | 25.97 / 25.01 / 25.0 vs 20 | 8/10 | 2 | 0.613 | 1174.2 | 0 |
| R_SAFE 20 → 24 → 20 | 300 s 24, 900 s 20 | 24: yes [5, 24]; 20: yes **[5, 28]** | 300.2 s `conveyor_change_announced`, last_entry 18, **successor_t0 None**, 24 drones log `conveyor_change`; 900.2 s kept "still valid" | 25.97 / 25.01 vs **24** / 26.59 vs 20 | 9/10 | 2 | **0.379** | 1174.2 | 0 |
| T_MAX 20 → 10 → 20 min | 300 s 10, 900 s 20 | yes, yes [10, 20] | 300.2 s `conveyor_tmax_gcs`, kind t_max_unwind, effect step 14; 900 s: none | 25.97 / 25.01 / 25.01 vs 20 | **1/10** | 1 | 0.723 | 574.4 | 0 |
| BER 1e-3, 600–900 s | 600 s 0.001, 900 s 0 | yes, yes [0, 1] | none expected (radio only) | 25.01 / 25.02 / 25.0 vs 20 | 8/10 | 5 | 0.827 | 1174.2 | 0 |
| packet loss 20 %, 600–900 s | 600 s 0.2, 900 s 0 | yes, yes [0, 1] | none expected (radio only) | 25.01 / 25.02 / 25.0 vs 20 | 8/10 | 5 | 0.827 | 1174.2 | 0 |

Every change was logged as a `disturbance` `param` event at its time with the value in force, and every R_COMM /
R_SAFE / T_MAX change got a GCS reaction in the same tick (300.2 s, 900.2 s); a T_MAX rise has no reaction (F5).
BER and loss: the four reports in the 600–900 s window arrived in 0.22–0.24 s, plus the find made at 591 s whose
report took 80 s in the undisturbed flight too; no report was lost.

## Findings (twin; no code changed in this task)

**F1, hard constraint: R_SAFE 15 at R_COMM 100 flies take-off/landing pairs 12 m apart (13 separation violations per
flight, both seeds).** `records/rc100_rs15_tm20_n24_baseline_s{1,2}.json`, logs
`runs/w92/rc100_rs15_tm20_n24_baseline_s1/` (gitignored). The designer chose apron mode `overlap` (a take-off during
a landing, period 82.93 s) with the launch order `(0, 10, 4, 19, 6, 17, 5, 13, 1, 23, 11, 12, 7, 16, 22, 18)`,
picked by `formation.overlap_matrix` so that each launching pad's departure track stays R_SAFE + buffer from the pad
landing at the same time (`formation.py:1173`, `_launch_order`, `:1355–1363`). **Nothing outside `formation.py` reads
`Chain.launch_order`**: the schedule hands entries to drones in manifest pad order (entry 1 uav_0, 2 uav_1, …, 17
uav_0), so the launch at step j overlaps the landing on the pad two places along, 12 m away. Every violation is
uav_k taking off while uav_k+2 descends onto its pad: first at 652.0 s (uav_0 off its pad at 650.6 s, uav_2 landing
632.4–661.4 s), 12.02–12.10 m, then every ~83 s. Every other line in this batch is `sequential` and clean. The schedule
and roster are the same code in the `uavsim` runner, so `uavsim` would fly the same turn order (prediction). Any input
whose line is `overlap` is exposed; the console accepts it. Fix (not built): hand turns in `launch_order`, or refuse
`overlap` until it is honoured. **Fixed later the same day (07 D236): see "F1 fix" below.**

**F2, no line below about R_COMM 45 on 1 km, and a scripted start then raises.** R_COMM 30 and 40 (any seed): no line
at the live range, and 07 D209's range fallback looks only for lines over the whole area (none exists on 1 km), so it
falls through to `fit_partial` at the live R_COMM, which fails too (`formation._design_start_search`, `:1446–1459`).
The console's New run flags it with a sentence and the check that failed (S32), after 313 s / 488 s of design. But
the twin's `Simulation.__init__` (`cdawn/twin/sim.py:150`) and the `uavsim` runner's `connect()` → `_build_conveyor()`
(`cdawn/backends/uavsim/runner.py:355`) call `schedule_from_scenario` without a handler: a `params.yaml` with R_COMM 30
or 40 ends the run with a `ValueError` traceback before any drone connects. No drone flies, so nothing is unsafe, but
it is neither a mission nor a clean flag in the run's own log. On 500 m D209 flew R_COMM 40 with the next range's line
(sites 10/9/10); on 1 km it does not. Fix options (not built): try the band / pivot at R_COMM + k × 5 m as D209 does
for whole-area lines; or log the refusal as an event and fly the frontier fallback.

**F3, the live R_SAFE cap is computed from the live value, not from the running line.** `app.py:634` (and the init
payload, `:308`) caps a live R_SAFE at `r_safe_live_top(s.air.sep, 40)`; the GCS sets `air.sep = live R_SAFE + buffer`
on every plan tick (`gcs.py:841`), and `air` is the same object (`sim.py:138–140`). After a live rise to 24 m the cap
reads 28 m (the reverse change above shows bounds [5, 28]), while the line in force still holds pairs only at 25.0 m
(no successor, F4). A second live rise to 25–28 m would be accepted and leave pairs below the new R_SAFE (07 D215
measured 25.0 m pairs after 30 / 40 m). Not flown here (07 D215's own case). Fix (not built): cap from the running
line's built spacing (`gcs.turns.s.inp.min_sep_m`), not from `air.sep`.

**F4, a live R_SAFE rise on 1 km leaves no line for the rest of the run.** 20 → 24 at 300 s: the change is announced
(D111), launches stop after entry 18 (last take-off 614 s, 18 against 37 undisturbed) and `successor_t0` is None:
`Schedule.with_change` designs the successor with `formation.design` on the running line's inputs (the same pivot
shape) at R_SAFE 24 (`conveyor.py:650`), with no new band / pivot search (`design_start`, `fit_partial`), and that
returned no line it could build. The reverse to 20 at 900 s is kept as "still valid", so the line never restarts. 0
hard-constraint events (25.01 m against 24 while it holds), 9/10 sites mostly carried home by store-and-forward
(latencies 237–475 s), route to the mast 0.379 against 0.827, 2 inside 10 s against 5.

**F5, a live T_MAX drop flies a 10-minute successor line but stops the outer search, and a rise is ignored.** 20 → 10
min at 300 s: `conveyor_tmax_gcs` (t_max_unwind, effect step 14), the line flies on to 2046 s (35 take-offs, longest
sortie 574.4 s), but outer-search launches end at 118 s (4 against 7 undisturbed) and 1 site reaches the GCS (8
undisturbed). The rise back to 20 min at 900 s has no reaction: `_conveyor_tmax` acts only on `tm < built` (`gcs.py`),
so the 10-minute line flies to the end. Starting at T_MAX 10 gives 5 and 2 sites (step 2). Not a safety issue (0
events, no tolerated overtime).

**F6, observations, not traced.** (a) R_SAFE 25 at R_COMM 50 starts a narrower pivot (±47.3°, 44.4 % of the area,
needs 21): 3 and 6 sites against 8 and 10 at R_SAFE 20. (b) Fleet 18 (= `fleet_needed`) flies the same 1 + 13 line as
fleet 24 but with no spare: 1 outer-search launch against 7, 246 `bridge_none` events, route to the mast 0.611, 5 and
3 sites. (c) Start-up design time on a cold cache: the console New run took 313–759 s on this Mac (fleet 18: 759 s);
the `uavsim` runner builds before `t_start` (B14 F3), so no mission time is lost, but a console New run waits that long.
(d) R_COMM 100 → 50 live keeps the R_COMM 100 line with its 94.86 m hops out of radio (07 D207): route to the mast 0.619.

## Do the console's slider bounds match what works on 1 km?

| Slider (scenario `console:`) | Bound | On 1 km (twin) | Change proposed |
|---|---|---|---|
| R_COMM New run | 10 m to `comms.r_comm_ceiling_m` 100 m | 50, 75, 100 fly; 30 and 40 flagged with the reason (S32 allows it), but a scripted start raises (F2) | none: the flag is the right answer; F2 is code |
| R_COMM live | same | 50 → 100, 100 → 50, 50 → 30 kept, reverses kept, 0 events | none |
| R_SAFE New run | 5–40 m | 15 and 25 fly at R_COMM 50; 25 at 100; **15 at 100 breaks R_SAFE (F1)** | none: a slider bound would not stop `params.yaml` R_SAFE 15; F1 is code |
| R_SAFE live | to 24 m (07 D215) | 24 holds (25.01 m), but no line follows (F4), and the cap rises to 28 after the change (F3) | none in the scenario file: F3 is in `app.py` |
| T_MAX_BATTERY | 10–20 min | 10 and 15 at the start and a live drop to 10: 0 events, 1–8 sites | none |
| BER | 0, then 1e-6 to 1 | 1e-3 live: no effect on reports | none |
| packet loss | 0–100 % | 20 % live: no effect on reports | none |

No `console:` bound changes, so no `D#` row: every mismatch is in code (F1, F2, F3), which this task does not change.

## Not covered

`uavsim` (none of this is flown there; F1 is the first thing to fly after its fix); other ports and fleet 4 (plan
W9.2); seeds beyond 2; profiles other than `baseline`.

## F1 fix (2026-11-26, twin, 07 D236)

Code `51aff61` + `c260cef` + `8be7946` on this branch, after the batch above (which stays as flown on `0f7bbf6`).

* **The roster flies the checked order.** `conveyor.Schedule.build` takes the sysid of each pad (`pad_sysids`, in
  `inp.pads_xy` order) and, on an `overlap` apron, uses `Chain.launch_order` as the roster; an overlap line with no pad
  map, or whose order needs a drone outside the fleet, is refused (ValueError). The successor lines of a live change
  (`with_change`) and of a T_MAX drop carry the map. `formation.Chain.overlap_lag` records the lag the order was
  checked for.
* **Hand-overs keep the apron.** `Schedule.pad_fits` is what `TurnKeeper.update` now checks before handing a step to
  another drone: the new pad must be clear of the landing during its take-off and of the take-off during its own
  landing (`formation.overlap_matrix`). On a sequential apron it always says yes.
* **The outer search leaves the line's drones alone on an overlap apron** (`residual._order`). The first re-flight
  (`c260cef`) had 0 hard-constraint events, but route to the mast was 0.611: at 10.4 s the outer search gave uav_18,
  whose first turn is step 16, a piece that landed on an open-ground spot at 438.4 s. Its turns 16 and 32 flew empty,
  because only 4 drones' pads (sysids 1, 7, 13 and its own 19) may take step 16 beside the landings then, so the GCS
  could hand them to nobody. On an overlap apron, a drone with a turn left now takes no piece.
* Test `tests/test_conveyor_overlap_order.py` (made-up two-group apron of `test_formation.py`) checks:
  * the roster is the launch order;
  * no take-off window overlaps a landing window on a pad pair the matrix forbids, and the old sysid order fails this;
  * an overlap line with no pad map is refused;
  * after four line drones in turn stop being fit, the hand-overs keep the same property. With `pad_fits` forced
    to yes, this test fails.

Re-flights, `fly_w92.py` as above, records in `records_f1/`, logs under `runs/w92/<tag>/` (gitignored):

| flight | code | line | sites found | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | fence margin (m) | line entries | outer launches | hard-constraint events |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R_COMM 100 / R_SAFE 15, seed 1 (batch above) | `0f7bbf6` | pivot ±83.8°, overlap, needs 16 | 10/10 | 4 | 0.823 | 12.00 | 1172.0 | 26.34 | 35 | 11 | **13** (separation) |
| same, seed 2 (batch above) | `0f7bbf6` | same | 9/10 | 7 | 0.823 | 12.00 | 1172.0 | 27.79 | 35 | 11 | **13** (separation) |
| seed 1, `_f1fix` | `c260cef` | same | 10/10 | 4 | 0.611 | 18.06 | 1172.0 | 27.97 | 33 | 12 | 0 |
| seed 2, `_f1fix` | `c260cef` | same | 9/10 | 4 | 0.611 | 18.01 | 1172.0 | 26.16 | 33 | 12 | 0 |
| **seed 1, `_f1fix2`** | `8be7946` | same | 8/10 | 6 | 0.828 | 20.02 | 1172.0 | 27.76 | 35 | 11 | **0** |
| **seed 2, `_f1fix2`** | `8be7946` | same | 9/10 | 6 | 0.828 | 20.02 | 1172.0 | 26.64 | 35 | 11 | **0** |
| R_COMM 50 / R_SAFE 20, seed 1 (batch above) | `0f7bbf6` | pivot ±78.8°, sequential, needs 18 | 8/10 | 5 | 0.827 | 25.00 | 1174.2 | 27.37 | 37 | 7 | 0 |
| same, `_f1fix` / `_f1fix2` | `c260cef` / `8be7946` | same | 8/10 | 5 | 0.827 | 25.00 | 1174.2 | 27.37 | 37 | 7 | 0 |

The R_COMM 50 regression is identical to the batch on every metric: sequential lines take none of the new paths.
Fixed, at R_COMM 100 / R_SAFE 15, seeds 1–2: 0 hard-constraint events, closest pair 20.02 m against R_SAFE 15, every
line turn flown. Two seeds against two:
* sites found 8 and 9 (10 and 9 before);
* inside 10 s, 6 and 6 (4 and 7);
* route to the mast 0.828 (0.823).

Not covered by the fix (twin):
* A turn handed over in a pause step or an unwind: the order is checked for the steady rotation.
* A late rejoin (07 D195) or a bridge launching from its own pad off the clock: `pad_fits` judges clock steps only.
* With no fit pad free, a turn held by a drone that cannot fly stays empty (safe; costs route to the mast). This is
  what a spare would have bridged on a sequential apron.

`pytest`: the full suite on the tree committed as `8be7946`: 677 passed, 1 skipped (20.7 min). This includes
`tests/test_conveyor_overlap_order.py` (3 passed), the server, no-hardcode and fair-play files, `test_formation.py`
and the conveyor tests.

`uavsim`: not flown. R_COMM 100 + R_SAFE 15 is the flight that would show it (FLIGHTS_PENDING).


## F1 fix: paired check before merge (2026-11-26, twin, 07 D237)

80 flights in pairs, `0f7bbf6` (before the fix) against `8be7946` (the fix), flown from two detached worktrees with
`fly_w92.py` (`jobs_pair.txt`, `run_pair.sh`). Each pair has the same seed and profile. `pair_f1.py` recomputes every
number from each run's `events.jsonl` + `judge.jsonl`, using `metrics.from_logs`, `mission_end.min_sep_m` and the
judge's hard-constraint events. It asserts that the record's own numbers match. It also calls two flights
event-identical when both logs hash the same, with the provenance line (commit, wall clock) dropped. The full
per-seed tables are in `pair_f1.md` and the records in `records_pair/<commit>/`. The logs are under each worktree's
`runs/w92/` (gitignored). Before this check, three flights at R_COMM 50 seed 1 gave byte-identical logs on
`0f7bbf6`, `c260cef` and `8be7946`, so a pair that differs differs because of the code.

| set (twin) | flights per commit | sites found / flight | inside 10 s / flight | route to the mast | closest pair, worst (m) | hard-constraint events | event-identical |
|---|---|---|---|---|---|---|---|
| R_COMM 100, R_SAFE 15, `baseline`, seeds 1–10 (overlap apron) | 10 | 9.70 → 9.40 (−0.30) | 7.10 → 7.80 | 0.823 → 0.828 | 12.0 → 18.14 | 130 → 0 | 0 / 10 |
| R_COMM 100, R_SAFE 15, `fail1`, seeds 1–10 (overlap apron) | 10 | 9.60 → 9.40 (−0.20) | 7.10 → 7.20 | 0.818 → **0.787** | 12.0 → 18.14 | 123 → 0 | 0 / 10 |
| R_COMM 50, R_SAFE 20, `baseline`, seeds 1–5 (sequential) | 5 | 8.20 → 8.20 | 4.40 → 4.40 | 0.826 → 0.826 | 25.0 → 25.0 | 0 → 0 | **5 / 5** |
| R_COMM 50, R_SAFE 20, `fail1`, seeds 1–5 (sequential) | 5 | 8.00 → 8.00 | 3.40 → 3.40 | 0.723 → 0.723 | 25.0 → 25.0 | 0 → 0 | **5 / 5** |
| R_COMM 100, R_SAFE 20, `baseline`, seeds 1–5 (sequential) | 5 | 9.80 → 9.80 | 7.80 → 7.80 | 0.793 → 0.793 | 22.77 → 22.77 | 0 → 0 | **5 / 5** |
| R_COMM 100, R_SAFE 20, `fail1`, seeds 1–5 (sequential) | 5 | 9.80 → 9.80 | 6.20 → 6.20 | 0.741 → 0.741 | 22.77 → 22.77 | 0 → 0 | **5 / 5** |

Findings, all twin:

1. **R_SAFE holds on the overlap apron.** In all 20 flights the hard-constraint events fall from 12–13 a flight to 0.
   The closest pair is at least 18.14 m against R_SAFE 15. On seed 8 (both profiles) it is 18.14 m; on every other
   flight it is 19.61 m or more.
2. **Sites drop by 0.30 and 0.20 a flight.** That is under the 0.5 trigger, so no bisect was run. The overlap logs
   first differ at t = 10.4 s, where `0f7bbf6` orders `uav_16`, a line drone, on an outer-search piece and `8be7946`
   gives it none (the outer-search guard). After that the flights diverge as a whole.
3. **Sequential aprons are unchanged.** All 20 sequential flights are event-identical between the two commits.
4. **On `fail1`, a lost line drone's turn now often goes unflown (new; costs route to the mast).** Line take-offs are
   34 instead of 35 on 6 of 10 seeds, and `turn_handover` events fall from 6 of 10 seeds to 2. Route to the mast
   drops by 0.031 on average, and by 0.07–0.09 on seeds 4, 7 and 8. A bridge covers the hole only late (seed 4:
   `uav_11` switched off at 672 s, its turn at 1480 s unflown, a bridge for entry 27 ordered for 1998 s).
   The cause comes from four diagnostic flights, `fail1` seeds 2 and 4, in `records_diag/`:

   | variant (twin, `fail1`) | seed | hand-overs | line take-offs | route to the mast | closest pair (m) | hard-constraint events |
   |---|---|---|---|---|---|---|
   | `8be7946` (the fix) | 2 / 4 | 0 / 0 | 34 / 34 | 0.788 / 0.723 | 20.02 / 20.02 | 0 / 0 |
   | `c260cef` (launch order + pad check, no outer-search guard) | 2 / 4 | 0 / 0 | 32 / 32 | 0.577 / 0.599 | 18.01 / 18.06 | 0 / 0 |
   | `8be7946` with the hand-over pad check turned off (scratch copy, never committed) | 2 / 4 | 1 / 1 | 35 / 35 | 0.825 / 0.818 | **13.42 / 6.0** | **1 / 1** |

   The hand-over pad check is what refuses the hand-over. Each refused hand-over would have been unsafe: with the
   check off, the drone that takes the turn lifts off 13.44 m (seed 2: `uav_3` taking off beside `uav_11` landing) or
   6.08 m (seed 4: `uav_8` beside `uav_7`) from a drone landing on the next pad. The outer-search guard is not the
   cause, because without it the turns are stranded as well (32 take-offs). This is the known gap of the F1 fix
   ("with no fit pad free, a turn stays empty"), now measured. It stays as it is (07 D237): a hard constraint is not
   traded for a turn. A hand-over that is safe there, either a spare whose pad fits or the turn moved by one step,
   is follow-up work.

`uavsim`: not flown.

## F2 fix: a start with no line ends with the flag, not a traceback (2026-11-26, twin, 07 D238)

Code `2359c8a` on branch `w92-f2-clean-flag`, cut from `fd673d2`. Nothing tries to fly a line below the range: the
organisers give no lower bound on R_COMM (S21 caps it at 100 m) and S32 allows an infeasible input to be flagged as
not possible, so the fix only makes the refusal clean. There is no fixed threshold: the refusal is the designer failing at
the values given, as before.

* `conveyor.schedule_from_scenario` raises `NoLine`, a `ValueError` whose text is the refusal as before (07 D200), so the
  console and `tests/test_rsafe_refusal.py` are unchanged. `NoLine.event(t)` is one `mission_not_possible` event:
  `flag` (the console's sentence, `conveyor.no_line_flag`, which `app.console_run` now calls too), `reason` (the check
  that failed), `R_COMM`, `R_SAFE`, `T_MAX_BATTERY_s` and `fleet` in force.
* Twin (`Simulation.__init__`): logs the event at t 0 after provenance, attaches no schedule, and sets the run's
  duration to 0. `run()` ends at once and `finish()` writes `mission_end` with every drone on its pad. A caller that
  steps on anyway only moves the clock.
* `uavsim` runner (`connect()`): logs the event and returns before the camera feed starts or any link connects, so no
  drone is armed, put in GUIDED or sent a setpoint (never RTL, S6). `main()` prints the event, skips the injector and
  `--schedule-only`, and ends through `finish("mission_not_possible")` with exit code 0 (no `runner_error`).

Flights (`fly_w92.py`, `uavsim_forest_1000`, conveyor, `baseline`, seed 1, fleet 24, records in `records_f2/`, logs in
`runs/w92/`, which is gitignored):

| start | code | console (New run, fleet 24 given) | run's log | line take-offs | outer launches | airborne s | all home |
|---|---|---|---|---|---|---|---|
| R_COMM 30 | `2359c8a` | flagged | `provenance`, `mission_not_possible`, `mission_end` | 0 | 0 | 0.0 | yes |
| R_COMM 40 | `2359c8a` | flagged | `provenance`, `mission_not_possible`, `mission_end` | 0 | 0 | 0.0 | yes |

Flag in the R_COMM 40 log: "no conveyor line fits at R_COMM 40 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at
0.95: two drones come within 17.6 m, below R_SAFE + buffer)". At R_COMM 30 the check is "gate relay cannot stand
R_SAFE + buffer clear of the pads within the radio spacing". These are the same reasons the batch's tracebacks carried
(`records/rc30_*`, `rc40_*`). With a fleet typed in, the console uses its other sentence, "fleet 24 cannot fly the
conveyor line at R_COMM 40 m (…)", with the same reason in brackets. The log uses the sentence the console gives with no
fleet typed, which is how a scripted start from `params.yaml` reads. Wall time is spent on the design: 385–394 s, cold.

**Regression, R_COMM 50 seed 1** (`pair_f2.py`, `pair_f2.txt`): `2359c8a` against `fd673d2` (detached worktree), both
6688 events + 64 judge lines, hash `5bf7018f4c09` with the provenance line dropped: **event-identical**. Both flights:
8/10 sites, 5 inside 10 s, route to the mast 0.8265, closest pair 25.0 m, 0 hard-constraint events.

Tests: `tests/test_no_line_start.py`. The twin at R_COMM 40 on 1 km (with no range search, so the refusal is fast) logs
the flag, launches nothing and ends with every drone home; its log file holds provenance → flag → end. The runner on
the fake fleet (`R_SAFE` 35) connects nothing, sends no command and `main()` exits 0. The full range search at R_COMM
30 / 40 runs with `CDAWN_SLOW=1`.

`uavsim`: not flown. No drone moves, and the runner path is tested on the fake fleet.

## F3 fix: the live R_SAFE cap comes from the line in force (2026-11-26, twin, 07 D239)

Code `8db7c3d` (fix and test) and `0d9b8ee` (harness) on branch `w92-f3-rsafe-cap`, cut from `0647d49` (the F2 fix).

* `server.app.line_spacing(sim)` is the spacing the line in force was built for, `gcs.turns.s.inp.min_sep_m`. That
  is the schedule the GCS hands turns on. After a live R_SAFE change, `TurnKeeper.announce` keeps the old line's inputs
  on `turns.s` (it only sets `last_entry` and a successor). `gcs._conveyor_turns` moves `turns.s` to the successor only
  once the old line's last drone is down. Only then does the successor's spacing, built for the new R_SAFE, set the
  cap. If there is no turn keeper, the cap comes from the line the run started with (`sim.conveyor`). If there is no
  line at all (the frontier, or a start the console flagged, 07 D238), it comes from the spacing the run started with
  (`Simulation.sep_start`). That is the value 07 D215 read before any change, and it does not move.
* The init payload (`console.r_safe_live_max_m`) and the twin panel's `set_param` refusal both use it in place of
  `air.sep`. The GCS sets `air.sep` to the live R_SAFE + buffer on every plan tick. When nothing has changed, the two
  are equal (25 m, top 24 m), so D215's behaviour holds.
* The `uavsim` console reads the cap from its mirror `Simulation`, built once at the runner's start. That mirror's line
  is the runner's starting line, so the value is unchanged (24 m at R_SAFE 20). It also never grows after a successor.
  This is stricter than the twin and was already safe.
* `fly_w92.py` reads the cap through `line_spacing`. It now treats a change the console refuses as the panel does: it
  records it with `applied: false` and does not apply it. None of the 33 earlier flights had a refused change, so their
  records are unchanged.

Test: `tests/test_live_rsafe_cap.py::test_second_live_rise_is_refused_and_the_cap_does_not_grow` (500 m console run,
conveyor). It rises to the cap (24 m), then steps 30 s so the GCS takes the live value (`air.sep` 29 m). It checks
that `line_spacing` is still 25 m, that the init payload still says 24 m, and that a rise to 26 m is refused with
nothing changed. On the code before the fix, the same steps read a cap of 28 m.

Flights (`fly_w92.py` on `0d9b8ee`, `uavsim_forest_1000`, conveyor, `baseline`, seed 1, fleet 24, R_COMM 50, R_SAFE
20; records in `records_f3/`, logs in `runs/w92/`, gitignored):

| flight | changes | console | closest pair per phase vs R_SAFE in force (m) | sites found | inside 10 s | route to the mast | line take-offs | longest sortie (s) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|---|
| `f3rise` | 300 s R_SAFE 24; 600 s R_SAFE 26 | 24: offered, slider [5, 24]; **26: refused**, slider still [5, 24], not applied | 25.97 vs 20 / 25.01 vs 24 | 9/10 | 2 | 0.381 | 18 | 1174.2 | **0** |
| `f3base` | none | — | 25.0 vs 20 | 8/10 | 5 | 0.8265 | 37 | 1174.2 | 0 |

Refusal sentence at 600 s: "R_SAFE 26 m: the running line holds pairs only up to 24 m; start a New run to fly a line
built for it". Before the fix, the cap at that time read 28 m and 26 m would have been applied against a line that holds
25.01 m. The rise to 24 m is the step-3 case: it is announced at 300.2 s with `successor_t0` None (F4, not changed here).
After it, the run holds 25.01 m against 24 m, as in step 3.

**Regression, R_COMM 50 seed 1, undisturbed** (`pair_f2.py`, `pair_f3.txt`): `0d9b8ee` against `8be7946`
(`../cdawn_w92pair_8be7946`, `runs/w92/rc50_rs20_tm20_n24_baseline_s1_pair/`). Both have 6688 events and 64 judge
lines, hash `5bf7018f4c09` with the provenance line dropped (the same hash as the F2 pair): **event-identical**.

Tests: pytest on `tests/test_server*.py`, `test_no_hardcode.py`, `test_fairplay.py`, `test_conveyor*.py`,
`test_live_rsafe_cap.py` and `test_uavsim_conveyor_hook.py`: 171 passed, 1 skipped.

Not covered: F4 (no successor after a rise on 1 km) is unchanged, so the cap after a successor is adopted is shown
only by reading the code, not by a flight. `uavsim`: not flown, because its console cap did not change.

## F5 fix (2026-11-26, twin, 07 D240, D241)

Branch `w92-f5-tmax-live`, cut from `w92-f3-rsafe-cap` (`fd4d438`, which holds the F1–F3 fixes). Code `4f79fb6`
(schedule, GCS, drone) and `0e4bac3` (outer-search spot rule), test `f87947a`.

**Cause (from the step-3 logs, seed 1).** Pieces were not sized for the old T_MAX: at the drop (300.8 s) the planner
re-cut them for 600 s (`residual_early` 6 parts). The planner simply ordered nothing after 300 s, for two reasons:

1. **The GCS stayed on the old schedule for the whole run.** It moves to the successor only when no drone holding the
   old line's tag is airborne (`gcs._conveyor_turns`). Two outer-search pieces recalled by the drop landed on
   open-ground spots out of radio range (uav_22 at 396 s, uav_19 at 452 s), so their last telemetry at the GCS said
   EXCURSION, airborne, for good. The GCS planned line `26.038` (the unwind, whose `successor` is set) to 2400 s.
   `residual.Planner.step` orders nothing while a successor waits, so it never ordered again. The drones took the
   10-minute line by themselves (entries tagged `952.451` from 926.6 s). A replay in the twin shows the GCS's
   `turns.s` still `26.038` at 1220 s, with uav_19 and uav_22 "airborne in EXCURSION".
2. **A drop's successor lost the spares.** It was built from the old roster (18 sysids), and `Schedule.build` makes
   that its `fleet_sysids`. After the drop the planner and the bridge planner no longer counted drones 19–24 as part of
   the fleet.

Seed 2 on the base commit escaped cause 1 (its land-outs were heard) and found 4 sites. Seeds 1 and 3 found 1.

**Fix (D240).**
* `gcs._conveyor_turns`: a drone in EXCURSION, LANDING_OUT or LANDED_OUT flies no turn and no longer holds the GCS
  on the old line (`NO_TURN_STATES`).
* `Schedule._drop`: the successor keeps the whole fleet (`fleet_sysids`); its roster is unchanged.
* `residual._order`: a drone with a turn left takes only a piece that brings it back to its own pad. The first re-flight
  gave uav_14, which held entry 21 from a hand-over at the drop, a piece that landed out at 1631 s. Entry 21 (1981 s)
  flew empty, no bridge could take it, and the route to the mast fell from 0.94 to 0.38 after 2000 s.
* **Rise.** `Schedule.with_tmax` used to return the schedule unchanged on a rise (`_with_rise` now). Every drone sees
  a rise in its battery at the same tick, as a drop, so this needs no message. From the effect step the line ends as
  the end rule ends a line (`with_line_end`: from the far end, the drones nearest the mast last, no sortie longer).
  The line for the new limit (`formation.design_fit`, with the whole fleet) launches after the old line's last
  landing. A rise on a line with a pending successor goes to the successor. A drop that the line in force already
  fits, but a later line does not, cuts the later line (`_next_within`). The GCS acts once per value; a kept rise is
  logged `conveyor_tmax_kept`. The drone recalls a bridge or a piece only on a drop of its own line, the same test the
  GCS uses.
* **D241: after a drop, a rise changes nothing.** The drop leaves drones on open ground for good, so too few are left
  for the 18-drone line. The first rise flights after a drop gave the 20-minute line empty steps (10, 13, 16, 18):
  route to the mast 0.358, against 0.627 with the 10-minute line flown on (seed 1).

**Tests.** `tests/test_conveyor_tmax_live.py`:
* the GCS takes the successor while a drone heard last in EXCURSION, LANDING_OUT or LANDED_OUT is "airborne" with the
  old tag; it keeps the old line while a drone in WORKING is; with `NO_TURN_STATES` emptied the first case fails;
* a rise ends the line from the far end, keeps every past take-off and sortie, and the longer line follows after the
  last landing, one object for every drone;
* a rise after a drop changes nothing;
* a drop after a rise cuts the line that has not started.

`tests/test_conveyor_protocol.py`'s "a rise changes nothing" now asserts the rise schedule. Full `pytest -q` on the fix with the spot rule: 690 passed, 3 skipped (21 min wall, flights running beside it); this
includes the server, `no_hardcode`, `fairplay`, residual and conveyor tests.

**Flights.** `run_f5.sh` (four lanes, at most 4 at a time): `fly_w92.py`, `uavsim_forest_1000`, conveyor,
`baseline`, fleet 24, R_COMM 50, R_SAFE 20, seeds 1–3. Fix flights on `f87947a` with the spot rule in the working tree
(committed unchanged as `0e4bac3`). Base flights on `fd4d438` (worktree `../cdawn_w92_f5base`). Records are in
`records_f5/` and `records_f5/base_fd4d438/`. `records_f5/try1`–`try3` and `probe/` are superseded trial flights of
this session (earlier states of the fix), kept as flown. Tables: `table_f5.md` (`summarise_f5.py`) and `conn_f5.md`
(`conn_split_f5.py`; per seed the rows are the fix's drop, the base's drop, the rise, and the 10-minute start).
"T_MAX in force" for a sortie is the smallest limit in force between its take-off and its landing.

| case | code | sites found s1 / s2 / s3 | inside 10 s | route to the mast | its line drones only | outer launches (after 300 s) | longest sortie vs T_MAX in force (s) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|
| T_MAX 20 → 10 at 300 s | base `fd4d438` | 1 / 4 / 1 | 1 / 1 / 0 | 0.723 / 0.667 / 0.723 | 0.782 | 4 (0) / 8 (4) / 4 (0) | 574.4 vs 600 | 0 |
| T_MAX 20 → 10 at 300 s | fix | **3 / 4 / 3** | 0 / 1 / 0 | 0.637 | 0.783 | 11 (7) | 574.4 vs 600 | **0** |
| T_MAX 20 → 10 → 20 (300 s, 900 s) | fix | 3 / 4 / 3 (as the drop; 900.2 s `conveyor_tmax_kept`, D241) | 0 / 1 / 0 | 0.637 | 0.783 | 11 (7) | 574.4 vs 1200 (600 for sorties in 300–900 s) | **0** |
| T_MAX 10 min start, flown on | fix | 5 / 2 / 3 | 1 / 1 / 1 | 0.734 | 0.947 | 14 (7) | 574.4 vs 600 | 0 |
| T_MAX 10 → 20 at 300 s | fix | **7 / 7 / 7** | 0 / 2 / 1 | 0.553 | 0.656 / 0.687 / 0.687 | 10–11 (3–4) | 1151.8 vs 1200 | **0** |
| undisturbed (T_MAX 20) | fix | 8 / 10 / 7 | 5 / 3 / 5 | 0.827 | — | 7 (3) | 1174.2–1174.6 vs 1200 | 0 |

The smallest margin (T_MAX in force − sortie) over every sortie of every flight is 25.4 s. The line take-offs after the
drop are 35, as before.

* **Drop.** Sites go from 1 / 4 / 1 to 3 / 4 / 3. The line drones' route to the mast is unchanged (0.783 against 0.782).
  The overall share falls (0.637 against 0.667–0.723) because the outer search flies about 5100 drone-seconds out of
  radio range against 1560–3680, the same trade 07 D226 accepted. Reports inside 10 s: 1 against 2 over three seeds.
  A 10-minute piece searches 133–227 s, against 372–680 s for a 20-minute one.
* **Rise.** Twin, 10-minute start: sites go from 5 / 2 / 3 to 7 / 7 / 7, and reports inside 10 s stay at 3 over three
  seeds. The cost is the route to the mast, 0.553 against 0.734. While the old line ends and the new one fills, the share
  is 0.64–0.84 (450–900 s). The 20-minute line then has two empty steps a cycle (12 and 14 on seed 1), and its share is
  0.07–0.68 from 1200 to 1900 s. By the time it launched, seven drones were already down on open-ground spots from the
  10-minute line's pieces (uav_11–14, 17, 18, 23) and one was flying a piece, which leaves 16 for an 18-drone line.
  The schedule cannot know this: every drone builds it from the same numbers, and only the GCS knows who is on a spot.
  Follow-up (not built): make a turn nobody can take a pause step (07 D205's skip, today only for a switched-off drone),
  so the hole does not ride out from the gate.

**Regression** (`pair_f5.txt`, `pair_f2.py`, provenance line dropped): undisturbed R_COMM 50 seeds 1–3 on the fix against
`8be7946` (`../cdawn_w92pair_8be7946/runs/w92/rc50_rs20_tm20_n24_baseline_s{1,2,3}_pair/`). Hashes `5bf7018f4c09`,
`d733c39d7b88` and `401df191f0be`: **event-identical on all three.**

Not covered: `uavsim` (FLIGHTS_PENDING rows 7 and 8); R_COMM 100; a drop during a rise's refill (the schedule test
covers the cut; no flight); seeds beyond 3; the GCS seeing the change on a different tick from the drones (as for a
drop, 07 D118; here both act at 300.2 s / 900.2 s).

## F5 follow-up: the land-out skip (2026-11-26, twin, 07 D242)

Branch `w92-f5-landout-skip`, cut from `w92-f5-tmax-live` (`169cea6`). Code `89d218f` (schedule and GCS skip),
`fd293b2` (what the GCS knows), tests `5decb5d`, `dfaac9a`. `bc0747c` (an alternative) was flown and reverted by
`02e93ba`, so the code at the branch head is `dfaac9a`'s.

**Task.** After a live T_MAX rise from a 10-minute start (10 → 20 min at 300 s, R_COMM 50) the 20-minute line flew steps
12 and 14 empty every cycle, and the route to the mast was 0.07–0.68 from 1200 to 1900 s (§F5 fix). Make a step whose
owner is down on open ground, and which no hand-over can take, a pause step, as 07 D205 does for a switched-off drone.

**What it took (three causes, found in turn by replaying seed 1 with the skip decision logged).**
1. *The empty steps were fill steps, two apart.* The 20-minute line has 14 slots and fills on steps 1–14; D205's
   `Schedule.with_skip` refused fill steps and a second skip within 14 steps. A fill skip has no leaver (nobody leaves
   during the fill); the line fills one slot shorter and every drone still leaves at its own step, n_slots after its
   entry. Each skip shortens the line by one more slot for n_slots steps; D205's other refusals stay (a drop in force, a
   fast unwind, the same step twice, nobody launching). Harness (`ClockPilot`, every pair every tick, 500 m mirror at
   R_COMM 50 and 100): skips on fill steps n−2 and n, on n−1 and n+3, and two apart in rotation: 0 ticks below the
   separation (closest 25.00 m), longest sortie 1167.0 s of 1180.0, every exit step and landing window unchanged, slots
   1 .. k held with no hole at every step (`tests/test_conveyor_skip.py`).
2. *The GCS did not know who was down.* The first batch on `89d218f` flew no skip (`records_f5skip/try1_89d218f/`,
   5 flights, stopped). Four of the seven pieces came down on their spots out of radio range, so the GCS last heard them
   airborne, for good (seed 1 at 1000 s: uav_11 and uav_13 in EXCURSION, as in 07 D240, uav_14 and uav_23 in
   LANDING_OUT). The two in EXCURSION, owners of steps 12 and 14, were taken for drones that may still launch: they kept
   their turns and counted as "fit" to take others; the two landing kept D205's "drone landing out" guard on for good. `residual.Planner.down_out` now records each drone the GCS's own
   piece orders sent down on a spot (its telemetry showed it took the order, and the planned landing is past; a drone on a
   piece flies to that spot and LANDED_OUT is final). The GCS counts those drones as landed out: not fit for a turn, their
   turns handed over or skipped, and D205's "no skip while a drone is landing out" guard no longer waits for a landing that
   is over.
3. *The shortage moves.* With the land-outs known, the hand-overs fill steps 12–17 from the drones on their pads, and the
   two-drone shortage lands on step 18, left to the drone flying step 17 (`TurnKeeper` keeps the owner when nobody is
   free). `gcs._busy_on_line` skips a step whose owner is heard flying an earlier turn that keeps it on the line at that
   step (from its telemetry; a drone on its pad that missed its turn may still fly a later one).

D205's guards are kept: every drone on the line at the step heard and none cut off; no skip while a bridge, a switched-off
drone's landing or a drone landing out is planned or flown. **One relaxed, with a check in its place:** an outer-search
piece no longer has to be down first (on 1 km pieces fly from the start to the end, so D205's rule would never skip;
D205 predates the pieces, 07 D212, and ignored them). Each piece ordered or flying is checked again against the schedule
with the skip, sample by sample from now to its landing (`gcs._routes_clear_with`, the planner's own `_RouteCheck`), and
the skip waits while one is not clear. 07 D204's late hand-over also takes a land-out owner's turn (it never launches
again).

**Flights.** `run_f5skip.sh` (run_f5.sh's four lanes, records to `records_f5skip/<commit>/`, at most 4 at a time),
`fly_w92.py`, `uavsim_forest_1000`, conveyor, `baseline`, fleet 24, R_COMM 50, R_SAFE 20, seeds 1–3. Tables:
`table_f5skip.md` (`summarise_f5.py`), `window_f5skip.md` (`window_f5skip.py`: share of airborne drone-samples with a
route to the mast from the twin's `topology` events; over the whole flight it gives the metric's own 0.553 / 0.824 /
0.790, a check). Rise flights (T_MAX 10 → 20 min at 300 s):

| code | skips (step, why), every seed | sites found s1 / s2 / s3 | inside 10 s | route to the mast | route 1200–1900 s | longest sortie vs T_MAX in force | hard-constraint events |
|---|---|---|---|---|---|---|---|
| before, `169cea6` (§F5 fix) | none; steps 12 and 14 empty | **7 / 7 / 7** | 0 / 2 / 1 | 0.553 / 0.553 / 0.553 | 0.352 / 0.355 / 0.355 | 1151.8 vs 1200 | 0 |
| **branch, `dfaac9a`** | 18 `busy_on_line` | 6 / 5 / 4 | **4 / 4 / 3** | **0.824 / 0.824 / 0.824** | **0.952 / 0.952 / 0.952** | 1174.2 vs 1200 | **0** |
| alternative, `bc0747c` (reverted) | 12, 14 (s2, s3 also 13) `landed_out` | 6 / 5 / 5 | 3 / 2 / 2 | 0.790 / 0.755 / 0.755 | 0.887 / 0.821 / 0.821 | 1151.8 vs 1200 | 0 |

Drop (20 → 10 min) and drop-then-rise flights are as on `169cea6` (3 / 4 / 3 sites, route to the mast 0.637, 0 events);
`dfaac9a` changes nothing there. Every flight of both batches: 0 hard-constraint events, every sortie within the T_MAX in
force (smallest margin 25.4 s). **Undisturbed R_COMM 50 seeds 1–3 event-identical to `8be7946`** on `dfaac9a` and on
`bc0747c` (hashes `5bf7018f4c09`, `d733c39d7b88`, `401df191f0be`; `pair_f5skip.txt`).

**Gate missed: sites.** The route to the mast is recovered (0.553 → 0.824; 0.35 → 0.95 from 1200 to 1900 s) and reports
inside 10 s rise (3 → 11 over three seeds), but sites found fall from 7 / 7 / 7 to 6 / 5 / 4. Not noise: the lost sites
are the ones the shortage used to pay for. With 16 drones left for an 18-drone cycle something stays unflown, and
each choice loses something (reports by marker, `records_f5/`, `records_f5skip/`):
* *Before:* steps 12 and 14 flew empty. Their holes rode out but the far slots stayed full, so the far end of the line
  still found markers 6 and 7 (seed 1: 7 reported 159 s late, cut off), and uav_22, left without a line turn, flew a
  piece from 856 s that found marker 0 (seed 1) and markers 2 and 4 (seed 2).
* *`dfaac9a`:* the GCS hands the land-outs' turns to the drones on their pads, uav_22 among them; the line is whole but
  that piece never flies (markers 0, 2, 4 lost); the line's own finds are reported inside 10 s.
* *`bc0747c`* (the land-outs' turns known only from the GCS's own orders skipped instead of handed over, so uav_22
  keeps its piece): the piece's sites come back, but the pause steps leave the far slot empty for 14 steps and the
  far-end markers 6 and 7 are lost. Fewer sites than `dfaac9a` on no seed, more on seed 3, a worse route on every seed.
  Reverted: `dfaac9a` is better on route and reports inside 10 s and is the simpler rule (the GCS uses what it knows).

So "route clearly above 0.553" and "sites not below 7 / 7 / 7" cannot both be met by a skip: a pause step trades the
far end of the line for the route, and a hand-over trades the next piece for it. Which trade wins is the team's call
(mission completion and communication resilience are both 25 %); the branch holds `dfaac9a`. Keeping one drone back
for the outer search while the line is short anyway is in effect what `bc0747c` flew (uav_22 kept its piece, the two
turns it would have taken became pause steps): no more sites, a worse route.

**Decision (2026-11-26, the user left the choice to this session): keep `dfaac9a`, the whole line.** By the scored
criteria: communication resilience (25 %) gains most (reports inside 10 s 3 of 21 → 11 of 15), relay and role
management (20 %) gains the route to the mast (0.553 → 0.824), and mission completion (25 %) loses about 2 sites a
flight, only in this live-change case (a T_MAX rise from a 10-minute start); every undisturbed flight is unchanged.

**Tests.** `tests/test_conveyor_skip.py`: D205's "one skip at a time, not in the fill" assertion now asserts D242
(a second skip and a fill skip accepted, a drop in force refused); new: fill and close-together skips fly clear in the
harness at R_COMM 50 and 100 with every exit unchanged; a LANDED_OUT owner's turn is skipped in the twin with no drone
free, logged `why: landed_out` (fails with the GCS part of D242 taken out); the GCS counts a drone its piece sent down
on a spot as never launching (not one that never took the order, nor one back on its pad), and an owner busy on the
line (not one on its pad). On `dfaac9a`: 204 passed, 1 skipped (bridge, conveyor, land-out, residual, switch-off,
fault-recovery, overlap-order (F1), server tabs, no_hardcode and fairplay files), plus `test_start_range_fallback.py` 7
passed on `89d218f`. Full `pytest -q` not run (about 24 min on this Mac).

Not covered: `uavsim`; R_COMM 100; seeds beyond 3; the re-check of a piece against a skip has not been exercised with a
piece that fails it (no flight here had one); a skip of a busy owner's step during an outer-search piece's landing on
the apron. Logs: `runs/w92/` (dfaac9a), `runs/w92_bc0747c/` (gitignored).
