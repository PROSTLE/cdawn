# R_SAFE raised at the start of a run (07 D199), 2026-11-21

Twin only, macOS arm64, `.venv` (Python 3.13). Not a `uavsim` claim: separation is proven only in `uavsim`
(CLAUDE.md §3 rule 1); the flight that must show it is at the end.

## What refused, and why

`params.yaml` says the evaluators "will modify" `R_SAFE` (S22). On `defa352` (main after 07 D197), at `R_COMM` 50 the
conveyor line refused every start-of-run `R_SAFE` above 20 m (`console_before.txt`, `design_before.txt`):

- the console's New run: "no conveyor line fits at R_COMM 50 m (...)";
- the twin (`cdawn/twin/sim.py`) and the `uavsim` runner build the line with `conveyor.schedule_from_scenario`, and
  `Schedule.__init__` (`cdawn/autonomy/conveyor.py:180`) raises `ValueError` on an infeasible line: **no mission at all**.

Which check refuses (`cdawn/autonomy/formation.py`, relay spacing `policy.relay_spacing_fraction` 0.8, so 40 m hops):

| R_SAFE | R_SAFE + buffer | Refusing check | Numbers |
|---|---|---|---|
| 21–23 m | 26–28 m | `_entry_point` (via `step_timing`, `_sizing`): no waiting point for the entrant | The gate relay stands 40 m from the mast, 31.1 m from the nearest pad. The entrant must wait, and fly to the gate, R_SAFE + buffer + 1 m clear of every pad and of every slot over the whole sweep. At 21 m, of 6318 grid points within 80 m of the gate 1346 are clear of pads and slots; 1267 of those have a path to the gate within 27 m of a pad, the other 79 within 27 m of an arm slot. None is left. |
| 24–26 m | 29–31 m | `_check`: the arm's relays | "two drones come within 24.9 / 24.7 / 24.4 m, below R_SAFE + buffer": the folded arm cannot keep 40 m hops 29–31 m apart. |
| 27 m and up | 32 m and up | `_geometry` | "gate relay cannot stand R_SAFE + buffer clear of the pads within the radio spacing". |

The split chain (07 D133) passes `_check` at 22–25 m but leaves no waiting point either; other arm shapes rescue
21 m only. `R_COMM` 75 and 100 accepted up to 28 m and 30 m on `defa352` (B11's "75 up to 25 m" was on `2d0062b`).

## The change

`formation.fit_spacing` (called by `inputs_from_scenario`, so the console, the analyser, the twin, the runner and the
harness all get it): if a line flies at `policy.relay_spacing_fraction`, the inputs are returned **unchanged**;
otherwise the first of `policy.relay_spacing_fallback` (`[0.85, 0.9, 0.95]`, scenario file) at which a line flies.
A wider hop puts the gate farther from the apron and spreads the arm. `R_SAFE + policy.separation_buffer_m` stays the
planning distance (the buffer is never spent); the cost is position slack on each hop (5 m at 0.9, 2.5 m at 0.95 of
`R_COMM` 50), not separation. The link still closes at `R_COMM` with the model's 10 dB margin (M5). 0.95 is the reach
a bridge relay already trusts (`policy.bridge_reach_fraction`). The GCS's `conveyor_schedule` event carries
`relay_spacing_fraction` only when it is not the scenario's (logs elsewhere unchanged); the runner's
`schedule_summary` always carries it.

Live `R_SAFE` / `R_COMM` changes are untouched: `with_change` designs from the line's own inputs, so a line flying a
fallback spacing keeps it (07 D111 path; a mid-run rise to 25 m or more still needs the unwind of
`b05_rsafe_20261121/README.md` §(iii), not built).

## Results

| Check | Result | File |
|---|---|---|
| Design ceiling, start of run, before → after | `R_COMM` 50: 20 m → **26 m** (21 m at 0.85, 22–24 m at 0.9, 25–26 m at 0.95). 75: 28 m → 30 m (30 m at 0.85). 100: 30 m, unchanged. 27 m at 50 still refused | `design_before.txt`, `design_after.txt` |
| Console New run, `R_COMM` 50 | before: refuses 21, 25, 26 m; after: accepts 21 (fleet 20), 25 (19), 26 (17); refuses 27 m | `console_before.txt`, `console_after.txt` |
| 27 raised-start flights on the change (`fly_start.py`, the seed varying the flight, fleet = analyser + 1): `R_COMM` 50 at `R_SAFE` 21–26 m seeds 1–3; 75 at 30 m seeds 1–3, 25 m seed 1; 100 at 25 and 30 m seed 1; 50 at `T_MAX` 10 min seeds 1–3 | **0 hard-constraint events, every drone home**, 0 sorties over the limit. At 50: 10/10 sites in every flight at 21–25 m, 9–10/10 at 26 m; closest pair 25.67 m (21 m) to 31.0 m (26 m), at least R_SAFE + 4.51 m (22 m, seed 1); 100 at 25 m: 29.3 m; route to the mast 0.942 (21 m) → 0.923 (23 m) → 0.877 (24 m) → 0.885 (25 m) → 0.849 (26 m) | `start/table.md`, `start/sortie_duration.txt` |
| The same start on `defa352` (`R_COMM` 50, 21 m) | refused: `ValueError` from `Schedule` (no mission) | `console_before.txt` |
| Identity where the change does not act: B04's gate set (50 flights) and B02's check set (17) on `defa352` and on the change | **identical**: every event log and result file (provenance fields dropped), the check set's `table.md`, both `sortie_duration.txt`; 0 hard-constraint events, 0 sorties over the limit | `compare_defa352.txt`, `identity/` |
| After rebasing on `2329628` (07 D198) | the 27 raised-start flights identical; B02's check set identical to `2329628`; `verify_all` 551 passed, 1 skipped | `compare_2329628.txt`, `verify_all_rebased.txt` |
| New tests (`tests/test_rsafe_start.py`, 14) | pass on the change; **14 of 14 fail on `defa352`** (the schedule test with `ValueError: no point near the gate ...`) | `newtests_on_defa352.txt` |

Also changed by the same rule, outside the task: B11's case A6, `T_MAX_BATTERY` 10 min at the start at `R_COMM` 50, was
refused ("apron", on `defa352` too: `console_before.txt`) and now flies at 0.9 (8 min is still refused): 7 slots, fleet 12, **2–5 of 10 sites**, 0 hard-constraint events (seeds 1–3).
A short battery leaves little time on station; the line is safe but searches little. For B11 (Part 2 item 2).

## Costs and limits

- Route to the mast falls as the hop widens: 0.85 at 26 m against 0.94 at 21 m (twin). A drone off its slot by more
  than the slack breaks a hop; in `uavsim` B10 saw a 10.27 m tracking excess on a slide at the sweep's end.
- `R_SAFE` 27 m and up at `R_COMM` 50 is still refused (a line would need hops of the full `R_COMM`); the console's
  reason names the 0.8 attempt's check.
- A bridge over a lost drone's hole on a 0.95 line has no reach to spare (`bridge_reach_fraction` 0.95): not flown here.

## The `uavsim` flight that must show it (waits for the user)

`R_COMM` 50, `R_SAFE` 25 m in `params.yaml` at the start, fleet from the analyser + 1 (19), no disturbance. Judged from
the pose log with `tools/uavsim_bag_check.py --r-safe 25 --t-max-s 1200`: no airborne pair below 25 m, no sortie over
1200 s; the runner's `conveyor_schedule` event shows `relay_spacing_fraction` 0.95; route to the mast against the
twin's 0.885.
