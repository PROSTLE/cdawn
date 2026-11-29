# Q3 with both losses: the gate-link refill (07 D261), 2026-11-29

Twin only: every number here is the twin's (CLAUDE.md §3 rule 1). No `uavsim` flight yet; the flight that will show it
is FLIGHTS_PENDING Q3 (two switch-offs at R_COMM 100) on the merged code.

Base: `daca61f` (branch `fast-refill`, 07 D259: a spare refills a switched-off drone's slot in place). Fix: `d0bfd16`
(branch `q3-two-loss`; rebased onto `main` `e6bbeca` as `db8b75c`, the same code: `main` differs from `daca61f` only in the `uavsim` runner, the mission log and the recorder's version stamp, none read by a twin flight). Case: `flights_1km_20261127/inject/inject_q3_ab.jsonl` at R_COMM 100 on flight A's layout
(fleet 24, `uavsim_forest_1000`, 2400 s). The victims, read from the run's `applied` records: `uav_11` on entry 12 (slot
6.09, search) at 900 s and `uav_9` on entry 24 (slot 1.0, gate link) at 1500 s. Line: 11 slots, period 90.853 s, line end
2216.0 s.

## 1. The trace: why the gate-link refill launched at 2184 s

`trace/trace_refill.py` (a wrapper, not in the code base) runs the same flight on `daca61f`. For the refill of entry 24
ordered at 1511 s (`t_order` 1514 s), it re-tests every launch time and cruise layer that `bridge._plan_rejoin` tried and
logs the first sample that refused each one, with the traffic that refused it. Output: `trace/trace24_daca61f.json`.

| Spare (pad) | Launch times × layers tried | refused at the take-off column | at the way out | too late | result |
|---|---|---|---|---|---|
| sysid 21 (−624, −3) | 1340 (1514–2183 s, 45 m and 70 m) | 1335 | 5 | 0 | launch 2184 s, on slot 2299.6 s |
| sysid 15 (−618, −3) | 1828 (1514–2427 s) | 1781 | 3 | 44 | none |

**It is the apron, not the way out and not the join near the gate.** The take-off column over the spare's pad (from the
ground up to the height it may have reached) is refused all through each 90.85 s period by three things in turn. Spare
21, typical periods:

| What blocks the column | 1st period (s) | 2nd period (s) |
|---|---|---|
| a line drone flying home over the apron at the return layer (45 m) | 1530–1539 (entry 13) | 1605–1630 (entry 14) |
| that drone's landing column on a pad within one separation (the line's whole landing budget) | 1540–1582 | 1631–1672 |
| the next entrant's take-off from a pad beside it | 1583–1602 (entry 26) | 1673–1693 (entry 27) |

This leaves 1–3 s a period with the take-off clear (1602–1604 s, 1967–1968 s), and then the climb to 45 m meets the
next home-bound drone. A climb to 70 m takes longer and is refused at the take-off column itself. The one longer gap
(1508–1529 s) went to an outer-search piece ordered at 1501 s, before the refill was ordered. Later gaps came only as
the line wound down: at 2148–2183 s an outer-search drone landing beside the pad blocked them, so the first clear launch
was 2184 s. That is too late: the refill is on its slot at 2299.6 s, after the line's end (2216.0 s), so 07 D121 reads
"never" for both losses.

## 2. The fix (07 D261, `cdawn/autonomy/bridge.py`)

A refill may also climb only to the search layer (20 m) and fly out at that height straight onto its slot, as the
line's own entrants fly out to the waiting point. Its take-off column then stays one separation (25 m) under the drones
flying home at 45 m, so the home pass no longer blocks it. The landing columns and take-offs of the pads beside it still
do. At each launch time the search layer is tried **last**, after the return layer and the layer above. A refill that
`daca61f` finds is therefore found unchanged: the launch can only come earlier. Everything after the join is as before:
the lost entry's own schedule (slot, climb out, home leg at 45 m, landing on the spare's pad in that entry's landing
window), checked against every scheduled drone, every other route and every outer-search drone. Bridges (07 D144) and a
drone's rejoin of its own missed entry (07 D195) are unchanged.

Test: `tests/test_bridge_refill.py::test_a_refill_flies_out_at_the_search_layer_when_the_apron_has_no_gap_for_a_higher_climb`.
On the unit-test schedule at R_COMM 100, gate slot at 920 s, spare 21: no refill on `daca61f` (`None`, checked by
running the test against `daca61f`'s `bridge.py`: it fails). With the fix: launch 1025 s at 20 m, on the slot 1056.7 s,
clear by the same per-sample check as the other refill test. The test also checks, on three more cases × three spares,
that a launch is never later than before and that the route is the same when the launch is the same.

## 3. Q3 with both losses, base → fix (twin)

| | `daca61f` | `d0bfd16` |
|---|---|---|
| gate-link refill (entry 24, ordered 1511 s): launch / on slot / cruise layer | 2184 s / 2299.6 s / 45 m | **1602 s / 1642.2 s / 20 m** |
| 07 D121 recovery, loss at 900 s / loss at 1500 s | never / never | **726.8 s / 0.0 s** |
| route to the mast (connectivity) | 0.6848 | **0.7593** |
| sites found / inside 10 s | 9 / 6 | 9 / **7** |
| closest pair / longest sortie / hard-constraint events | 25.0 m / 1174.4 s / 0 | 25.0 m / 1174.4 s / 0 |

The refill's sortie: 1602 s to its landing at 2581.4 s, 979 s, inside the 1200 s battery limit. **On the 0.0 s:** 07
D121 counts period-long windows from the loss, and the window starting at 1500.0 s still sees `uav_9` on station at its
first sample. The line is whole again at 1642.2 s, 142 s after the second loss, and the first loss's last short window
ends at 1626.8 s.

## 4. The D259 gate against `daca61f` (twin): PASS

`gate_table_d0bfd16.md` (`gate.py`, from `../fast_refill_20261128/gate.py` with the base records passed in). Base records:
`eval_results/fast_refill_20261128/fix_daca61f/` and `q_fix_daca61f/` (the `fast-refill` session's, flown on `daca61f`).
Fix records: `fix_d0bfd16/`, `q_fix_d0bfd16/` (`run_gate.sh`, 68 flights, 6 at a time).

- **0 hard-constraint events** in all 60 seeded flights and all 8 Q runs.
- **Recovery never longer:** of 40 `fail1` flights (R_COMM 50 seeds 1–30, R_COMM 100 seeds 1–10), 0 shorter, 40 the
  same, 0 longer.
- **Sites found and reports inside 10 s unchanged in every cell:** R_COMM 50 `fail1` 9.80 / 4.93, R_COMM 100 `fail1`
  9.80 / 6.60, baseline 9.80 / 5.60 (R_COMM 50) and 9.80 / 6.60 (R_COMM 100).
- **Undisturbed: 20 of 20 event-identical.** So are all 40 `fail1` flights and 7 of the 8 Q runs (q3_b, e16_t900,
  q1_all, q2_tmax, q4_overlap, q5_rise, q6_rsafe25): `identity.py` → `identity_d0bfd16.txt`. **In the whole gate the 20 m layer is chosen only in Q3 with both losses.** Everywhere else a refill at a
  higher layer was already found at the earliest launch time.
- What the gate does not show: no seeded flight has a second loss or an apron this busy at the refill's order, so the
  20 m out-leg is exercised in one twin flight. Separation on that leg is a `uavsim` claim until FLIGHTS_PENDING Q3
  flies it (CLAUDE.md §3 rule 1).

## 5. Checks

- `python -m pytest -q` on `d0bfd16`: **761 passed, 3 skipped, 1 xfailed** in 5512 s (`pytest_d0bfd16.txt`).
- `tools/verify_all.py`: see `verify_all_d0bfd16.txt`. Its A1 step re-runs the whole suite with a 1800 s timeout, which
  is shorter than the suite on this Mac (92 min), so A2, A3, A4 and A5 were run on their own and A1 is the run above.

## Files

`run_gate.sh` (the flights), `gate.py` (the table), `identity.py`, `gate.log`, `fix_d0bfd16/` (seeded records; logs under `runs/km1000/`,
gitignored), `q_fix_d0bfd16/` (Q records; `twin_logs_*` kept local, not committed), `inject_e16_t900.jsonl` (copied
from `../fast_refill_20261128/`), `trace/`.
