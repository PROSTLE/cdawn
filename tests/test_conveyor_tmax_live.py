"""W9.2 F5 (07 D240): a live T_MAX_BATTERY drop must not stop the outer search, and a rise must be acted on.

Twin, R_COMM 50 seed 1 on the 1 km mirror, T_MAX 20 -> 10 min at 300 s (`eval_results/w92_params_1km_20261126/`,
F5): the drop gave a 10-minute successor line, but two outer-search pieces recalled by the drop landed on open ground
out of radio range (396 s, 452 s). Their last telemetry heard at the GCS said EXCURSION, airborne, for the rest of the
run, so the GCS's "old line flown out" test never passed: it planned the old schedule (which has a successor) to the
end, and `residual.Planner` orders nothing while a successor waits. Outer-search launches ended at 118 s, 1 site of 10.
The rise back to 20 min at 900 s changed nothing (`Schedule.with_tmax` returned the schedule as it was).
"""
from __future__ import annotations

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import Simulation, make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")


def _gcs_with_a_line_that_ends(state: str):
    """The GCS holding a line whose last launch is past and which has a successor, every drone heard on its pad with
    the old line's tag except one, heard airborne in `state`."""
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     params_override={"R_COMM": 100.0}, use_tuned=False)
    while sim.t < 30.0:
        sim.step()
    g = sim.gcs
    s0 = g.turns.s
    t_a = s0.clock.step_time(3)
    u = s0.with_change(t_a, s0.inp, 0.0, s0.roster.sysids)      # same geometry: a successor always flies
    assert u.successor is not None and u.last_entry >= 1
    g.turns.set_schedule(u)
    t = u.takeoff_at(u.last_entry) + 1.0
    names = sorted(n for n in g.fleet if g.fleet[n].tel is not None)
    assert len(names) >= 2
    for n in names:
        f = g.fleet[n]
        f.tel = dict(f.tel, on_ground=True, state="PAD_READY", conv_tag=u.tag, roster_h=t)
        f.t_tel = t
    f = g.fleet[names[-1]]
    f.tel = dict(f.tel, on_ground=False, state=state, conv_tag=u.tag, pos=(0.0, 0.0, 70.0))
    f.t_tel = t - 600.0                                          # heard last long ago: it came down out of range
    return g, u, t


@pytest.mark.parametrize("state", ["EXCURSION", "LANDING_OUT", "LANDED_OUT"])
def test_a_drone_off_the_line_out_of_range_does_not_hold_the_gcs_on_the_old_line(state):
    g, u, t = _gcs_with_a_line_that_ends(state)
    g._conveyor_turns(t)
    assert g.turns.s is u.successor


def test_a_drone_still_flying_a_turn_of_the_old_line_holds_it():
    g, u, t = _gcs_with_a_line_that_ends("WORKING")
    g._conveyor_turns(t)
    assert g.turns.s is u


# ------------------------------------------------------------------ the rise (Schedule.with_tmax)
FULL, TEN = EP.t_max_battery_s, 0.5 * EP.t_max_battery_s


@pytest.fixture(scope="module")
def ten():
    """The line of a run started at half the battery limit, and the one started at the full limit."""
    s10 = cv.schedule_from_scenario(SC, MAN, 100.0, EP.r_safe_m, TEN, None)
    s20 = cv.schedule_from_scenario(SC, MAN, 100.0, EP.r_safe_m, FULL, None)
    return s10, s20


def _chain(s):
    out = []
    while s is not None:
        out.append(s)
        s = s.successor
    return out


def _sorties_fit(s, limit):
    hi = s.last_entry if s.last_entry is not None else 3 * s.ch.n_slots
    return all(s.sortie_s(e) <= limit - s.inp.landing_reserve_s + 1e-6
               for e in range(1, hi + 1) if s.launches_on(e))


def test_a_rise_ends_the_line_from_the_far_end_and_the_longer_line_follows(ten):
    s10, s20 = ten
    t_r = s10.clock.step_time(s10.ch.n_slots + 4) + 7.0
    up = s10.with_tmax(t_r, FULL)
    assert up is s10.with_tmax(t_r, FULL)                        # one object for every drone (07 D181)
    J = up.changes[-1][3]
    assert up.changes[-1][0] == "t_max_rise" and up.last_entry == J - 1
    assert all(up.takeoff_at(j) == s10.takeoff_at(j) for j in range(1, J))       # the past is not rewritten
    assert all(up.sortie_s(e) <= s10.sortie_s(e) + 1e-6 for e in range(1, J))     # no flight in the air gets longer
    nxt = up.successor
    assert nxt.inp.t_max_s == FULL and nxt.ch.n_slots == s20.ch.n_slots and nxt.ch.n_slots > s10.ch.n_slots
    assert nxt.takeoff_at(1) >= up.last_landing_s() - 1e-6     # launches once the old line is down
    assert nxt.tag != up.tag and _sorties_fit(nxt, FULL)
    # the end rule's order: the drones still out leave from the far end, the ones nearest the mast last
    out = [e for e in range(max(1, J - s10.ch.n_slots), J) if up.exit_step(e) >= J]
    exits = sorted((up.exit_step(e), -up.slides(e, J - 1)) for e in out)
    assert [x[1] for x in exits] == sorted(x[1] for x in exits)


def test_a_rise_after_a_drop_changes_nothing(ten):
    """07 D244: after a drop too few drones are left on their pads for the longer line."""
    s10, s20 = ten
    u = s20.with_tmax(s20.clock.step_time(s20.ch.n_slots + 2) + 5.0, TEN)
    assert u.successor is not None and u.successor.after_drop
    t_r = u.successor.takeoff_at(1) - 30.0
    assert u.with_tmax(t_r, FULL) is u and u.successor.with_tmax(t_r, FULL) is u.successor
    t_r2 = u.successor.takeoff_at(u.successor.ch.n_slots + 4) + 7.0
    assert u.successor.with_tmax(t_r2, FULL) is u.successor


def test_a_drop_after_a_rise_cuts_the_longer_line_that_has_not_started(ten):
    s10, s20 = ten
    t_r = s10.clock.step_time(s10.ch.n_slots + 4) + 7.0
    up = s10.with_tmax(t_r, FULL)
    assert up.longest_after() == FULL
    t_d = t_r + 20.0
    assert t_d < up.successor.takeoff_at(1)
    down = up.with_tmax(t_d, TEN)                                # this line already fits: the one after it is cut
    assert down is not up and down.longest_after() <= TEN + 1e-6
    assert all(down.takeoff_at(j) == up.takeoff_at(j) for j in range(1, up.last_entry + 1))
    for x in _chain(down)[1:]:
        assert _sorties_fit(x, TEN)
