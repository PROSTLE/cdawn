# 07 D232: the two fixes for B14 flight B's failure (07 D231), checked before the re-flight

Twin and fake fleet only, macOS arm64. **Not yet shown in `uavsim`**: flight B is re-flown on this commit.

**1. A runner stall is not a dead autopilot** (`cdawn/backends/uavsim/runner.py` `_check_autopilots`, `link.py`
`ap_msgs`).
- A link is judged silent only if it lags the clock by more than `autopilot_silent_s` **and** its autopilot delivered no
  message since the last check. In flight B, the 11 links judged dead had just delivered their socket backlog.
- A link judged silent that catches up again is restored (`autopilot_back`); only a radio this check cut is turned back
  on.
- `tests/test_uavsim_silent_stall.py` covers this on the fake fleet:
  - links whose messages arrive later and later, up to 4 s late, are never judged dead (**fails on `6f7a904`**, passes
    now);
  - a link that really falls silent is judged dead and, when it talks again, restored;
  - a radio the panel cut stays cut.
- D157's own tests (`tests/test_uavsim_silent.py`) pass unchanged.

**2. A planning cycle shares one memo of the line's positions** (`bridge._Memo`, `residual.plan`, `Planner._order`).
- Every route the outer-search planner checks in one cycle shares one cache of:
  - `Schedule.where`;
  - the traffic item of a scheduled drone at a sample;
  - another excursion's position.
- In the phases `where` computes without the pad (waiting at the entry point, entering, on station, climbing out, from
  the entrant's step time on), one answer per (t, entry) serves every pad.
- All of this is exact: the schedule does not change inside a cycle. `tests/test_bridge_memo_pads.py` checks 60,000
  random queries per range against `Schedule.where` itself.
- [`planner_wall.txt`](planner_wall.txt): twin on flight B's layout, to mission 420 s, same decisions. The 42 cycles
  take **396.0 → 139.9 s** wall in total, the slowest **147.5 → 46.3 s**.

**Twin check:**
- [`compare_twin.txt`](compare_twin.txt), from [`../compare_twin.py`](../compare_twin.py): `../../km1000_20261123/fly.py`,
  seeds 1–3, baseline, R_COMM 50 and 100, fleet 24, on `6f7a904` and on this tree. **12 of 12 event logs and judge logs
  identical**, the `provenance` record aside.
- Wall time per flight ([`flight_wall.txt`](flight_wall.txt)): R_COMM 100 1054–1058 → 643–651 s, R_COMM 50 430–435 →
  378–412 s.
- `../fly_layout_b14.py` on flights A's and B's layouts: identical to `../twin_layout_r50.json` and
  `../twin_layout_r100.json`.

**Tests:** `pytest` on `tests/test_uavsim_*.py`, `test_residual*.py`, `test_bridge*.py`, `test_design_cache.py`,
`test_no_hardcode.py` and `test_fairplay.py`: 153 passed before the two new files were added, and the new files pass.
The full suite exceeds 30 min on the Mac.
