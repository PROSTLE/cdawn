"""07 D229 (08 I51): an outer-search drone out of reach of the line meets a line drone mid-piece. Off unless the
scenario says so; when on, every ride stays in reach of a line drone on station, the route keeps one separation from
every line drone on station at every sample, flies every lane of its piece on the search layer, and lands inside its
battery limit. Twin only (the route's separation in uavsim is the flight's to show)."""
import math

from cdawn.autonomy import residual as rs
from cdawn.config import load_scenario
from cdawn.twin.sim import Simulation


def test_rendezvous_off_unless_the_scenario_says_so():
    sc = load_scenario("uavsim_forest_1000").with_overrides({"policy": {"mode": "conveyor"}})
    assert rs.Report.from_scenario(sc).rv_gap_s == 0.0 and rs.Report.from_scenario(sc).rv_reserve == 0.0
    on = sc.with_overrides({"policy": {"residual_rendezvous": True}})
    assert rs.Report.from_scenario(on).rv_gap_s > 0.0


def test_rendezvous_ride_in_reach_and_clear_of_the_line():
    sim = Simulation("uavsim_forest_1000", seed=1, fleet=24, log_dir=False,
                     overrides={"policy": {"mode": "conveyor", "residual_rendezvous": True,
                                           "residual_rendezvous_gap_s": 30.0,
                                           "residual_rendezvous_reserve_fraction": 0.2}},
                     params_override={"R_COMM": 100.0})
    p = sim.gcs.residual
    while sim.t < 150.0 and not any(r.rendezvous() for r in p.routes.values()):
        sim.step()
    r = next(r for r in p.routes.values() if r.rendezvous())
    s = p._sched
    inp = s.inp
    reach = p.rep.range_fraction * inp.r_comm_m
    rides = [lg for lg in r.legs if lg.rv and lg.a != lg.b]
    assert rides
    for lg in rides:
        assert lg.t1 - lg.t0 >= p.rep.hold_s - 1e-6
        t = lg.t0
        while t <= lg.t1:
            assert rs._in_reach(s, rs._leg_at(lg, t, inp.a_max_mps2), t, reach)
            t += 1.0
    m = inp.min_sep_m
    t, worst = r.t_top, math.inf
    while t <= r.t_home:
        q = r.pos(s, t)
        for _e, xy in rs._on_station(s, t):
            worst = min(worst, math.hypot(q[0] - xy[0], q[1] - xy[1], q[2] - s.zs))
        t += 0.5
    assert worst >= m - 0.05, worst
    for lg in r.legs:
        if lg.search:
            assert abs(lg.a[2] - s.zs) < 1e-9 and abs(lg.b[2] - s.zs) < 1e-9
    assert r.t_land - r.t0 <= inp.t_max_s - inp.landing_reserve_s + 1e-6


def test_in_range_order_flies_the_same_lanes():
    """07 D230: the in-range order is one of the eight orders of the same lanes, and the order as laid stays a fallback."""
    p = [[((0.0, 0.0), (0.0, 10.0)), ((5.0, 10.0), (5.0, 0.0))], [((20.0, 0.0), (20.0, 10.0))]]
    lanes = {frozenset(seg) for segs in p for seg in segs}
    orders = list(rs._orders(p))
    assert len(orders) == 8 and orders[0] == p
    for o in orders:
        assert {frozenset(seg) for segs in o for seg in segs} == lanes
