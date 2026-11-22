# B12 spare fix (07 D212) — twin, 2026-11-23

**What was wrong.** The review of B12 (merge `b12-merge` `5ef249a` onto `origin/main` `b03d590`) found that
`residual.Planner._order` took spares first. At fleet 20 (one spare, `uav_19`) the spare was ordered on the sweep at
1651 s for a 1928 s launch and marked busy from then on. A drone lost after 1651 s got no bridge. B12's `fail1` gate
flights all lost their drone before 1050 s, so the gate never tested this.

**The fix (code `090cd5f`, branch `claude/b12-spare-fix-d79ca0`).**
1. `Planner._order` orders drones with no turn left first, then spares, then drones that land before their next turn.
   It takes a spare only while another spare stays free for a bridge. A spare is free when it is reporting, not lost,
   has no battery fault, holds no bridge or sweep order, and is not busy after one.
2. A bridge wins over a sweep order that is not yet near its launch (as 07 D198's swap rule: `t + lead < t0 - lead`).
   `gcs._conveyor_bridges` may plan a bridge for that drone. If the bridge is ordered, `Planner.yield_to_bridge`
   drops the sweep order and logs `excursion_dropped` with why `bridge`; the part is planned again. The dropped
   route stays in the route checks until the drone's telemetry shows it dropped the order. On board, `agent._on_bridge`
   calls `residual.on_bridge`, which drops the order.
3. `REPORT_RANGE` (0.85) and `REPORT_HOLD_S` (15 s) are now in the scenario:
   `policy.residual_report_range_fraction: 0.85`, and the hover is `policy.plan_refresh_s` +
   `policy.residual_report_margin_s` (10 + 5 = 15 s). Same values, same behaviour.

**Flights.** Twin, macOS arm64, `uavsim_forest_500` as the console's New run (conveyor, fleet = analyser + 1 spare =
20), `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min, to 2400 s. Driver: `fly_late.py`, the review's driver, unchanged.
`late:T:ROLE:U` switches off a drone of display role ROLE (`RLY` relay, `SCT` search) at T s. Each code was flown from its
own worktree pinned to its commit:
- `base` is `origin/main` `b03d590` (no B12).
- `before` is `b12-merge` `5ef249a`.
- `after` is the fix. It was flown from a checkout of `5ef249a` with the changed files copied in;
  `diff -rq` shows its `cdawn/`, `scenarios/` and `tests/` identical to commit `090cd5f`.

42 flights, `jobs.txt`, `run.sh`, records in `records/<code>/`, tables in `summary.md` (`python summarise.py`).

**Reproduced.** The 14 `base` and `before` records the review flew (late cases, `baseline` seeds 1–3) are identical
event for event to these (same `event_sha256`).

## Result (twin)

| Case (seed 1 unless stated) | base: connectivity %, bridge | before | after | after − base (limit −1.7) |
|---|---|---|---|---|
| relay off at 1700 s | 83.47, `uav_19` entry 31 at 2067 s | 79.61, none | **81.98, `uav_19` entry 31 at 2067 s** | −1.49 |
| relay off at 2000 s | 89.99, `uav_19` entry 35 at 2067 s | 82.75, none | **88.37, `uav_19` entry 35 at 2067 s** | −1.62 |
| search drone off at 1700 s | 92.08, none | 90.40, none | **90.39, none** | −1.69 |
| search drone off at 2000 s | 91.92, `uav_19` entry 28 at 2067 s | 90.45, none | **90.27, `uav_19` entry 28 at 2067 s** | −1.65 |
| `baseline`, seeds 1–5 (mean) | 93.73, sites 9.80 | 92.03, sites 10.00 | **92.02, sites 10.00** | −1.71 |
| `fail1`, seeds 1–5 (mean) | 87.95, sites 9.80 | 86.36, sites 10.00 | **86.36, sites 10.00** | −1.59 |

- **0 hard-constraint events in all 42 flights** (collisions, separation, fence, flat batteries, overtime sorties).
  Closest pair 25.0 m in every flight; longest sortie 1174.4 s.
- **A bridge flies wherever the baseline flies one** (3 of 3 late cases, and `fail1` seeds 2, 3 and 5). It is the
  same drone, entry and launch as the baseline. Before the fix, none flew in the late cases.
- **Late-failure connectivity is no worse than the baseline less B12's undisturbed cost.** The four late cases cost
  1.49–1.69 points, against the undisturbed cost of 1.71 here (1.70 in B12's 20-seed gate). The two search cases pass
  by 0.01–0.05 points.
- **The sweep is still flown in full:** sites 10.00 over seeds 1–5 undisturbed and in `fail1`. Two line drones with no
  turn left now fly it (`uav_18` and `uav_0`, launches at 1928 and 1998 s); before the fix it was the spare and `uav_18`.
  `fail1` seeds 2–5 are event-identical before and after: the spare was already bridging there, so the old code also
  sent line drones. Seed 1 has the same events in number and drones, but differs in content.

**Not shown in these 42 flights** (flown since: fleet 21, see Checks below): the bridge-wins path (2) never fired here. At fleet 20 the only spare is never ordered on a
sweep now, and line drones are not bridge candidates unless they rejoin their own missed entry. It is covered by
`tests/test_residual.py::test_a_bridge_takes_a_drone_from_a_sweep_order_not_yet_near_its_launch` only.

**Not this fix's (B05 to decide):** every B12 sweep drone ends on an open-ground spot, not its pad (`landed_out`
in each record), which fails H4 of `tools/uavsim_pad_check.py` as written. `metrics.all_home` is false in all 42
flights, `base` included.

`verify_all.txt`: `python tools/verify_all.py` on `090cd5f`. All pass: ledger, hardcode and fair-play audits; 608 unit tests passed,
3 skipped; no upstream drift. The bridge-wins test came in the next commit; `tests/test_residual.py` with the hardcode and fair-play
audits, 26 passed.

## Checks after the first write-up (2026-11-23, twin)

`fly_check.py` is `fly_late.py` with three additions: spares beyond the console's fleet, several `late:` items joined by
`+`, and the end-of-mission `home` list kept. Jobs in `jobs_check.txt`, records in `records/check/<label>/`. Labels:
`after2` is `f9a527d` plus the `gcs.py` sort below (identical to the commit that carries this section); `mech` is the
same with spares sorted first in `Planner._order`, to force a spare onto the sweep; `base` is `b03d590`.

**A flaw found and fixed while setting this up.** The bridge planner tried spares in sysid order, so it would take a
spare off its waiting sweep even when the other spare was free. `gcs._conveyor_bridges` now tries free spares first and
spares holding a sweep order last (a stable sort; the owner still goes first for a rejoin).

| Flight | Result |
|---|---|
| The 4 late cases and `baseline` seed 1 on `after2` | **event-identical** to `records/after/` (`event_sha256`): the sort changes nothing there |
| Fleet 21 (spares `uav_19`, `uav_20`), relay drones off at 1700 and 1750 s, on `after2` | **The bridge-wins path flown end to end.** At 1651 s no line drone with no turn left was on its pad, so the shipped code ordered spare `uav_19` on the sweep (`uav_20` free). At 1711 s `uav_20` had no clear bridge, so the GCS dropped `uav_19`'s order (`excursion_dropped`, why `bridge`) and ordered it the bridge for entry 30 (launch 2067 s); the drone dropped the order and took the bridge. The part was planned again and flown by `uav_18` and `uav_0`. At 1750 s D198 moved `uav_19` inboard to entry 33; entry 30 then had no bridge. Connectivity 79.19 %, sites 10, 0 hard-constraint events |
| The same on `mech` | event-identical to `after2` (same `event_sha256`): the forcing was not needed |
| The same on `base` (no B12) | **the same bridges**: `uav_19` on entry 30 at 1711 s, moved to entry 33 at 1761 s, `uav_20` never bridges, entry 30 without a bridge. Connectivity 80.65 % (B12 costs 1.46 points here), sites 10, 0 hard-constraint events |
| `home` at 2400 s, `baseline` seed 1, `base` and `after2` | `base`: `uav_8`–`uav_17` not home (the line still flies: it lands drones until about 3000 s, and the twin stops at `mission.duration_s`); `after2`: the same plus `uav_0` and `uav_18` (down on their open-ground spots). `metrics.all_home` is false in every flight for that reason, not because of B12 |

Not B12's (found here, for B05): at fleet 21, seed 1, `uav_17` is judged lost at 593 s ("chain_neighbours_lost_it")
with no failure injected, on `base` too. `uav_20` found no clear bridge at 1711 or 1761 s on either code.
