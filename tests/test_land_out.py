"""Brief B04 step 4, attempt 2 (07 D142): a drone the unwind gives up after a T_MAX_BATTERY drop lands on open ground
outside the search area, on a route every drone computes alike from the schedule, clear of every other drone by
R_SAFE + buffer at every sample; with no such ground, or no clear route, it keeps its schedule (07 D130)."""
from __future__ import annotations

import math
from dataclasses import replace

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import land_out as lo
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")


def _drop(r_comm: float, t_drop: float):
    s = cv.schedule_from_scenario(SC, MAN, r_comm, EP.r_safe_m, EP.t_max_battery_s, None)
    u = s.with_tmax(t_drop, 900.0)
    return u, u.changes[-1][3]


def _owner(s):
    return lambda e: s.pads.get(s.roster.owner(e))


def test_spots_lie_on_open_ground_inside_the_fence():
    s, _ = _drop(100.0, 1200.2)
    spots = lo.candidate_spots(s)
    m = s.inp.min_sep_m
    x0, x1, y0, y1 = s.inp.extent
    fx0, fx1, fy0, fy1 = s.inp.fence
    assert spots
    for x, y in spots:
        assert x < x0 - m or x > x1 + m or y < y0 - m or y > y1 + m          # outside the search area
        assert fx0 < x < fx1 and fy0 < y < fy1                                  # inside the fence
        assert min(math.dist((x, y), p) for p in s.inp.pads_xy) >= 2 * m        # clear of the apron


@pytest.mark.parametrize("r_comm", [50.0, 100.0])
@pytest.mark.parametrize("t_drop", [900.2, 1200.2])
def test_every_route_is_clear_of_every_drone_and_lands_on_open_ground(r_comm, t_drop):
    s, J = _drop(r_comm, t_drop)
    own = _owner(s)
    routes = lo.plan(s, J, own, t_drop)
    assert routes == lo.plan(s, J, own, t_drop)                                # the same on every drone
    lo_e = max(1, J - 4 * s.ch.n_slots - 4)
    given_up = [e for e in range(lo_e, J) if s.launches_on(e) and s.exit_step(e) >= J and s.overruns(e)]
    assert set(routes) <= set(given_up)
    m = s.inp.min_sep_m
    others = [e for e in range(lo_e, J + 2 * s.ch.n_slots + 2) if s.launches_on(e) and e not in routes]
    for g, r in routes.items():
        assert r.t0 >= t_drop and lo._outside(s, r.spot)
        t = r.t0
        while t <= r.t_land:
            p = lo.route_pos(s, r, t)
            if p is not None and p[2] > 1.0:
                for e in others:
                    sp = s.where(t, e, own(e))
                    if sp.phase != cv.PAD and sp.pos[2] > 1.0:
                        assert math.dist(p, sp.pos) >= m - 1e-6, (g, e, t)
                for g2, r2 in routes.items():
                    q = lo.route_pos(s, r2, t) if g2 != g else None
                    if q is not None and q[2] > 1.0:
                        assert math.dist(p, q) >= m - 1e-6, (g, g2, t)
            t += 0.25
    assert lo.route_pos(s, next(iter(routes.values())), 1e9) is None if routes else True


def test_with_no_open_ground_in_the_fence_nothing_is_planned():
    s, J = _drop(100.0, 1200.2)
    tight = replace(s.inp, pads_xy=tuple((s.inp.extent[0] + 30.0, y) for _, y in s.inp.pads_xy),
                    gcs_xy=(s.inp.extent[0] + 30.0, 0.0))
    s2 = object.__new__(cv.Schedule)
    s2.__dict__.update(s.__dict__)
    s2.inp = tight                                   # the fence is now the search area itself
    assert lo.candidate_spots(s2) == []


@pytest.mark.parametrize("r_comm", [50.0, 100.0])
@pytest.mark.parametrize("t_drop", [900.2, 1000.2])
def test_no_two_given_up_drones_land_on_one_spot(r_comm, t_drop):
    # 07 D175: a landed drone is below the check's 1 m, so a later route could descend onto it; these drops sent two
    # given-up drones to one spot before (20 s apart in the combined flight's twin dry run with the drop at 900 s)
    s, J = _drop(r_comm, t_drop)
    routes = lo.plan(s, J, _owner(s), t_drop)
    assert len(routes) >= 3
    spots = [r.spot for r in routes.values()]
    m = s.inp.min_sep_m
    assert all(math.dist(a, b) >= m - 1e-6 for i, a in enumerate(spots) for b in spots[i + 1:]), spots
