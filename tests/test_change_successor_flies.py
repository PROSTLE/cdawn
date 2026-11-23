"""07 D211 (07 D182's rule on the R_COMM / R_SAFE change path): the successor a live geometry change plans
(`Schedule.with_change`) ends no earlier than one pass after it is whole and never earlier than the old line end.
Cut at the old line end, a late change's successor never launched: FLIGHTS_PENDING row 2's case, R_COMM 40 at the start
(the R_COMM 45 line, 07 D209), R_COMM 100 at 300 s (kept, 07 D206), R_SAFE 21 at 900 s (announced at 900.2 s,
successor 2439.9 s, old line end 1897.7 s)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from cdawn.twin.sim import Simulation


def _sched(r_comm: float):
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     fleet=20, params_override={"R_COMM": r_comm, "R_SAFE": 20.0, "T_MAX_BATTERY": 20.0},
                     use_tuned=False)
    return sim.gcs.turns.s


def _launches_before_end(succ) -> bool:
    J = succ.clock.last_step(succ.line_end_t - 1e-9) + 1
    return any(succ.launches_on(k) for k in range(1, J))


@pytest.fixture(scope="module")
def s40():
    return _sched(40.0)


def test_a_late_change_successor_flies_one_pass_once_whole(s40):
    assert s40.line_end_t is not None
    new = s40.with_change(900.2, replace(s40.inp, r_comm_m=100.0, r_safe_m=21.0), s40.t_eff, s40.fleet_sysids)
    succ = new.successor
    assert new.last_entry == 28 and round(succ.clock.t0, 1) == 2439.9          # the twin's announcement
    assert succ.clock.t0 > s40.line_end_t                                      # whole only after the old line end
    assert succ.line_end_t >= succ.sweep_t0 + succ.ch.pass_s - 1e-6
    assert succ.line_end_t >= s40.line_end_t
    assert _launches_before_end(succ)                                          # it launches (none on f6d5fe4)
    assert succ.clock.t0 >= new.last_landing_s() + succ.tm.takeoff_s - 1e-6    # still after the old line's last landing


def test_an_early_change_successor_is_whole_for_a_pass_too():
    """At T_MAX 20 min even a change at 60 s has its successor whole only after the old line end (the old line's drones
    launched up to T_eff after it land first): R_COMM 100 -> 50, whole at 1911.3 s, old line end 1878.9 s. On f6d5fe4
    it was cut before it was whole and never flew a pass."""
    s = _sched(100.0)
    new = s.with_change(60.2, replace(s.inp, r_comm_m=50.0), s.t_eff, s.fleet_sysids)
    succ = new.successor
    assert succ.sweep_t0 > s.line_end_t
    assert succ.line_end_t >= succ.sweep_t0 + succ.ch.pass_s - 1e-6
    assert _launches_before_end(succ)


def _chain_last_landing(s):
    """`Runner.last_landing_s`'s walk (cdawn/backends/uavsim/runner.py): the schedule and every successor."""
    out = None
    while s is not None:
        ll = s.last_landing_s()
        if ll is not None:
            out = ll if out is None else max(out, ll)
        s = s.successor
    return out


def test_the_runner_end_check_survives_a_late_change(s40):
    """FLIGHTS_PENDING row 2 in `uavsim` on f6d5fe4: the runner asks every tick when the last drone is down; after the
    900 s R_SAFE rise the cut successor had `last_entry` 0 and `last_landing_s` raised (`max()` of nothing), ending the
    mission at 900.15 s with 18 drones in the air. Now the successor flies, and its last landing is the run's end."""
    new = s40.with_change(900.2, replace(s40.inp, r_comm_m=100.0, r_safe_m=21.0), s40.t_eff, s40.fleet_sysids)
    end = _chain_last_landing(new)
    assert new.successor.last_entry >= 1
    assert end == new.successor.last_landing_s() and end > new.last_landing_s()


def test_a_schedule_that_launches_nobody_has_no_last_landing(s40):
    """The guard on its own: a line ended before its first step (`last_entry` 0) has no landing, not an error."""
    new = s40.with_change(900.2, replace(s40.inp, r_comm_m=100.0, r_safe_m=21.0), s40.t_eff, s40.fleet_sysids)
    cut = new.successor.with_line_end(s40.line_end_t)            # f6d5fe4's cut: before the successor's first step
    assert cut.last_entry == 0 and cut.last_landing_s() is None
    new.successor = cut
    assert _chain_last_landing(new) == new.last_landing_s()
