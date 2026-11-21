# R_SAFE raised at the start of a run: loose ends of 07 D199 (07 D200), 2026-11-22

Twin only, macOS arm64, `.venv` (Python 3.13). No `uavsim` claim: separation is proven only in `uavsim` (CLAUDE.md §3
rule 1); the flight that must show it is at the end. Base: `19ff025` (origin/main, 07 D199). Change: `43f0de9`.
Flights use D199's driver (B04's gate driver, the seed varying the flight, fleet = analyser's `fleet_needed` + 1, R_SAFE
and T_MAX_BATTERY set at the start as the evaluators set them in params.yaml), J = 3.

## 1. Drone loss on a widened line: no bridge reaches; flown, 0 hard-constraint events (known limitation)

A spare bridging a lost drone's hole (07 D144, `cdawn/autonomy/bridge.py`) relays from one separation
(`R_SAFE + separation_buffer_m`) above the hole, and both neighbours must be within `bridge_reach_fraction` x `R_COMM`
(0.95 x 50 = 47.5 m). On a straight stretch of the chain that needs hop <= sqrt(47.5^2 - (R_SAFE + 5)^2): **40.4 m at
20 m, 39.8 m at 21 m, 36.0 m at 26 m.** Every line that flies at R_SAFE 21-26 m at `R_COMM` 50 has hops of 42.5-47.5 m
(narrower ones refuse: D199's README), so no single spare can bridge there, whatever spacing is chosen.

From the schedule alone (`bridge_reach.py`: for a hole opened at each step an entry is on station, whether
`bridge._reach_ok` holds at either bridge layer until the entry's last step, as `bridge.plan` asks):

| R_SAFE | base `19ff025` (spacing: cases reached) | change `43f0de9` |
|---|---|---|
| 20 | 0.8: 519 of 555 | 0.8: 519 of 555 |
| 21 | 0.85: 3 of 555 | 0.95: 1 of 476 |
| 23 | 0.9: 1 of 476 | 0.95: 1 of 476 |
| 25, 26 | 0.95: 1 of 476 / 1 of 416 | same |

(`bridge_reach_base.txt`, `bridge_reach_after.txt`.) At reach 1.0 x `R_COMM` the base's 0.85 line at 21 m would bridge
519 of 555; 0.95 is the scenario's value (07 D144) and was not changed.

Flights (`fly_loss.py`, `fly_loss.sh`: `fail1`, `fail3`, and `relay_loss`, which always takes a link drone, at
`R_COMM` 50, start R_SAFE 20 / 23 / 25 / 26 m, seeds 1-2): see the results table below.

The fix would be two spares per hole (08 I36). Not built: a new bridge geometry in B05's files two days before the
autonomy freeze, for one combination (raised R_SAFE and a lost link drone). **Known limitation.**

## 2. The refusal names the widest spacing tried (built)

`formation.refusal(inp, wider)`; `schedule_from_scenario` (the twin and the `uavsim` runner), `relay.conveyor_feasibility`
(the analyser) and `server.app.console_run` (New run) all use it. At R_SAFE 27 m, `R_COMM` 50:

- before: "no conveyor line fits at R_COMM 50 m (gate relay cannot stand R_SAFE + buffer clear of the pads within the
  radio spacing)": the 0.8 attempt's `_geometry`;
- after: "no conveyor line fits at R_COMM 50 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: no point near
  the gate where an entrant can wait clear of pads and slots)" (`console_after.txt`).

The console now also refuses a line that designs but cannot be timed (`fm.flies`), which before was accepted and then
raised in the run. In a grid of R_COMM 50/75/100, R_SAFE 20-32 m, T_MAX 6-20 min and fleets 6/9/12/all, no such case
exists for `uavsim_forest_500` (`untimed_lines.py`: 672 cases, 0), so this changes no answer there.

## 3. Route to the mast at a raised R_SAFE: cause found; the fallback now takes the line that covers most (built)

**Cause** (`schedule_route.py`: every drone exactly on its schedule, no tracking error, no radio loss, a link is any pair
within `R_COMM`): the schedule alone reproduces the flights' fall (base: 0.919 at 20 m, 0.921 at 22 m, 0.869 at 24 m,
0.841 at 26 m; flights 0.933, 0.938, 0.877, 0.849, `base_19ff025/extra_table.md`). Almost all the growth is drones on
station: for a few seconds every step the gate slot is empty while the gate drone has slid more than `R_COMM` from the
mast, and slots 2 to the end lose the route together (`gate_gap.py`, on the change's 0.95 lines: at 24 m every off-route
station sample is slots 2-13 with 13 on station, 148 s each; at 22 m one second). The entrant cannot close the gap sooner: it is held `R_SAFE + buffer + 1 m` from every sliding
drone (07 D115), so the gap grows with the separation. Tracking slack is not the cause (the flights are 0.01 above the
schedule).

**Finer fallback steps rejected.** Hops in 0.01 steps give the narrowest line that flies (0.82 at 21 m, 0.86 at 22-23 m,
0.87 at 24 m, 0.91 at 25 m) and **lower** the route on the schedule at every R_SAFE (`schedule_route_fine.txt`): with the
gate nearer the pads, the entrant waits longer.

**Wider is better at `R_COMM` 50.** Route to the mast on the schedule by spacing (`schedule_route_base*.txt`,
`schedule_route_090.txt`, `schedule_route_095.txt`, `schedule_route_fine.txt`):

| R_SAFE | narrowest that flies (0.01 steps) | D199's pick | 0.9 | 0.95 |
|---|---|---|---|---|
| 21 | 0.910 (0.82) | 0.927 (0.85) | 0.950 | 0.948 |
| 22 | 0.899 (0.86) | 0.921 (0.9) | 0.921 | 0.947 |
| 23 | 0.874 (0.86) | 0.899 (0.9) | 0.899 | 0.936 |
| 24 | 0.865 (0.87) | 0.869 (0.9) | 0.869 | 0.888 |
| 25 | 0.854 (0.91) | 0.874 (0.95) | — | 0.874 |
| 26 | 0.841 (0.95) | 0.841 (0.95) | — | 0.841 |

The 0.95 line also covers more of the width at 50 (0.936 against 0.884 at 0.9 and 0.912 at 0.85) with a fleet of 18
instead of 18-19. But at `R_COMM` 75 and 30 m the widest covers least (0.902 against 0.962 at 0.85 and 0.9). **The
change (07 D200):** of the fallback spacings that fly, `fit_spacing` takes the one whose line covers the largest share of
the width (`Chain.covered_fraction`), the narrowest on a tie. Design ceiling before → after (`design_after.txt` against
`../rsafe_start_20261121/design_after.txt`): only `R_COMM` 50 at 21-24 m changes (0.85 / 0.9 → 0.95); 75 at 30 m stays
0.85; 100 unchanged; nothing that flew at 0.8 changes. The planning distance (`R_SAFE + buffer`) is untouched; the cost
is position slack on each hop (2.5 m at 0.95 against 5-7.5 m), which only `uavsim` can price (B10 saw a 10.27 m tracking
excess on a slide's end).

What is left (08 I37): 0.947 at 22 m falls to 0.841 at 26 m on the schedule, against the 95 % target.

## 4. Found: D199 also acts at R_SAFE 20 m with a small fleet

`fit_spacing` falls back whenever no line flies at 0.8, also when the fleet is too small for it: at R_SAFE 20 m,
`R_COMM` 50 fleet 9 (before D199: refused, no mission) now flies 0.9 on D199 and 0.95 on D200 (covers 0.319 against
0.292); 75 fleet 6-7 and 100 fleet 5 fly 0.85 on both. D199's README did not say so. Flown (`fly_extra.sh`, seeds 1-2):
see below.

## Results (twin; base `19ff025`, change `43f0de9`)

| Check | Result | File |
|---|---|---|
| Loss flights, `fail1` / `fail3` / `relay_loss` x R_SAFE 20 / 23 / 25 / 26 m x seeds 1-2, `R_COMM` 50 (24 on each tree) | **0 hard-constraint events on both trees**, every drone not lost home, 0 sorties over the limit. Bridges: 1 ordered and flown at 20 m seed 2 (`fail1`, `relay_loss`), **none at 23-26 m** (`bridge_none` 4-96 a flight). With `relay_loss` (change): route to the mast 0.872 / 0.859 at 20 m, 0.771 / 0.838 at 23 m, 0.740 / 0.799 at 25 m, 0.701 / 0.748 at 26 m; sites 9-10 of 10; 07 D121 recovery never or 625-800 s at every R_SAFE (the bridge does not change it). The 18 flights at 20, 25, 26 m are identical on both trees (result files and event logs); the 6 at 23 m differ as the line moved 0.9 → 0.95: route to the mast +0.003 to +0.007, 0 events | `base_19ff025/loss_table.md`, `after_43f0de9/loss_table.md`, `compare_loss_extra.txt` |
| Undisturbed, R_SAFE 20-26 m seed 1, and small fleets at 20 m (`R_COMM` 50 fleet 9, 75 fleet 6, 100 fleet 5, seeds 1-2) | 0 hard-constraint events on both trees, every drone home. Route to the mast before → after: 21 m 0.942 → 0.945, 22 m 0.938 → 0.944, 23 m 0.923 → 0.932, 24 m 0.877 → 0.900; 20, 25, 26 m identical (0.933, 0.885, 0.849); 10 of 10 sites on both. Closest pair before 25.70-28.69 m, after R_SAFE + 5.0 m or more at every R_SAFE (26.02 at 21 m, 29.02 at 24 m). Small fleets (refused before D199, no mission): fleet 9 at 50 flies 0.9 → 0.95, route 0.980 → 0.977, sites 4 and 2 of 10 on both; 75 fleet 6 and 100 fleet 5 identical (0.85): 0-2 sites, closest pair 24.11-24.64 m (R_SAFE 20 kept, up to 0.89 m of the 5 m buffer spent: the airspace layer deconflicting a 4-6 drone line) | `base_19ff025/extra_table.md`, `after_43f0de9/extra_table.md`, `*/mast_route.txt` |
| D199's 27 raised-start flights on the change, against D199's result files | **0 hard-constraint events**, every drone home, 0 over the limit. 12 identical (25, 26 m; `R_COMM` 75, 100); 21-24 m (0.95 now): route to the mast 0.945-0.947 (21 m), 0.944-0.946 (22), 0.932-0.934 (23), 0.900-0.902 (24) against 0.942-0.943, 0.938, 0.923, 0.877-0.878; 10 of 10 sites; `T_MAX_BATTERY` 10 min at 20 m (0.9 → 0.95): sites 3 / 2 / 5 → 4 / 2 / 5, route 0.957 → 0.954 | `after_43f0de9/start_table.md`, `compare_start.txt` |
| Design ceiling, console | only `R_COMM` 50 at 21-24 m changes spacing; acceptance unchanged (21-26 m accepted, 27 m refused, with the new reason) | `design_after.txt`, `console_after.txt` |
| New tests (`tests/test_rsafe_refusal.py` 5, `tests/test_rsafe_spacing_choice.py` 12) | pass on the change; **12 of 17 fail on `19ff025`** (the 5 that pass are guards: the 27 m fact, 25-26 m, 75 at 30 m, the tie) | `newtests_on_19ff025.txt` |
| `python tools/verify_all.py` on `43f0de9` | **PASS**: 566 passed, 3 skipped; audits, ledger, upstream drift pass | `verify_all_43f0de9.txt` |
| Identity where the change does not act: B04's gate set (`fly_b05gate.sh`, 50 flights) and B02's check set (`check_set.sh`, 17 flights) on `19ff025` and on `43f0de9`, J = 3 | **identical**: `compare_json.py` 50 of 50 and 17 of 17 result files, `diff_runs.py` 100 of 100 and 34 of 34 logs, the check set's `table.md` and both `sortie_duration` outputs identical with timestamps stripped; 0 hard-constraint events, 0 sorties over the limit (46 and 10 tolerated drop sorties, as on the base). D200 does not act at `R_SAFE` 20 m with the analyser's fleet + 1 | `identity/` |

## The `uavsim` flight that should show it (waits for the user; the machine is busy)

`R_COMM` 50, `R_SAFE` **23 m** in `params.yaml` at the start, fleet 19 (analyser + 1), no disturbance: the line flies
0.95 hops (the runner's `schedule_summary` shows `relay_spacing_fraction` 0.95). Judge with
`tools/uavsim_bag_check.py --r-safe 23 --t-max-s 1200`: no airborne pair below 23 m, no sortie over 1200 s; route to the
mast against the twin's 0.932-0.934. This one flight prices the 2.5 m position slack D200 spends; if ArduCopter's
tracking breaks hops (route well below the twin's), `fit_spacing` goes back to the first spacing that flies (07 D200,
reversible). D199's owed flight at 25 m flies the same 0.95 line and can stand in for it. The loss limitation needs no
flight (no bridge is ordered).
