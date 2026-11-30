"""07 D265: an outer-search drone leaves its pad straight up to the cruise layer and only then flies across to its climb
point, so it never moves sideways over the other pads below one separation above the search layer (the top of every
take-off column and the layer the line's entrants fly out at). Before, since 07 D263 put the climb points in the
corridor, the leg from the pad to the climb point crossed the pad row at the search layer; in the twin (T3, R_COMM 100,
R_SAFE 25, seed 1, `35b0e74`) the drone lagged its clock there and passed 22.94 m from the next take-off below it."""
from __future__ import annotations

import math

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import formation as fm
from cdawn.autonomy import land_out as lo
from cdawn.autonomy import residual as rs
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")
DT = 0.1


def _old_out_legs(s, pad, cp, t_top: float, z_hi: float):
    """The way out before 07 D265: across at the search layer, then up over the climb point."""
    lb = rs._LegBuilder(s, (pad[0], pad[1], s.zs), t_top)
    lb.go((cp[0], cp[1], s.zs), s.inp.v_max_mps)
    lb.go((cp[0], cp[1], z_hi), s.inp.climb_max_mps)
    return tuple(lb.out)


def _samples(s, legs):
    a = s.inp.a_max_mps2
    for lg in legs:
        t = lg.t0
        while t <= lg.t1 + 1e-9:
            yield rs._leg_at(lg, t, a)
            t += DT


def low_over_other_pads(s, pad, pts) -> list:
    """The points of `pts` off its own pad, within one separation of another pad (horizontally) and lower than one
    separation above the search layer."""
    m = s.inp.min_sep_m
    others = [q for q in s.inp.pads_xy if math.dist(q, pad) > 1e-6]
    return [p for p in pts if math.dist(p[:2], pad) > 1e-6 and p[2] < s.zs + m - 1e-6
            and any(math.dist(p[:2], q) < m for q in others)]


@pytest.fixture(scope="module", params=[15.0, 20.0, 25.0])
def sched(request):
    s = cv.schedule_from_scenario(SC, MAN, 100.0, request.param, EP.t_max_battery_s, None)
    assert s.fence is not None                          # the organisers' geofence, as the hand-in flies
    return s


def test_the_old_way_out_crossed_the_pad_row_low_and_the_new_one_does_not(sched):
    s = sched
    tm = rs._timing(s, 3.0)
    crossed = 0
    for pad in s.pads.values():
        for cp in lo.climb_points(s, pad):
            old = list(_samples(s, _old_out_legs(s, pad, cp, 100.0, tm["z_hi"])))
            new = list(_samples(s, rs._out_legs(s, pad, cp, 100.0, tm["z_hi"])))
            crossed += bool(low_over_other_pads(s, pad, old))
            assert not low_over_other_pads(s, pad, new), (pad, cp)
            # off its pad only at the cruise layer
            assert all(abs(p[2] - tm["z_hi"]) < 1e-6 for p in new if math.dist(p[:2], pad) > 1e-6)
    assert crossed > 0                                  # the defect the rule removes is there on this site


def test_the_way_out_costs_what_it_did(sched):
    """The same two legs in the other order: the same time to the climb point and the same climb (battery and T_MAX
    checks unchanged)."""
    s = sched
    tm = rs._timing(s, 3.0)
    for pad in s.pads.values():
        for cp in lo.climb_points(s, pad):
            old = _old_out_legs(s, pad, cp, 50.0, tm["z_hi"])
            new = rs._out_legs(s, pad, cp, 50.0, tm["z_hi"])
            assert new[-1].b == old[-1].b == (cp[0], cp[1], tm["z_hi"])
            assert abs(new[-1].t1 - old[-1].t1) < 1e-9
            up = lambda legs: sum(max(0.0, lg.b[2] - lg.a[2]) for lg in legs)
            assert abs(up(new) - up(old)) < 1e-9
            assert math.isclose(sum(lg.t1 - lg.t0 for lg in new),
                                fm.leg_time(math.dist(pad, cp), s.inp.v_max_mps, s.inp.a_max_mps2)
                                + fm.leg_time(tm["z_hi"] - s.zs, s.inp.climb_max_mps, s.inp.a_max_mps2))


def test_the_way_out_stays_inside_the_geofence(sched):
    s = sched
    tm = rs._timing(s, 3.0)
    for pad in s.pads.values():
        for cp in lo.climb_points(s, pad):
            for p in _samples(s, rs._out_legs(s, pad, cp, 0.0, tm["z_hi"])):
                assert s.fence.contains(p[0], p[1]), (pad, cp, p)


def test_a_pad_with_no_climb_point_keeps_its_bound():
    """`sizing` and `duration_s` bound a route by its own pad as the climb point: a climb in place, as before."""
    s = cv.schedule_from_scenario(SC, MAN, 100.0, EP.r_safe_m, EP.t_max_battery_s, None)
    tm = rs._timing(s, 3.0)
    pad = next(iter(s.pads.values()))
    legs = rs._out_legs(s, pad, pad, 10.0, tm["z_hi"])
    assert len(legs) == 1 and legs[0].a == (*pad, s.zs) and legs[0].b == (*pad, tm["z_hi"])
