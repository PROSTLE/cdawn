## Retired rows (500 m world, or superseded on 1 km), 2026-11-27 (07 D245)

Every row below was planned before the scored world became the 1 km forest (03 S68, S69, C13; memory rule "1 km only",
2026-11-24) or is replaced by a 1 km row above. None is deleted: the row's text as it stood on 2026-11-26 is in git
(`git show 4aaf801:docs/FLIGHTS_PENDING.md`), and each evidence pointer is kept here.

| Old row | What it was | Now | Why (one line) | Evidence kept |
|---|---|---|---|---|
| 0 | B13 band line, first 1 km flight | **not flown, superseded by 0b** | since 07 D233 the start flies the band or the pivot, whichever covers more; on 1 km at R_COMM 50 / 100 that is the pivot, flown as 0b | — |
| 1 | F1 fault recovery: two pad drones switched off, 500 / 900 s (D204, D205) | **flown on 500 m only**; re-specified for 1 km as **Q3** (R_COMM 100, one pad drone and one drone on station) | the 500 m layout is not the scored world; the hand-over and skip logic is the same code, the 1 km motion is not | `eval_results/uavsim_b05_20261122/f1/`, archive SHA-256 `a02ffa1e…63db` |
| 2 | R_COMM 40 → 100 live, then R_SAFE 21 (D209, D206, D197, D211) | **flown on 500 m only**; on 1 km re-specified as **Q0** (the R_COMM 40 start, which has no line on 1 km, 07 D238) | on 1 km no line flies below about R_COMM 45 (W9.2 F2), so the start this row tested cannot fly; a live R_COMM rise keeps the line (D206: no new motion) | `eval_results/uavsim_fq2_20261123/`, archive SHA-256 `11c2bc38…b6` |
| 3 | B12 search beyond the chain (D212, D213, D220) | **flown on 500 m** (on `21c97d2`, found D220) **and on 1 km inside 0b and 0c**: `residual_early` with 4 / 6 / 4 pieces, 7 / 10 / 6 outer launches, `residual_resized` and the late sweep launch at 1868 / 1734 / 1849 s in flights A, B2 and 0c flight 2 (`uavsim`) | nothing left to fly: B12's planner runs on every 1 km flight (07 D223) | `eval_results/b12_clock_20261123/`, `eval_results/uavsim_b14_20261124/flight_a/`, `flight_b2/`, `eval_results/uavsim_panel_1km_20261126/flight2/` (events) |
| 4 | R_SAFE 25 at the start, 500 m (D199, D200) | **not flown, 500 m only**; re-specified for 1 km as **Q6** | the 1 km line at R_SAFE 25 is a different shape (twin: pivot ±47.3°, 1 + 15 slots, fleet 21, 44.4 %) | `eval_results/rsafe_start_20261121/` (twin) |
| 5 | Battery drop 20 → 10 min at 300 s, 500 m (D208, D192, D193) | **not flown as specified, 500 m only**; replaced on 1 km by **Q2** | the drop path flew on 500 m in the combined flights (`uavsim_b05_20261120/drop_f2/`); on 1 km 07 D240 changed what follows a drop | `eval_results/uavsim_b05_20261120/drop_f2/` |
| 6 | Overlap apron, R_SAFE 15 at R_COMM 100, 1 km (D236, D237) | **kept as Q4** | already 1 km | `eval_results/w92_params_1km_20261126/` §F1 fix |
| 7 | T_MAX drop on 1 km (D240, "D241" = D244) | **kept as Q2** (D244 is the number on `main`) | already 1 km | `eval_results/w92_params_1km_20261126/` §F5 fix |
| 8 | T_MAX rise refills the longer line, 1 km (D240, D242, D243) | **kept as Q5** | already 1 km | same, §F5 follow-up |

**Notes retired with them.** "Left out on purpose" (D207: R_COMM 30 flies the line as built; D195 / D196 / D198 flown in
B05's Flight 1 on 500 m, `eval_results/uavsim_b05_20261122/flight1/`; D194 rides on every flight; B06's console proof
flight, since flown as 0c), "If time runs out" (drop order 5, 4, 3 on 500 m) and the 500 m wall-time note (6.0–8.2 h a
flight on 500 m: B09 flight 3, `9907dca`, the switch-off re-flight, Flight 1, the drop flight) are replaced by the 1 km
versions above. The 500 m wall times stay in this file's history and in each flight's evidence folder.
