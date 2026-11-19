"""Brief B04 step 2 (b), 07 D145: a drone switched off from the panel lands on open ground outside the search area, on a
route clear of every scheduled drone by R_SAFE + buffer at every sample (the apron as columns); on its way home it keeps
its schedule and lands on its own pad (no route)."""
from __future__ import annotations

import math

import pytest

from cdawn.autonomy import bridge as br
from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import land_out as lo
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")


@pytest.mark.parametrize("r_comm,t_off,slot", [(50.0, 750.0, 4.0), (100.0, 900.0, 3.0)])
def test_switched_off_drone_lands_on_open_ground_clear_of_every_drone(r_comm, t_off, slot):
    s = cv.schedule_from_scenario(SC, MAN, r_comm, EP.r_safe_m, EP.t_max_battery_s, None)
    on = [(abs(s.slot_q(t_off, e) - slot), e) for e in range(1, 80) if s.slot_q(t_off, e) is not None]
    e = min(on)[1]
    owner = s.roster.owner
    pad = s.pads[owner(e)]
    r = lo.plan_switch_off(s, e, pad, t_off, owner)
    assert r is not None and r.t0 >= t_off and lo._outside(s, r.spot)
    assert r == lo.plan_switch_off(s, e, pad, t_off, owner)
    m = s.inp.min_sep_m
    t = r.t0
    while t <= r.t_land:
        p = lo.route_pos(s, r, t)
        if p is not None and p[2] > 1.0:
            for j in range(1, e + 3 * s.ch.n_slots + 4):
                if j == e or not s.launches_on(j) or t < s.takeoff_at(j):
                    continue
                jp = s.pads[owner(j)]
                sp = s.where(t, j, jp)
                ds = s.descent_start(j)
                if s.takeoff_at(j) <= t <= s.takeoff_at(j) + s.inp.arm_to_air_s + 3.0 or ds <= t <= ds + s.landing_budget:
                    d = br._seg_dist(p, jp, max(s.inp.takeoff_handoff_m, sp.pos[2]), 1.0)
                elif sp.phase == cv.PAD or sp.pos[2] <= 1.0:
                    continue
                else:
                    d = math.dist(p, sp.pos)
                assert d >= m - 1e-6, (j, t, d)
        t += 0.25


def test_on_its_way_home_it_keeps_its_schedule():
    s = cv.schedule_from_scenario(SC, MAN, 100.0, EP.r_safe_m, EP.t_max_battery_s, None)
    e = next(j for j in range(1, 80) if s.where(800.0, j, s.pads[s.roster.owner(j)]).phase == cv.HOME)
    assert lo.plan_switch_off(s, e, s.pads[s.roster.owner(e)], 800.0, s.roster.owner) is None


def test_a_switched_off_drone_never_lands_on_a_spot_another_route_lands_on():
    # 07 D175: the GCS passes the routes it knows of; a spot one of them lands on stays taken
    s = cv.schedule_from_scenario(SC, MAN, 50.0, EP.r_safe_m, EP.t_max_battery_s, None)
    on = [(abs(s.slot_q(750.0, e) - 4.0), e) for e in range(1, 80) if s.slot_q(750.0, e) is not None]
    e = min(on)[1]
    owner = s.roster.owner
    pad = s.pads[owner(e)]
    free = lo.plan_switch_off(s, e, pad, 750.0, owner)
    assert free is not None
    # a drone already landed on that spot (a route that ended long before)
    there = lo.Route(e + 40, 100.0, pad, 0.0, free.spot, free.spot, 0.0, 1.0, 1.0)
    r = lo.plan_switch_off(s, e, pad, 750.0, owner, others=(there,))
    assert r is not None and math.dist(r.spot, free.spot) >= s.inp.min_sep_m - 1e-6
