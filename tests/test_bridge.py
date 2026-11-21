"""Brief B04 step 2 (a), 07 D144: a spare bridges a lost drone's hole one separation above its slot, on a route planned
from the schedule alone and clear of every scheduled drone by R_SAFE + buffer at every sample (scheduled take-offs and
landings taken as columns over their pads for their whole apron time), inside the battery limit, in radio reach of
both neighbours of the hole while it relays."""
from __future__ import annotations

import math

import pytest

from cdawn.autonomy import bridge as br
from cdawn.autonomy import conveyor as cv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")
DT = 0.25


def _sched(r_comm: float):
    return cv.schedule_from_scenario(SC, MAN, r_comm, EP.r_safe_m, EP.t_max_battery_s, None)


def _spares(s):
    return [x for x in s.fleet_sysids if x not in s.roster.sysids]


def _lost_on_station(s, t: float, slot: float) -> int:
    on = [(abs(s.slot_q(t, e) - slot), e) for e in range(1, 80) if s.slot_q(t, e) is not None]
    return min(on)[1]


def _traffic(s, t: float, e: int, pad):
    """A scheduled drone at t: ("p", xyz), ("c", pad, top) on the apron, or None (on the ground)."""
    sp = s.where(t, e, pad)
    t_to, ds = s.takeoff_at(e), s.descent_start(e)
    if t < t_to:
        return None
    if t_to <= t <= t_to + s.inp.arm_to_air_s + 3.0 or ds <= t <= ds + s.landing_budget:
        return ("c", pad, max(s.inp.takeoff_handoff_m, sp.pos[2]))
    if sp.phase == cv.PAD or sp.pos[2] <= 1.0:
        return None
    return ("p", sp.pos)


@pytest.mark.parametrize("r_comm,t_loss,slot", [(50.0, 750.0, 4.0), (100.0, 600.0, 7.0)])
def test_bridge_route_is_clear_stacked_and_in_reach(r_comm, t_loss, slot):
    s = _sched(r_comm)
    e = _lost_on_station(s, t_loss, slot)
    spares = _spares(s)
    owner = s.roster.owner
    r = br.plan(s, e, spares[0], t_loss + 10.0, owner, spares=spares)
    assert r is not None
    assert r == br.plan(s, e, spares[0], t_loss + 10.0, owner, spares=spares)            # deterministic
    _assert_clear_stacked_in_reach(s, r, e, t_loss + 10.0, owner, spares)


def _assert_clear_stacked_in_reach(s, r, e, t_order, owner, spares):
    """Route r for lost entry e, ordered at t_order: launched after the order, inside the battery limit, stacked one
    and two separations up, at every DT sample at least one separation from every scheduled drone (from every pad a
    hand-over may give its turn to), straight over the hole while it relays, in reach of both neighbours there."""
    inp = s.inp
    m = inp.min_sep_m
    assert r.t0 >= t_order
    assert r.t_land - r.t0 <= inp.t_max_s - inp.landing_reserve_s + 1e-6                 # inside the battery limit
    assert r.z >= s.zs + 2 * m - 1e-9 and (r.z_relay or r.z) >= s.zs + m - 1e-9
    lost_pad = s.pads[owner(e)]
    entries = [j for j in range(1, e + 3 * s.ch.n_slots + 4) if s.launches_on(j)]
    reach = 0.95 * inp.r_comm_m
    relayed = 0.0
    t = r.t0
    while t <= r.t_land:
        b = br.band(s, r, t)
        p = None if b is not None else br.route_pos(s, r, t, lost_pad)
        for j in entries:
            late = s.takeoff_at(j) >= t_order + s.t_eff - 1e-9      # a turn a later hand-over may move
            pads = [s.pads[owner(j)]] + ([s.pads[x] for x in spares if x != r.sysid] if late else [])
            for pad in pads:
                it = _traffic(s, t, j, pad)
                if it is None:
                    continue
                if b is not None:
                    d = (br._seg_dist(it[1], r.pad, b[1], 1.0) if it[0] == "p"
                         else br._col_dist(r.pad, (1.0, b[1]), it[1], (1.0, it[2])))
                elif p is None or p[2] <= 1.0:
                    continue
                else:
                    d = math.dist(p, it[1]) if it[0] == "p" else br._seg_dist(p, it[1], it[2], 1.0)
                assert d >= m - 1e-6, (j, pad, t, d)
        if r.t_join <= t < r.t_leave:
            x, y, _ = s.where(t, e, lost_pad).pos
            assert math.dist(p[:2], (x, y)) < 1e-6 and p[2] >= s.zs + m - 1e-9           # straight over the hole
            if abs(p[2] - (r.z_relay or r.z)) < 1e-6:
                relayed += DT
                for nb in (e - 1, e + 1):
                    sp = s.where(t, nb, s.pads[owner(nb)])
                    if sp.phase == cv.STATION:
                        assert math.dist(p, sp.pos) <= reach + 1e-6, (nb, t)
        t += DT
    assert relayed > 0.0
    assert br.route_pos(s, r, r.t_land + 1.0) is None


def test_a_deadline_gives_a_shorter_bridge_that_is_down_in_time():
    """08 I35, B05's switch-off case (link slot 3 lost at 700 s, R_COMM 50): the spare must be down in time for the
    lost drone's next turn, which D118 hands to it. The search as before only finds a bridge down at 2116 s, after
    that turn; told the deadline, the planner leaves the hole early for a clear descent on the spare's pad, and the
    route is held to the same separation, stacking and reach checks. With no deadline the route is unchanged."""
    s = _sched(50.0)
    e = _lost_on_station(s, 700.0, 3.0)
    spares = _spares(s)
    owner = s.roster.owner
    nxt = next(j for j in range(e + 1, e + 4 * s.ch.n_slots) if s.launches_on(j) and owner(j) == owner(e))
    land_by = s.takeoff_at(nxt) - s.landing_budget - s.swap
    r0 = br.plan(s, e, spares[0], 710.0, owner, spares=spares)
    assert r0 is not None and r0.t_land > land_by                                       # refused today (I35)
    r = br.plan(s, e, spares[0], 710.0, owner, spares=spares, land_by=land_by)
    assert r is not None and r.t_land <= land_by + 1e-6
    assert r.t0 < r0.t0 and br.low_s(r) > br.low_s(r0)                                  # sooner, and relays longer
    assert r.t_leave < s.clock.step_time(s.exit_step(e) - 1) - 1e-6                    # leaves the hole early
    assert r.t_leave + r.home_s <= r.t_desc + 1e-6                                      # home before its descent
    assert br.low_s(r) >= (r.t_join - r.t0) + (r.t_land - r.t_leave)                   # worth flying
    _assert_clear_stacked_in_reach(s, r, e, 710.0, owner, spares)


def test_a_deadline_keeps_a_route_that_meets_it_and_refuses_a_bridge_not_worth_flying():
    """08 I35: a deadline the first route meets leaves it unchanged; one that leaves only a short relay for the
    flight out and home gives no bridge (the airborne spare, often out of reach on the way, would cost the line's
    connectivity more than its relay gives back)."""
    s = _sched(100.0)
    e = _lost_on_station(s, 600.0, 7.0)
    spares = _spares(s)
    owner = s.roster.owner
    r0 = br.plan(s, e, spares[0], 610.0, owner, spares=spares)
    assert r0 is not None
    assert br.plan(s, e, spares[0], 610.0, owner, spares=spares, land_by=r0.t_land) == r0
    assert br.plan(s, e, spares[0], 610.0, owner, spares=spares, land_by=r0.t_land - 150.0) is None


def test_a_second_bridge_keeps_clear_of_the_first():
    s = _sched(100.0)
    spares = _spares(s)
    e1, e2 = _lost_on_station(s, 750.0, 4.0), _lost_on_station(s, 750.0, 7.0)
    r1 = br.plan(s, e1, spares[0], 760.0, s.roster.owner, spares=spares)
    r2 = br.plan(s, e2, spares[1], 760.0, s.roster.owner, (r1,), spares=spares)
    assert r1 is not None and r2 is not None
    m = s.inp.min_sep_m
    t = max(r1.t_top, r2.t_top)
    while t <= min(r1.t_desc, r2.t_desc):
        p, q = br.route_pos(s, r1, t), br.route_pos(s, r2, t)
        assert math.dist(p, q) >= m - 1e-6, t
        t += DT


def test_no_bridge_without_a_pad_or_once_the_hole_has_gone():
    s = _sched(50.0)
    e = _lost_on_station(s, 750.0, 4.0)
    assert br.plan(s, e, 9999, 760.0, s.roster.owner) is None                          # not in the manifest
    t_gone = s.clock.step_time(s.exit_step(e) - 1) + 1.0
    assert br.plan(s, e, _spares(s)[0], t_gone, s.roster.owner) is None                # nobody outboard any more
