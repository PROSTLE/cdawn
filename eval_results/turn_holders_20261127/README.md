# Who holds a sweep turn: the new-region turn goes out on 1 km (2026-11-27, 07 D247)

**Every number here is the twin's** (`cdawn/twin`, world `uavsim_forest_1000`), on the development Mac (macOS arm64,
`.venv`). No `uavsim` flight was started. Before: `origin/main` `70b340c` (07 D246 merged). After: branch
`turn-hold-line-only` (the same plus 07 D247). Runs: `../flights_1km_20261127/fly_twin_combo.py` (flight A's layout:
the 0c flight's manifest and the ten markers of `--seed 1734979148`, fleet 24, conveyor) through `fly_pair.sh`, every
line of `cases.txt` on both trees. The raw `twin_logs_*` are not committed (11 MB each).

## The fault (finding 2 of `../flights_1km_20261127/README.md`)

07 D164 sends a sweep turn (07 D154) only while every airborne drone not judged lost has been heard within
`turn_heard_s` and has a route to the mast before the turn takes effect (`_unheard_airborne`, `_cut_off_before`). On
1 km the outer-search pieces (07 D223) fly far outside the line's band and out of radio range, and drones sent down on
open-ground spots by them stay "airborne" in their last telemetry (07 D240). Q1's new region at (−300, −300) at
1300 s never turned: `sweep_turn` false at 1300.0 s (waiting for `uav_18`, `uav_20`, both on pieces), 1309.0 s (also
`uav_12`, flying home from entry 13 out of range) and 1323.0 s (no longer sooner).

## The fix (`cdawn/autonomy/gcs.py`, `GCSBrain._turn_holders_unheard`)

A turn is held only for drones that would fly differently with it. Two kinds do not:
- **a drone on an outer-search piece** (`_on_piece`: launched on a piece the GCS ordered and not yet down, or sent
  down on a spot by one, 07 D242). Its route is a fixed path that never reads the sweep (`residual.Excursion.pos`); it
  flies a turn of the line only after it is down on its pad and charged again, where it is fit for a turn only while
  it holds a fresh roster, like every drone on its pad (D164 never held for pad drones). Pieces are also left out of
  the predicted relay chain in `_cut_off_before` (their relaying is not counted on);
- **a drone already off the line before the turn takes effect** (`_off_line_by`: its exit step's time plus the climb
  is before `t_c`). From then on its route home is fixed by the sweep at its exit (`Schedule.where`, `_exit_xy`,
  `_home_departs`); the test checks both schedules give the same points for every such drone for 600 s.

Every other airborne drone still holds the turn as in D164: line drones, entrants, drones still climbing out,
bridges, land-outs, drones of another schedule. And because the pieces' routes were checked against the line without
the turn, the turn now also waits while any piece ordered or flying is not clear of the turned line by its own route
check (`_routes_clear_with`, as 07 D242's skips); the mark is tried again every planning cycle and dropped once it no
longer helps, as before. Test: `tests/test_sweep_turn_pieces.py` (7 tests; 3 of its first 5 fail on `origin/main`). `tests/test_sweep_turn_heard.py`'s lost-link case now expects a cut-off drone already flying home not to
hold the turn. Full `python -m pytest -q`: 716 passed, 3 skipped, 1 failed (that case, before its update); the three
sweep-turn test files after it: 16 passed.

## Results (twin, flight A's layout, n = 1 each)

| run | region (x, y) at s | R_COMM | tree | turn | GCS: over without / with the turn (s) | measured over (s) | late hearings (on the line / flying home / on a piece) | sites | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e1 | (-300, -300) at 1300 | 50 | before | no (waiting for uav_12, uav_18, uav_20) | 83.0 / 37.5 | 84.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e1 | (-300, -300) at 1300 | 50 | after | **yes, 1300.0 s** | 83.0 / 37.5 | 38.0 | 0 / 0 / 5 | 8 | 6 | 0.8272 | 25.0 | 1174.2 | 0 |
| e2 | (-150, -450) at 1300 | 50 | before | no (waiting for uav_12, uav_18, uav_20) | 87.5 / 42.0 | 649.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e2 | (-150, -450) at 1300 | 50 | after | **yes, 1300.0 s** | 87.5 / 42.0 | 42.0 | 0 / 0 / 5 | 8 | 6 | 0.8272 | 25.0 | 1174.2 | 0 |
| e3 | (0, -300) at 1300 | 50 | before | no (waiting for uav_12, uav_18, uav_20) | 122.5 / 77.0 | None | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e3 | (0, -300) at 1300 | 50 | after | **yes, 1300.0 s** | 122.5 / 77.0 | None | 0 / 0 / 5 | 8 | 6 | 0.8272 | 25.0 | 1174.2 | 0 |
| e4 | (-300, 0) at 1300 | 50 | before | no (waiting for uav_12, uav_18, uav_20) | 167.0 / 121.5 | 171.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e4 | (-300, 0) at 1300 | 50 | after | **yes, 1300.0 s** | 167.0 / 121.5 | 125.0 | 0 / 0 / 5 | 8 | 6 | 0.8272 | 25.0 | 1174.2 | 0 |
| e5 | (-300, -300) at 900 | 50 | before | no (waiting for uav_19, uav_20, uav_22, uav_8) | 376.5 / 92.0 | 380.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e5 | (-300, -300) at 900 | 50 | after | **yes, 900.0 s** | 376.5 / 92.0 | 96.0 | 0 / 1 / 4 | 6 | 5 | 0.8269 | 25.02 | 1174.6 | 0 |
| e6 | (-150, -300) at 1700 | 50 | before | no | 116.5 / 309.5 | 117.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e6 | (-150, -300) at 1700 | 50 | after | no | 116.5 / 309.5 | 117.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e7 | (0, -150) at 2000 | 50 | before | no | 6.5 / 6.5 | 8.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e7 | (0, -150) at 2000 | 50 | after | no | 6.5 / 6.5 | 8.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e8 | (-450, 150) at 1100 | 50 | before | no | 0.0 / 0.0 | 0.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e8 | (-450, 150) at 1100 | 50 | after | no | 0.0 / 0.0 | 0.0 | 0 / 0 / 0 | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| e1r100 | (-300, -300) at 1300 | 100 | before | no | 350.5 / 385.5 | 354.0 | 0 / 0 / 0 | 9 | 9 | 0.7931 | 21.86 | 1174.4 | 0 |
| e1r100 | (-300, -300) at 1300 | 100 | after | no | 350.5 / 385.5 | 354.0 | 0 / 0 / 0 | 9 | 9 | 0.7931 | 21.86 | 1174.4 | 0 |
| e3r100 | (0, -300) at 1300 | 100 | before | no | 288.0 / 322.5 | 531.0 | 0 / 0 / 0 | 9 | 9 | 0.7931 | 21.86 | 1174.4 | 0 |
| e3r100 | (0, -300) at 1300 | 100 | after | no | 288.0 / 322.5 | 531.0 | 0 / 0 / 0 | 9 | 9 | 0.7931 | 21.86 | 1174.4 | 0 |
| q1_all | (-300, -300) at 1300 | 50 | before | no (waiting for uav_12, uav_18, uav_20) | 83.0 / 37.5 | 84.0 | 0 / 0 / 0 | 7 | 6 | 0.7935 | 25.0 | 1174.6 | 0 |
| q1_all | (-300, -300) at 1300 | 50 | after | **yes, 1312.2 s** (waited 12.2 s) | 83.0 / 37.5 | 63.0 | 0 / 1 / 5 | 7 | 6 | 0.7931 | 25.0 | 1174.2 | 0 |
| q1_none | none | 50 | before | — | — | — | — | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| q1_none | none | 50 | after | — | — | — | — | 8 | 6 | 0.8264 | 25.0 | 1174.6 | 0 |
| q1_outage | none | 50 | before | — | — | — | — | 7 | 6 | 0.7935 | 25.0 | 1174.6 | 0 |
| q1_outage | none | 50 | after | — | — | — | — | 7 | 6 | 0.7935 | 25.0 | 1174.6 | 0 |
| q3_ab | none | 100 | before | — | — | — | — | 9 | 6 | 0.649 | 21.86 | 1174.4 | 0 |
| q3_ab | none | 100 | after | — | — | — | — | 9 | 6 | 0.649 | 21.86 | 1174.4 | 0 |
| r100 | none | 100 | before | — | — | — | — | 9 | 9 | 0.7931 | 21.86 | 1174.4 | 0 |
| r100 | none | 100 | after | — | — | — | — | 9 | 9 | 0.7931 | 21.86 | 1174.4 | 0 |
| q4_overlap | none | 100 | before | — | — | — | — | 10 | 8 | 0.8282 | 20.05 | 1172.0 | 0 |
| q4_overlap | none | 100 | after | — | — | — | — | 10 | 8 | 0.8282 | 20.05 | 1172.0 | 0 |
| q2_tmax | none | 50 | before | — | — | — | — | 4 | 0 | 0.6368 | 25.01 | 574.4 | 0 |
| q2_tmax | none | 50 | after | — | — | — | — | 4 | 0 | 0.6368 | 25.01 | 574.4 | 0 |

**What the table shows (twin, n = 1 per case):**
- **Q1's new region (`e1`, the task's `q1_emerg`) turns at the mark**, 1300.0 s, `t_c` 1310.0 s: a drone over
  (−300, −300) 38.0 s after the mark against 84.0 s (the GCS's own prediction 37.5 / 83.0 s). Sites 8, inside 10 s 6,
  closest pair 25.0 m, 0 hard-constraint events on both trees; route to the mast 0.8272 against 0.8264.
- **Every case where a turn helps at R_COMM 50 now turns** (5 of 5: `e1`–`e5`; none did before, each held only by
  drones on pieces or flying home: at 1300 s `uav_18`, `uav_20` (pieces), then `uav_12` (home); at 900 s `uav_19`,
  `uav_20`, `uav_22`, `uav_23` (pieces) and `uav_6` (home), later also `uav_7` and `uav_8` once flying home, until
  dropped at 1043 s). Over the point: `e2` 42.0 s against 649.0 s, `e4` 125.0 against 171.0, `e5` 96.0 against 380.0. `e3`'s
  point is never within 23.36 m (closest pass 24.5 m at 126 s before, 25.3 m at 80 s after: both inside the
  footprint's 31.1 m half-width across track).
- **Combined Q1 (`q1_all`: outage, BER, new region) turns 12.2 s after the mark**: at 1300.0 s the turned line would
  meet `uav_18`'s outer-search piece at 2178 s by the piece's own route check (`outer_search_route`), so the mark
  waits; at 1312.2 s the turn (`t_c` 1322.2 s) is clear and goes out. Over the point 63.0 s against 84.0 s; sites 7,
  inside 10 s 6 both; route to the mast 0.7931 against 0.7935.
- **No drone flying the line heard a turn late, and none started a line entry before hearing it.** Late hearings are
  the drones on pieces or down on spots (4–5 a turn, none flies the line again before its pad) and, in `e5` and
  `q1_all`, one drone already flying home before `t_c` (`uav_6` 21.4 s late, 200 s before its next entry; `uav_12`
  9.6 s late, 244 s before its next entry).
- **Where a turn does not help, nothing changes**: `e6`–`e8` and both R_COMM 100 cases (the turned line reaches the
  point later there) log the same `sweep_turn` false and fly as before.
- **Cost found:** in `e5` (turn at 900 s) the run ends with 6 sites against 8 (inside 10 s 5 against 6): markers 2
  (−405.7, −477.2) and 7 (336.0, 316.5) are not reported. The turn shifts the sweep's phase for the remaining 1500 s,
  which moves the line's coverage and the outer-search orders after it. In the three 1300 s cases with sites to lose
  (`e1`, `e2`, `q1_all`) the same sites are reported, some earlier, some later. One layout, n = 1: whether turns cost
  sites on average is not measured (a turn's later cost is D154's design, not this fix's; follow-up).
- **No-region runs are event-identical** before and after (`compare_events.py`): `q1_none` 6624, `q1_outage` 6580,
  `q2_tmax` 6859, `q3_ab` 6845, `r100` 6703, `q4_overlap` 6705 events. **0 hard-constraint events in all 34 runs**,
  R_COMM 100 included.

"Measured over" is the time from the mark until a drone at the search layer is within half the camera footprint's
shorter side (23.36 m) of the point, from the 1 s `state` snapshots (`summarise.py`). "Late hearings" are
`conveyor_turn_heard` with `late_s` > 0: "on a piece" when the drone was in `EXCURSION`, `LANDING_OUT` or
`LANDED_OUT` then. "Flew the line unheard" would list a drone that started a line entry after `t_c` before hearing
the turn.

## Reproduce

```bash
cd eval_results/turn_holders_20261127
./fly_pair.sh after e1 --rcomm 50 --inject inject/inject_e1.jsonl     # each line of cases.txt, on before and after
python summarise.py > table.md
python compare_events.py before/twin_logs_q1_none/*/events.jsonl after/twin_logs_q1_none/*/events.jsonl
```

`fly_pair.sh before …` needs a worktree of `origin/main` `70b340c` at `../../../cdawn_turnhold_base`. `e1` is Q1's
new-region inject exactly (`../flights_1km_20261127/inject/inject_q1_emerg.jsonl`), so it is the task's
`./run_one.sh q1_emerg --rcomm 50 --inject inject/inject_q1_emerg.jsonl`, written to this folder instead of over that
folder's committed evidence.
