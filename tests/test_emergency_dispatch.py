"""Emergency dispatch (template S7): after an operator's mark, the outer search's next drone flies the region first when the
line's footprint is over it later (`residual.Planner.mark`, `_dispatch`); never without a mark."""
import math
import types

import pytest

from cdawn.autonomy import residual as rs
from cdawn.config.loader import load_scenario
from cdawn.twin.sim import Simulation

SCEN = "uavsim_forest_1000"


@pytest.fixture(scope="module")
def world():
    sim = Simulation(SCEN, seed=1, fleet=24, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     params_override={"R_COMM": 100.0})
    for _ in range(3):
        sim.step()
    return sim


def _fake_gcs(s, k, spares):
    g = types.SimpleNamespace(
        events=[], bridges={}, switch_routes={}, _bridge_busy={}, t_eff=s.t_eff, buffer=s.inp.buffer_m,
        live=types.SimpleNamespace(snapshot=lambda: {"r_safe_m": s.inp.min_sep_m - s.inp.buffer_m}),
        power=types.SimpleNamespace(weight_n=1.0, climb_eff=1.0, hover=1.0 / k), fleet={})
    view = types.SimpleNamespace(owner=s.roster.owner, turns=s.roster.turns)
    g.turns = types.SimpleNamespace(s=s, view=lambda _s: view)
    for x in spares:
        g.fleet[x] = types.SimpleNamespace(
            sysid=x, name=f"uav_{x}", lost=False, battery_fault=False,
            tel={"t": 0.0, "on_ground": True, "state": "PAD_READY", "roster_h": 0.0, "pos": (*s.pads[x], 0.0),
                 "conv_excursion": None})
    return g


def _planner(world):
    """A fresh planner on the flight's schedule, its spares on their pads, ready (no twin)."""
    s = world.gcs.residual._sched
    k = rs.climb_s_per_m(world.gcs)
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    g = _fake_gcs(s, k, spares)
    p = rs.Planner.from_scenario(load_scenario(SCEN))
    p._origin = float(getattr(s, "t_origin", 0.0))
    p._on_schedule(g, s, 0.0)
    return s, g, p


def _beyond(world, p):
    """An uncovered cell's centre the line's footprint never passes over: the one farthest from the GCS."""
    s = p._sched
    a = p._area
    pts = [a.xy(a.cu[i], a.cw[j]) for i, j in a.open]
    pts = [q for q in pts if rs.geofence.of_schedule(s) is None
           or rs.geofence.of_schedule(s).contains(q[0], q[1], rs.geofence.of_schedule(s).margin + 30.0)]
    return max(pts, key=lambda q: math.dist(q, s.inp.gcs_xy))


def _cycles(s, g, p, t0, t1):
    for t in range(int(t0), int(t1), 2):
        for f in g.fleet.values():
            f.tel.update(t=float(t), roster_h=float(t))
        p._dispatch(g, s, float(t))
        if any(k >= rs.EMERGENCY_KEY for k in p.routes):
            return float(t)
    return None


def test_dispatch_fires_for_a_region_beyond_the_line(world):
    s, g, p = _planner(world)
    x, y = _beyond(world, p)
    assert world.gcs._first_over(s, x, y, 900.0) is None          # the line never has it under a footprint
    p.mark(x, y, 24.0, 900.0, lambda tt: world.gcs._first_over(s, x, y, tt))
    t = _cycles(s, g, p, 900.0, 1500.0)
    assert t is not None
    key = next(k for k in p.routes if k >= rs.EMERGENCY_KEY)
    r = p.routes[key]
    ev = [e for e in g.events if e["ev"] == "emergency_dispatch"]
    assert ev[-1]["dispatched"] is True and ev[-1]["drone"] == f"uav_{r.sysid}" and ev[-1]["part"] == key
    # its first search leg flies over the region, the footprint across it
    first = next(lg for lg in r.legs if lg.search)
    (ax, ay), (bx, by) = first.a[:2], first.b[:2]
    l2 = (bx - ax) ** 2 + (by - ay) ** 2
    f = min(max(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l2, 0.0), 1.0)
    assert math.dist((ax + f * (bx - ax), ay + f * (by - ay)), (x, y)) <= s.inp.footprint_across_m / 2.0
    assert rs.over_t(r, x, y) == pytest.approx(ev[-1]["t_over"], abs=0.1) and r.t0 >= t
    # the route was checked as every outer-search route: its battery and its landing
    assert r.t_land - r.t0 <= s.inp.t_max_s
    # once ordered, it is not ordered again
    n = len(p.routes)
    _cycles(s, g, p, t + 2.0, t + 40.0)
    assert len(p.routes) == n and len([e for e in g.events if e["ev"] == "emergency_dispatch"]) == len(ev)


def test_no_dispatch_when_the_line_is_over_it_sooner(world):
    s, g, p = _planner(world)
    x, y = _beyond(world, p)
    p.mark(x, y, 24.0, 900.0, lambda tt: tt + 5.0)                # the line's footprint is there in 5 s
    # 07 D265: the climb over its pad keeps the apron column longer, so the first clear launch here is tried at 1120 s
    # (was 960 s): the window is the firing test's
    assert _cycles(s, g, p, 900.0, 1500.0) is None
    ev = [e for e in g.events if e["ev"] == "emergency_dispatch"]
    assert ev and ev[-1]["dispatched"] is False and ev[-1]["why"] == "line sooner"
    assert p._marks[0]["done"] and not p.routes


def test_no_dispatch_without_a_mark(world, monkeypatch):
    s, g, p = _planner(world)

    def boom(*_a, **_k):
        raise AssertionError("dispatch looked at without a mark")

    monkeypatch.setattr(rs.Planner, "_dispatch", boom)
    for t in range(0, 1200, 2):
        for f in g.fleet.values():
            f.tel.update(t=float(t), roster_h=float(t))
        p.step(g, float(t))
    assert not p._marks and p._em_n == 0
    assert all(k < rs.EMERGENCY_KEY for k in list(p.routes) + list(p.done))
    assert not [e for e in g.events if e["ev"] == "emergency_dispatch"]


def test_the_gcs_marks_the_region_for_the_outer_search(world):
    p = world.gcs.residual
    n = len(p._marks)
    world.emergency(*_beyond(world, p))
    assert len(p._marks) == n + 1
    assert p._marks[-1]["r"] == pytest.approx(2.0 * world.gcs.found_r)
