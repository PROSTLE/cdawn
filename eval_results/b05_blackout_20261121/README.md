# B05 review and targeted set: the blackout rejoin (07 D195), twin only

2026-11-21, macOS arm64, `.venv`. Branch `blackout` (the console session; `a13e942`, `db98dbe`, `451b813`, on
`f6fcda4`) reviewed by B05 and merged into `b05` on `ed63bd4` with two fixes. The branch's own evidence is in
`../blackout_20261121/`. Nothing here is a `uavsim` result.

## Review of the diff (`cdawn/autonomy/agent.py`, `bridge.py`, `gcs.py`)

- **Fair play (CLAUDE.md §3 rule 2): pass.** The drone reports turns it missed from its own clock schedule
  (`conv_missed` in its own telemetry); the GCS reads only telemetry. No import of `cdawn.twin`, no ground truth.
  The full suite's fair-play and hardcode audits pass.
- **No hardcoding (§3 rule 3): pass.** The cruise layers are the schedule's return layer `zr` and `zs + 2 · (R_SAFE +
  buffer)`; times come from `bridge_wait_s`, `plan_refresh`, the schedule and the battery limit. The only literal is
  the 8 fixed-point iterations of the rendezvous (numerical; the slot moves far slower than `v_max`, so it converges).
- **Hard constraints (§3 rule 6): no risk found in the planner.** The late take-off from a middle pad is checked as a
  column over the pad (`band`) against every scheduled drone and route; the way out, the descent onto the moving slot
  (on the slot's own track, `z_over` from the cruise layer down to `zs` over `layer_s`, continuous with
  `Schedule.where` at `t_join + layer_s`) and the rest of the entry's schedule are checked too (`_Check.clear_span`
  to `t_land`), and only the entry itself is skipped. The landing is inside `T_MAX_BATTERY - landing_reserve` from the
  launch. `recall` keeps a rejoined drone on a new schedule only inside that limit. What the planner cannot show:
  how ArduCopter flies a launch from a middle pad and a descent onto a moving slot; that is a `uavsim` question.
- **Defect found (fixed here):** the inside-out rule (youngest missed entry first, an older one only once every younger
  one has its bridge) counted only the missed entries of owners already **steady** (heard for `bridge_wait_s`). The
  owners become steady one by one; in `blk_trace` seed 2 at `R_COMM` 50 the owners of entries 9 and 10 were steady at
  274.55 and 274.59 s, the owner of entry 11 at 275.06 s (`steady_trace.py`, `steady_trace_after3.txt`), so at 274.8 s
  entries 10 and 9 were ordered, no route was then found for 11, and both sat cut off beyond it: connectivity 0.854 →
  0.818, fully connected again 608.2 → 817.2 s after the radio returned. The code comment ("every such owner is heard
  before the first order") was not true.
  **Fix:** the rule counts the missed entries of every owner **heard**, and only a steady owner's entry is ordered;
  also, the drone reports a missed entry from the miss until its slot leaves the line (before, only once its slot was
  on station), and the GCS orders it only once on station (`tests/test_bridge_rejoin.py::
  test_a_missed_entry_not_yet_on_station_is_reported`, fails on the branch's agent). The second change alone changed
  nothing in the set (`after2`, identical to `after`).

## The targeted set (`fly_blackout.py`)

B04's gate driver (fleet `fleet_needed` + 1, the seed varying the flight) with two profiles added in memory, a
bit-error rate of 1 over the fill (pad-launch) period: `blk_trace` (the user's console sequence: 1e-5 at 86.2 s, 1 at
127.6 s, 1e-2 at 256.6 s, 0 at 298.8 s) and `blk_late` (1 from 200 to 330 s). × `R_COMM` 50, 100 × seeds 1–5:
20 flights per tree. Trees: `before` = `ed63bd4`; `after` = `ed63bd4` + the branch; `after2` = + the on-station
change; `after3` = + both fixes (the merged code). Per-flight json in `before/`, `after/`, `after2/`, `after3/`;
tables by `compare_blk.py` (`compare_before_after_after3.md`, `compare_before_after_after2.md`). The twin's camera
and radio share one random stream, so ±1 differences in one flight are noise: compare totals.

| tree (20 flights) | turns missed | missed entries refilled | sites | reports in 10 s | p95 detection → GCS, mean | connectivity, mean | longest outage, mean | fully connected again after the radio returns, mean | hard-constraint events | closest pair | longest sortie |
|---|---|---|---|---|---|---|---|---|---|---|---|
| before (`ed63bd4`) | 70 | 0 | 199 | 138 | 212.9 s | 0.8431 | 692.2 s | 349.2 s | 0 | 22.87 m | 1174.6 s |
| after (branch) | 70 | 51 | 198 | 143 | 148.3 s | 0.8831 | 320.6 s | 276.8 s | 0 | 22.87 m | 1174.6 s |
| **after3 (merged)** | 70 | **55** | 198 | **149** | **134.5 s** | **0.8882** | **318.2 s** | **253.5 s** | **0** | 22.87 m | 1174.6 s |

- `blk_late` (10 flights): 30 of 30 missed entries refilled, all by their owners; fully connected again at 50: 786.0
  → 403.0 s after the radio returns; at 100 unchanged (2.8 s). Identical in `after` and `after3`.
- `blk_trace` at 100 (5): 11 → 15 of 15 refilled in `after3`; reports in 10 s 35 → 41; p95 291.1 → 36.1 s (mean).
- `blk_trace` at 50 (5): 10 of 20 refilled (the two innermost each time; the outer two find no take-off window
  before their slots leave the line, as the branch found). On the branch connectivity fell in 4 of 5 (fully connected
  again 608.2 → 671.2–817.2 s); merged it is 0.848–0.849 against 0.844–0.854 before and fully connected again at
  608.2 s in all 5, as before. Reports in 10 s 36 → 37; p95 196.4 → 174.7 s (mean).
- Sites 199 → 198: `blk_late` seed 2 at 50 found 9 of 10 instead of 10 (every other flight equal), within the noise
  above. `blk_late` at 100: reports in 10 s 35 → 39, p95 58.5 → 22.6 s; at 50: 32 → 32, 305.5 → 304.6 s.
- Closest pair and longest sortie are the same flights' values before and after: the rejoins never set either.
- **B04's gate set and B02's check set** were event-identical on the branch (`../blackout_20261121/gates/`), and no
  flight in them misses a turn (`missed_turns.txt`); both fixes act only on a reported missed turn, so they cannot
  change those flights. Not re-flown.

## What `uavsim` must show (owed, before the autonomy freeze Wed 2026-11-25)

The twin never signs off separation or timing (CLAUDE.md §3 rule 1). One flight: `uavsim`, fleet 20, `R_COMM` 50,
the panel's bit-error rate 1 from about 127 s to 257 s (the user's sequence; `blk_trace` here), judged with
`tools/uavsim_bag_check.py`: the late take-off of a held drone from a middle pad (its climb column against the
apron's scheduled launches and landings), its descent from the 45 m return layer onto its moving slot, and its
landing on that entry's schedule. Pass: H1–H5 (no pair below `R_SAFE`, no sortie over `T_MAX_BATTERY`), the rejoin
on its slot within the schedule's tolerance, and the refilled entries' route to the mast.
