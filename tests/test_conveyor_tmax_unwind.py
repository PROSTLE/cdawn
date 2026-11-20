"""Brief B02 sixth session, F2 (07 D130): a live T_MAX_BATTERY drop during rotation.

Twin, seed 1, drop to 15 min (B02 fifth review, `eval_results/b02_review5_20261118/drop_rotation/`): the unwind took
its first leaver up to a period after the drop, oldest first, and a drone that could not make it took a landing window
from one that could; 8-10 drones ran flat, and two that ran flat on their way home fell past a drone on the line
(19.39 m, 15.25 m). One drone, on its pad with more than the new limit used, read an empty battery and built its
schedule 48 s late, so its next line ran on a different clock.
"""

from __future__ import annotations

import math

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy.observations import OwnState
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.eval import batch
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")


def _sched(r_comm: float) -> cv.Schedule:
    ch_fleet = None
    s = cv.schedule_from_scenario(SC, MAN, r_comm, EP.r_safe_m, EP.t_max_battery_s, ch_fleet)
    return s


@pytest.mark.parametrize("r_comm", [50.0, 100.0])
@pytest.mark.parametrize("t_drop", [900.2, 1200.2])
def test_the_unwind_gives_no_window_to_a_drone_that_is_late_anyway(r_comm, t_drop):
    s = _sched(r_comm)
    u = s.with_tmax(t_drop, 900.0)
    J = u.changes[-1][3]
    if u.changes[-1][0] != "t_max_unwind":
        pytest.skip("the line only shortens here")
    exits = [u.pause_exit[j] for j in sorted(p for p in u.pause_exit if p >= J)]
    late = [e for e in exits if u.overruns(e)]
    # the drones in time come first, every late one after them
    assert exits[: len(exits) - len(late)] == [e for e in exits if not u.overruns(e)]
    # the first leaver goes once the step under way is over (later only while the apron still takes the last
    # rotation's lander), not a period later
    start = s._unwind_start(J, t_drop)
    assert start - 1e-6 <= u.clock.step_time(J) < s.clock.step_time(J)
    # never more late than oldest first with the first leaver a period after the drop (the code before 07 D130)
    old = s._replan(J, 0, [e for e in range(max(1, J - 4 * s.ch.n_slots - 4), J) if s.exit_step(e) >= J],
                    t_drop, 900.0, kind="t_max_unwind")
    old.last_entry = J - 1
    old._space_unwind(J, sorted(p for p in old.pause_exit if p >= J),
                      [e for e in range(max(1, J - 4 * s.ch.n_slots - 4), J) if s.exit_step(e) >= J])
    assert len(late) <= sum(1 for e in exits if old.overruns(e))
    # the landings stay one at a time: each leaver's earliest arrival over any pad is a landing budget after the last
    prev = None
    for j in sorted(p for p in u.pause_exit if p >= J):
        tl = u.clock.step_time(j)
        go, xy, _ = u._fast_home(tl, u.exit_q(u.pause_exit[j]))      # 07 D183: home from where it stopped
        lo, hi = u._legs(xy)
        if prev is not None:
            assert go + lo >= prev - 1e-6
        prev = go + hi + u.landing_budget


def _own(name, t, frac, energy, on_ground=True):
    return OwnState(name, t, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0, frac, energy, on_ground, True)


def test_a_pad_drone_that_reads_an_empty_battery_builds_the_schedule_of_the_drop_time():
    job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": None,
           "params": {"R_COMM": 100.0}, "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": False,
           "use_tuned": False}
    sim = batch.make_sim(job)
    a, b = list(sim.agents.values())[:2]
    hover = a.power.hover
    cap0, cap1 = hover * EP.t_max_battery_s, hover * 900.0
    t_drop, t_swap = 1200.2, 1248.8
    s0 = a.conv
    # drone a: airborne-like reading, sees the new capacity at the drop
    a._conveyor_tmax(t_drop - 0.2, _own(a.name, t_drop - 0.2, 0.5, 0.5 * cap0, on_ground=False))
    a._conveyor_tmax(t_drop, _own(a.name, t_drop, 0.3, 0.3 * cap1, on_ground=False))
    # drone b: on its pad, 19 % left of the old battery, more than the new limit used: empty until its swap
    b._conveyor_tmax(t_drop - 0.2, _own(b.name, t_drop - 0.2, 0.19, 0.19 * cap0))
    b._conveyor_tmax(t_drop, _own(b.name, t_drop, 0.0, 0.0))
    assert b.conv is s0                                   # it cannot see the limit yet
    b._conveyor_tmax(t_swap, _own(b.name, t_swap, 1.0, cap1))
    assert a.conv is not s0 and b.conv is not s0
    assert a.conv.changes[-1] == b.conv.changes[-1]
    assert (a.conv.successor is None) == (b.conv.successor is None)
    if a.conv.successor is not None:
        assert math.isclose(a.conv.successor.clock.t0, b.conv.successor.clock.t0)
