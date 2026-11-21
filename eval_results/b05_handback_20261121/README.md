# B05: the spare kept free for a bridge after a blackout (07 D198, twin)

Every number on this page is from the **twin** (macOS arm64, `.venv`): `7cf05c6` before; after, the fix on `defa352`
(07 D197, Airspace's per-drone airspace, which is event-identical to `7cf05c6` without a live `R_SAFE` change; the sweep
on the fix is the same with and without it). Nothing here has flown in `uavsim`; Flight 1
(`../uavsim_b05_20261121/flight1/`) is the `uavsim` check.

## The case and the known issue

Flight 1's twin case (`../uavsim_b05_20261121/flight1/fly_twin_flight1.py`):
- fleet 20, `R_COMM` 50, `T_MAX_BATTERY` 20 min, seed 1, conveyor;
- the user's console blackout (bit-error rate 1e-5 at 86.2 s, 1 at 127.6 s, 1e-2 at 256.6 s, 0 at 298.8 s);
- then the link drone on entry 17 switched off.

On `7cf05c6` no spare bridged entry 17 at any switch-off time from 550 to 900 s. The previous B05 session's diagnosis:
uav_4, alive and cut off, was taken for lost at 132.8 s; its turn 24 went to the only spare (uav_19) at 258.8 s; uav_4
was heard again at 755 s.

## Why the proposed rule was not used

Proposed: a turn handed over on a false loss goes back to its owner once the owner is heard steadily, if its take-off is
still at least `T_eff` away (07 D99).

- **It is already in the turn keeper.** `TurnKeeper.update` gives every turn at least `T_eff` ahead to its manifest owner
  whenever that owner is fit and ready in time.
- **It cannot act here.** `T_eff` is 360 s (`change_effect_s`). uav_4 was heard at 755 s and turn 24 takes off at
  956.1 s, 201 s later. Moving a turn inside `T_eff` breaks D99's proof that no step is launched twice.
- **Even if it could, no bridge.** uav_9 was flying its rejoin of entry 10 (07 D195), ready again at 1290 s, and the
  turn keeper treats a drone busy on a bridge as unfit. So uav_9's next turn 29 (1303.5 s) had to go to someone: to uav_4
  at 757 s on `7cf05c6`, otherwise to the spare. Whoever held 24, the spare held 24 or 29.
- **No other drone on its pad has a bridge.** `probe_pad_bridges.py` flies the case to the switch-off plus 12 s and asks
  `bridge.plan` (with I35's deadline) for every drone on its pad: none at 562 s or 712 s, on either tree
  (`design/probe*.txt`). The spare needs no turn before about 1430 s (its route lands at 1303 s).

## The rule chosen (07 D198)

Four GCS rules (the third also needs the agent) that keep each drone's turns where it can fly them, and keep the line
filled from the mast outward. Each was added because the sweep or the blackout set showed the previous step was not enough
(`design/`):

1. **A lost drone cut off by a known gap keeps its turns** (`gcs._lost_cut_off`).
   - The GCS places every drone last heard airborne at its scheduled point (a loss is not a gap: the drone may be alive)
     and walks the radio range out from the mast.
   - A drone judged lost that this leaves with no route is cut off. Its silence is no evidence (as off station, 07 D146),
     so it stays fit for its turns, and no spare bridges its slot or its turns.
   - A drone judged lost that was last heard on its pad before its turn's take-off is placed where that turn puts it now
     (it may have launched), but is no relay for the others.
   - A switched-off drone is never cut off.
   - Step 1 (airborne drones only): the spare took uav_6's turn 26 instead (`design/step1_cutoff_airborne.md`). Step 2
     (with the pad case): it took uav_9's turn 29 (`design/step2_cutoff_pad.md`).
2. **A drone flying a bridge or a rejoin keeps its own turns that take off after its ready time, and is given no other**
   (`TurnKeeper.update(ready=...)`). First built as "fit after its ready time" for any turn: in I35's gate set (`combined`
   s4 at `R_COMM` 100) the bridging spare then took a switched-off drone's turn 30 and left its own turn 33 to nobody, a
   hole three entries nearer the mast (connectivity 0.9501 -> 0.8803, `design/step5_gate_combined_s4.txt`); so it takes
   no other turn.
   The GCS orders a bridge only if the drone's next turn comes after the bridge's ready time, and the agent flies that turn
   after it (`agent._on_bridge`); only the turn keeper took the turn away. Step 3: the spare, now free, was ordered at
   278.8 s over uav_8's missed entry 9 (07 D195; launch 766 s), and entry 17, switched off inboard of it, still had no
   bridge (`design/step3_busy_fit.md`).
3. **Inside out: a spare not yet launched on a bridge over a slot outboard of a newer lost drone's slot moves to the newer
   one** (`gcs._conveyor_bridges`, `agent._on_bridge`). This is D195's rule (outboard of an empty slot a bridge has no
   route to the mast), now applied to lost drones' slots as well as missed entries.
   - An older entry is not ordered while a younger slot hole is empty.
   - A pending bridge is replaced if a route over the younger hole is found at least two order leads before its launch.
   - The agent takes a replacing order only on its pad before the old launch. The GCS keeps the old route in every
     separation check until the spare's telemetry shows which order it holds, and restores it if the spare flies it.
   - Step 4: bridges at 550–700 s, none at 750–900 s, where the spare was already airborne over entry 9
     (`design/step4_inside_out_swap.md`). On D195's blackout set connectivity fell 0.8882 → 0.8855: the entry-9 bridge
     relayed to 1206 s behind uav_9's rejoin of entry 10, which left about 1053 s, and sat cut off for about 300 s
     (`design/step4_blackout_compare.md`).
4. **Inside out over the whole flight:** when the slot inboard of a bridge's slot is flown by an ordered route (a bridge or
   a rejoin), the bridge must be down by that route's landing (passed to `bridge.plan` as I35's `land_by`).

Fair play: the GCS knows only the drones' telemetry, the schedule every drone builds and its own commands (CLAUDE.md §3
rule 2). No new constant: the live `R_COMM`, `bridge_order_lead_s`, `change_effect_s` and the schedule (§3 rule 3). The
roster is the GCS's one message, the same for every drone, and no turn moves inside `T_eff` (D99).

Tests (`tests/test_gcs_turns_kept.py`, `tests/test_bridge_replace.py`; 6 tests). Each fails on `7cf05c6`:
- on the behaviour: "a lost drone cut off by a gap lost its turns" (both cases), "turn 26 (take-off 1095.0 s) left a drone
  ready again at 995.0 s", "an order over another hole did not replace the one held on the pad";
- on a missing attribute: the GCS restore test and the switched-off guard.

## Gate 1: the switch-off sweep (Flight 1's case)

`run_sweep.sh <worktree> 3 <times>`; table by `sweep_table.py` (`sweep/sweep_table.md`, results `sweep/*.json`; the run
logs it reads stay in the scratch worktree):

| switch-off (s) | bridge for entry 17, `7cf05c6` | bridge for entry 17, fix | connectivity `7cf05c6` → fix | reports inside 10 s |
|---|---|---|---|---|
| 550 | none | uav_19: launch 766 s, relays 824.4–1205.8 s, down 1303.0 s | 0.7068 → **0.7719** | 5 → 3 |
| 600 | none | same route | 0.7163 → **0.7811** | 6 → 5 |
| 650 | none | same route | 0.7267 → **0.7913** | 6 → 6 |
| 700 | none | same route | 0.7367 → **0.8010** | 6 → 6 |
| 750 | none | same route | 0.7470 → **0.8116** | 6 → 6 |
| 800 | none | launch 834 s, relays 894.8–1205.8 s, down 1303.0 s | 0.7573 → **0.8074** | 6 → 6 |
| 900 | none | **none** | 0.7775 → 0.7768 | 6 → 6 |

0 hard-constraint events in all 14 flights, closest pair 25.0 m, longest sortie 1174.6 s, all home, 10 of 10 sites in each.
Mean connectivity 0.7383 → **0.7916**; reports inside 10 s 41 → 38.

- **900 s: no bridge, missed against the gate as written.** At 911 s the next clear take-off over the spare's pad is 1252 s,
  and the next clear descent after it is 2067 s (I35's `apron_gaps`). A bridge would cost the switched-off drone's turn 36
  (1789.8 s, a full sortie, handed to the spare at 907 s) for about 160 s of relay before entry 17's slot leaves the line.
  The turn keeper keeps the turn.
- **Reports inside 10 s, 41 → 38.** At 550 s sites 0, 6 and 9 all reach the GCS at 834.6 s, when the bridge reconnects the
  line: 72–148 s earlier than on `7cf05c6`. Their images then queue over the one route. No site's report is later.

## Gate 2: D195's blackout set

`run_blk.sh` (`fly_blackout.py`: `blk_trace` and `blk_late` × `R_COMM` 50, 100 × seeds 1–5, `SPARES=1`); tables by
`../b05_blackout_20261121/compare_blk.py` (`blackout_compare.md`). `7cf05c6`: the previous B05 session's flights of
`051a258`, the same code under `cdawn/`, `scenarios/` and `tools/`.

| | `7cf05c6` | fix |
|---|---|---|
| missed entries refilled | 55 of 70 | **60 of 70** |
| sites found | 198 | **199** |
| reports inside 10 s | 149 | **152** |
| p95 detection to GCS (mean) | 134.5 s | **133.8 s** |
| connectivity (mean) | 0.8882 | 0.8873 |
| fully connected again after the radio returns (mean) | 253.5 s | 253.5 s |
| hard-constraint events; closest pair; longest sortie | 0; 22.87 m; 1174.6 s | 0; 22.87 m; 1174.6 s |

**"No worse in total" is missed on connectivity, by 0.0009.**
- `blk_late` at `R_COMM` 50 (−0.002 to −0.003 in each of 5): the free spare refills one more missed entry (entry 11 in
  seed 1, 766–1302 s). Part of that flight is out of reach, which the metric counts against connectivity.
- `blk_trace` (−0.001 in 8 of 10): rule 4 shortens an existing refill that ran past its inboard neighbour's landing (seed 1
  at 100: uav_18 over entry 9 down at 900 s instead of 1247 s).

Every other column is the same or better.

## Gate 3: I35's gate set and B02's check set

`../i35_20261121/run_checks.sh <worktree> 3`, compared whole (apart from `run_dir`, `wall_s`) by
`../i35_20261121/compare_i35.py` against the previous B05 session's `051a258` flights (`gate_compare.txt`,
`check_compare.txt`):

- **I35's gate set (50): 49 identical.** The other, `combined` s1 at `R_COMM` 100, is a gain from rule 3: uav_0 switched
  off at 1093.2 s inboard of the spare's pending bridge over entry 18 (launch 1197 s); at 1105.0 s the spare was moved to
  entry 19 (same launch) and took the order; connectivity 0.9039 -> 0.913.
- **B02's check set (17): 17 identical.**
- 0 hard-constraint events in all 67.
- Before rule 2 was narrowed, `combined` s4 at 100 fell 0.9501 -> 0.8803, which is why it was narrowed
  (`design/step5_gate_compare_before_narrowing.txt`, `design/step5_gate_combined_s4.txt`).

## Gate 4: full suite

`python -m pytest -q` on the fix rebased on `defa352`: **537 passed, 1 skipped** (18 min 58 s; `pytest_final.txt`).
Before the last change to rule 2 and the rebase: 532 passed, 1 skipped.

## Not verified

- Nothing here has flown in `uavsim`. Flight 1 (bit-error blackout, then entry 17 switched off at 700 s) is the check:
  the rejoins, the bridge for entry 17 and its landing inside its apron gap (`tools/uavsim_apron_gap.py`).
- Flight 1 in `uavsim` uses its own layout (`--seed 1734979148`), so its loss judgements and hand-overs need not be the
  twin's; whether uav_4's false loss happens there is not known in advance.
- The bridge replacement (rule 3) has been exercised only in the twin sweep; its failure path (the spare flies the old
  order) only by a unit test.
