"""Brief B12 (07 D212): the area the conveyor line never passes over, computed from the line flown, swept once by a
drone on a route planned from the schedule alone: empty at R_COMM 100 (nothing changes), the far-edge corners at
R_COMM 50; the lanes cover every uncovered cell; a route stays one separation from every scheduled drone at every
sample (the line's take-offs and landings as columns over their pads), searches only after the last site appears,
hovers on its way home where its reports reach the GCS, lands inside its battery limit and before the mission ends,
and comes down only over its pad or an open-ground spot."""
from __future__ import annotations

import math

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import formation as fm
from cdawn.autonomy import residual as rs
from cdawn.autonomy.gcs import GCSBrain  # noqa: F401  (import check: the GCS builds its planner from the scenario)
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")
T_SEARCH = float(SC.get("sites.timing.window_s")[1])
T_END = SC.num("mission.duration_s")
DT = 0.25
REP = rs.Report.from_scenario(SC)


def _sched(r_comm: float, t_max_s: float | None = None):
    """07 D263: these tests check the sweep's planning and timing, so they plan without the organisers' geofence (as
    before it). On this 500 m world at R_COMM 50 the geofence leaves the back-row spares few or no straight climb legs
    to the corridor, and the cases below would order nothing; the geofence's own rules are `test_geofence.py`'s."""
    s = cv.schedule_from_scenario(SC, MAN, r_comm, EP.r_safe_m, t_max_s or EP.t_max_battery_s, None)
    s.fence = None
    return s


def _spares(s):
    return [x for x in s.fleet_sysids if x not in s.roster.sysids]


def _part0(s):
    """The first piece the GCS's planner would order: sized as `Planner._on_schedule` / `_order` size it, for the
    first launch the apron allows (a spot landing's tail)."""
    area = rs.uncovered(s.ch, s.inp)
    pat = rs.lanes(area, s.ch, s.inp)
    pad = max(s.pads.values(), key=lambda q: math.dist(q, area.xy(area.width, 0.0)))
    spares = _spares(s)
    t_l = rs.earliest_launch(s, spares[0], T_SEARCH - 150.0, s.roster.owner, (), spares, 3.0, until=T_END)
    tm = rs._timing(s, 3.0)
    budget = min(s.inp.t_max_s - s.inp.landing_reserve_s, T_END - t_l) - tm["spot_descent_s"]
    return rs.split(s, pat, pad, 3.0, budget, 2, rep=REP)[0]


def test_nothing_uncovered_at_full_range():
    s = _sched(100.0)
    assert s.ch.covered_fraction >= 1.0 - 1e-9
    area = rs.uncovered(s.ch, s.inp)
    assert area.open == () and rs.lanes(area, s.ch, s.inp) == []


def test_uncovered_corners_at_r_comm_50_lie_beyond_the_line():
    s = _sched(50.0)
    area = rs.uncovered(s.ch, s.inp)
    width = area.width
    assert 0.05 * width * (area.w_max - area.w_min) < area.area_m2 < 0.25 * width * (area.w_max - area.w_min)
    # every uncovered cell is in the far half of the area, away from the GCS
    assert min(area.cu[i] for i, _ in area.open) > width / 2.0
    # and not under any chain point's footprint at its own sweep coordinate
    hx, hw = s.inp.footprint_across_m / 2.0, s.inp.footprint_along_m / 2.0
    for i, j in area.open[::7]:
        x, y = area.xy(area.cu[i], area.cw[j])
        wc = min(max(area.cw[j], s.ch.w_lo), s.ch.w_hi)
        for q in [1.0 + k / 8.0 for k in range(8 * (s.ch.n_slots - 1) + 1)]:
            px, py = fm.slot_point(s.ch, wc, q)
            assert not (abs(px - x) <= hx and abs(py - y) <= hw)


def test_lanes_cover_every_uncovered_cell():
    s = _sched(50.0)
    area = rs.uncovered(s.ch, s.inp)
    pat = rs.lanes(area, s.ch, s.inp)
    assert pat
    hx, hw = s.inp.footprint_across_m / 2.0, s.inp.footprint_along_m / 2.0
    segs = [seg for p in pat for seg in p]
    for i, j in area.open:
        x, y = area.xy(area.cu[i], area.cw[j])
        ok = False
        for (ax, ay), (bx, by) in segs:                  # lanes run along y (w) at constant x (u) here
            if abs(ax - x) <= hx + 1e-6 and min(ay, by) - hw - 1e-6 <= y <= max(ay, by) + hw + 1e-6:
                ok = True
                break
        assert ok, (x, y)
    x0, x1, y0, y1 = s.inp.extent
    for (ax, ay), (bx, by) in segs:                      # inside the mission area
        assert x0 <= ax <= x1 and x0 <= bx <= x1 and y0 <= ay <= y1 and y0 <= by <= y1


def _traffic(s, t: float, e: int, pad):
    sp = s.where(t, e, pad)
    t_to, ds = s.takeoff_at(e), s.descent_start(e)
    if t < t_to:
        return None
    if t_to <= t <= t_to + s.inp.arm_to_air_s + 3.0 or ds <= t <= ds + s.landing_budget:
        return ("c", pad, max(s.inp.takeoff_handoff_m, sp.pos[2]))
    if sp.phase == cv.PAD or sp.pos[2] <= 1.0:
        return None
    return ("p", sp.pos)


def _dist(r, s, t, it):
    """Route r at t against a traffic item, as geometry: columns are vertical segments from 1 m up."""
    b = r.band(s, t)
    p = r.pos(s, t)
    if b is None and (p is None or p[2] <= 1.0):
        return math.inf
    if b is not None:
        lo, hi = max(b[0], 1.0), b[1]
        if it[0] == "c":
            gap = max(0.0, 1.0 - hi, lo - it[2])
            return math.hypot(math.dist(r.pad, it[1]), gap)
        q = it[1]
        dz = 0.0 if lo <= q[2] <= hi else min(abs(q[2] - lo), abs(q[2] - hi))
        return math.hypot(math.dist(r.pad, q[:2]), dz)
    if it[0] == "c":
        dz = 0.0 if 1.0 <= p[2] <= it[2] else min(abs(p[2] - 1.0), abs(p[2] - it[2]))
        return math.hypot(math.dist(p[:2], it[1]), dz)
    return math.dist(p, it[1])


@pytest.mark.parametrize("r_comm,t_max_s", [(50.0, None), (75.0, None)])
def test_route_is_clear_late_enough_and_inside_its_limits(r_comm, t_max_s):
    s = _sched(r_comm, t_max_s)
    pat = _part0(s)
    spares = _spares(s)
    x = spares[0]
    owner = s.roster.owner
    t_order = T_SEARCH - 150.0
    r = rs.plan(s, 0, pat, x, t_order, owner, (), spares, 3.0, search_from=T_SEARCH, land_by=T_END, rep=REP)
    assert r is not None
    assert r == rs.plan(s, 0, pat, x, t_order, owner, (), spares, 3.0, search_from=T_SEARCH, land_by=T_END, rep=REP)
    first = min(lg.t0 for lg in r.legs if lg.search)
    assert first >= T_SEARCH - 1e-6                      # it searches only after the last site has appeared
    assert r.t0 >= t_order - 1e-6
    assert r.t_land <= T_END + 1e-6                      # down before the mission ends
    assert r.t_land - r.t0 <= s.inp.t_max_s - s.inp.landing_reserve_s + 1e-6
    # it hovers where its reports reach the GCS, before the run ends (`report_points`)
    rh = r.report_hold()
    assert rh is not None and rh.t1 - rh.t0 >= REP.hold_s - 1e-9 and rh.t1 <= T_END
    assert math.dist(rh.a, (*s.inp.gcs_xy, 0.0)) <= REP.range_fraction * s.inp.r_comm_m + 1e-6
    assert min(math.dist(rh.a[:2], p) for p in s.inp.pads_xy) >= s.inp.min_sep_m - 1e-6
    # every lane is flown on the search layer
    flown = {(lg.a[:2], lg.b[:2]) for lg in r.legs if lg.search}
    for segs in pat:
        for p, q in segs:
            assert (tuple(p), tuple(q)) in flown
    for lg in r.legs:
        if lg.search:
            assert abs(lg.a[2] - s.zs) < 1e-9 and abs(lg.b[2] - s.zs) < 1e-9
    # one separation from every scheduled drone at every sample (an independent check of `bridge._Traffic`'s model)
    m = s.inp.min_sep_m
    n = s.ch.n_slots
    e_lo = max(1, s.clock.last_step(r.t0) - 2 * n - 4)
    entries = [e for e in range(e_lo, s.clock.last_step(r.t_land) + 2) if s.launches_on(e)]
    worst = math.inf
    t = r.t0
    while t <= r.t_land:
        for e in entries:
            pad = s.pads[owner(e)]
            it = _traffic(s, t, e, pad)
            if it is not None:
                worst = min(worst, _dist(r, s, t, it))
        t += DT
    assert worst >= m - 0.05, worst
    # it comes down only over its own pad or an open-ground spot outside the area
    x0, x1, y0, y1 = s.inp.extent
    if r.spot is not None:
        assert r.spot[0] < x0 - m or r.spot[0] > x1 + m or r.spot[1] < y0 - m or r.spot[1] > y1 + m


def test_band_holds_the_planned_height_during_take_off_and_landing():
    s = _sched(50.0)
    pat = _part0(s)
    spares = _spares(s)
    r = rs.plan(s, 0, pat, spares[0], T_SEARCH - 150.0, s.roster.owner, (), spares, 3.0,
                search_from=T_SEARCH, land_by=T_END, rep=REP)
    t = r.t0
    while t < r.t_top:
        lo, hi = r.band(s, t)
        z = r.pos(s, t)[2]
        assert lo - 1e-6 <= z <= hi + 1e-6
        t += DT


def test_recall_drops_an_order_not_yet_flown_and_keeps_one_inside_the_new_limit():
    s = _sched(50.0)
    pat = _part0(s)
    spares = _spares(s)
    r = rs.plan(s, 0, pat, spares[0], T_SEARCH - 150.0, s.roster.owner, (), spares, 3.0,
                search_from=T_SEARCH, land_by=T_END, rep=REP)
    assert rs.recall(s, r, r.t0 - 1.0, s.roster.owner) is None
    assert rs.recall(s, r, r.t0 + 60.0, s.roster.owner) == r       # same schedule: still inside its limit


def test_no_excursion_when_its_reports_cannot_reach_the_gcs():
    # R_COMM 40: no point a separation from the pads, gate and entry is in range of the GCS: nothing is planned
    s = _sched(40.0)
    assert rs.report_points(s, REP) == []
    pat = rs.lanes(rs.uncovered(s.ch, s.inp), s.ch, s.inp)
    if pat:
        spares = _spares(s)
        assert rs.plan(s, 0, pat, spares[0], T_SEARCH - 150.0, s.roster.owner, (), spares, 3.0,
                       search_from=T_SEARCH, land_by=T_END, rep=REP) is None


def test_planner_off_unless_the_policy_says_so():
    assert rs.Planner.from_scenario(SC.with_overrides({"policy": {"residual": False}})) is None
    p = rs.Planner.from_scenario(SC)
    assert p is not None and p.t_search == T_SEARCH and p.t_end == T_END


def test_next_turn_ends_after_the_line_last_launch():
    # a drone in the line has turns forever in its roster, but none launches after the line's last entry: the GCS's
    # look-up of its next turn returns None there instead of scanning without end (twin seed 2 hung at 1590 s)
    s = _sched(50.0)
    assert s.last_entry is not None
    view = cv.RosterView(s.roster)
    x = s.roster.sysids[0]
    t_after = s.takeoff_at(s.last_entry) + 1.0
    assert rs._next_turn(s, view, x, t_after, T_END) is None
    j = rs._next_turn(s, view, x, 0.0, T_END)
    assert j is not None and s.launches_on(j) and view.owner(j) == x


class _Drone:
    def __init__(self, sysid: int, t: float, pad):
        self.sysid, self.name, self.lost, self.battery_fault = sysid, f"uav_{sysid}", False, False
        self.tel = {"on_ground": True, "state": "PAD_READY", "roster_h": t, "t": t, "pos": (*pad, 0.0)}


class _GCS:
    """What `Planner._order` reads of the GCS: the fleet's telemetry, the turns, the routes it must keep clear of."""

    def __init__(self, s, drones):
        self.fleet = {d.name: d for d in drones}
        self.turns = type("K", (), {"s": s, "view": staticmethod(lambda _s: cv.RosterView(s.roster))})()
        self.live = type("L", (), {"snapshot": staticmethod(lambda: {"r_safe_m": EP.r_safe_m})})()
        self.buffer = SC.num("policy.separation_buffer_m")
        self.t_eff = SC.num("policy.change_effect_s")
        self.bridges, self.switch_routes, self._bridge_busy, self.events = {}, {}, {}, []


@pytest.mark.parametrize("free_spares", [1, 2])
def test_the_last_free_spare_is_never_ordered_on_a_sweep(free_spares):
    # 07 D213: the spares are the bridge planner's. Before, the planner ordered spares first, and at fleet 20 the only
    # spare was held from 1651 s for a 1928 s launch: a drone lost after 1651 s had no bridge (twin, R_COMM 50 seed 1).
    # Here only the spares hear the GCS on their pads; all but `free_spares` of them are lost
    s = _sched(50.0)
    spares = _spares(s)
    t = T_SEARCH - 300.0
    drones = [_Drone(x, t, s.pads[x]) for x in spares]
    for d in drones[free_spares:]:
        d.lost = True
    g = _GCS(s, drones)
    p = rs.Planner.from_scenario(SC)
    p._on_schedule(g, s, t)
    assert p._parts
    p._order(g, s, t)
    ordered = {r.sysid for r in p.routes.values()}
    if free_spares == 1:
        assert not ordered                               # the one free spare stays on its pad for a bridge
    else:
        assert ordered and ordered < set(spares[:free_spares])   # one spare flies the sweep, the other stays free


def test_a_bridge_takes_a_drone_from_a_sweep_order_not_yet_near_its_launch():
    # 07 D213: the bridge wins. The GCS drops the waiting sweep order (logged, the part planned again), clears its busy
    # time, keeps the route in the checks until the drone shows it dropped it, and the drone drops it on its pad
    s = _sched(50.0)
    spares = _spares(s)
    t = T_SEARCH - 300.0
    drones = [_Drone(x, t, s.pads[x]) for x in spares[:2]]
    g = _GCS(s, drones)
    p = rs.Planner.from_scenario(SC)
    p._on_schedule(g, s, t)
    p._order(g, s, t)
    (k, r), = p.routes.items()
    x = r.sysid
    lead = SC.num("policy.bridge_order_lead_s")
    assert p.waiting(x, t, lead) == k and p.waiting(x, r.t0 - lead, lead) is None   # too near its launch: it flies
    p.yield_to_bridge(g, x, t)
    assert k not in p.routes and x not in g._bridge_busy
    assert g.events[-1]["ev"] == "excursion_dropped" and g.events[-1]["why"] == "bridge"
    assert r in p.flying() and r not in p.flying(skip_sysid=x)    # the bridge for x is not checked against it
    ag = type("A", (), {"conv_excursion": r, "state": "PAD_READY", "name": f"uav_{x}", "events": []})()
    rs.on_bridge(ag, t + 1.0)
    assert ag.conv_excursion is None and ag.events[-1]["why"] == "bridge"
    tel = next(d for d in drones if d.sysid == x).tel
    tel.update({"t": t + 2.0, "conv_excursion": None})
    p.step(g, t + 2.0)
    assert r not in p.flying()                           # its drone dropped it: out of the checks


def test_a_skip_is_not_read_as_a_drop():
    """07 D205's skip, ("skip", j, leaver), is three long: read as a T_MAX_BATTERY drop, its missing J crashed the GCS
    once a sweep was ordered (twin, `eval_results/residual_skip_20261123/`). A skip changes nothing the sweep reads:
    the last drop (the line's own end, 07 D182, or a T_MAX_BATTERY drop) is the same with it as without it."""
    s = _sched(50.0)
    j = s.clock.n_fill + s.ch.n_slots + 2
    skipped = s.with_skip(j)
    assert skipped.changes[-1][0] == "skip" and rs.last_drop(skipped.changes) == rs.last_drop(s.changes)
    t_c = s.clock.step_time(j - 4)
    dropped = s.with_tmax(t_c, EP.t_max_battery_s * 0.75)
    d = rs.last_drop(dropped.changes)
    assert d is not None and d[0] != "skip" and len(d) >= 4
    assert rs.last_drop(dropped.changes + (("skip", j + 4, 3),)) == d        # a skip after a drop


@pytest.mark.parametrize("dt", [23.0, 23.124])
def test_a_schedule_on_the_runners_clock_plans_the_same_sweep_shifted(dt):
    """07 D220: the uavsim runner flies the schedule on its own clock (`Schedule.shifted(t_start)`, 23.124 s in
    FLIGHTS_PENDING row 3). The sweep's limits are mission seconds, so they move with it: the same pieces, the same
    budget, the order launched `dt` later, down by mission 2400 s and searching from mission 1800 s. Before, the limits
    stayed on the raw clock: in row 3 the budget was 23 s short and the second piece (down at 2398.25 s in the twin)
    was never ordered. A successor keeps its line's origin."""
    out = []
    for shift in (0.0, dt):
        s = _sched(50.0)
        s = s.shifted(shift) if shift else s
        assert s.t_origin == pytest.approx(shift)
        spares = _spares(s)
        t = 1700.0 + shift
        g = _GCS(s, [_Drone(x, t, s.pads[x]) for x in spares])
        p = rs.Planner.from_scenario(SC)
        p.step(g, t)
        assert p.routes
        out.append((p._parts, p._sizing[4], p._sizing[3] - shift, dict(p.routes), shift))
    (parts0, b0, l0, rr0, _), (parts1, b1, l1, rr1, sh) = out
    # launches are tried on a 1 s grid of the runner's clock, so a launch (and the budget sized from it) may move by
    # less than one grid step; before 07 D220 the budget was `dt` short
    assert parts1 == parts0 and abs(b1 - b0) <= rs.START_DT_S + 1e-9 and l1 == pytest.approx(l0)
    assert rr1.keys() == rr0.keys()
    for k, r1 in rr1.items():
        r0 = rr0[k]
        assert r1.sysid == r0.sysid and abs((r1.t0 - sh) - r0.t0) <= rs.START_DT_S + 1e-9
        assert r1.t_land - sh <= T_END + 1e-6
        assert min(lg.t0 for lg in r1.legs if lg.search) - sh >= T_SEARCH - 1e-6
    s = _sched(50.0).shifted(dt)
    t_c = s.clock.step_time(s.clock.n_fill + s.ch.n_slots)
    assert s.with_tmax(t_c, EP.t_max_battery_s * 0.75).successor.t_origin == pytest.approx(dt)


def test_a_stretch_beyond_the_clamp_is_still_a_lane():
    """A stretch of cells wholly beyond where the footprint reaches the area's edge clamps to one point; it is flown as
    a pass on the search layer, not a lane of 0 m (twin, the B14 pivot line at R_COMM 50: `sizing` raised
    StopIteration on a chunk whose only lane was 0 m long)."""
    from types import SimpleNamespace
    inp = SimpleNamespace(footprint_across_m=20.0, lane_overlap=0.0, footprint_along_m=40.0)
    ch = SimpleNamespace(w_lo=-80.0, w_hi=80.0)
    area = rs.Area(axis=0, sign=1.0, u_near=0.0, width=100.0, w_min=-100.0, w_max=100.0, cu=(10.0,), cw=(90.0, 95.0),
                   open=((0, 0), (0, 1)), cell_m2=25.0)
    pat = rs.lanes(area, ch, inp)
    segs = [seg for patch in pat for seg in patch]
    assert segs and all(math.dist(p, q) > 1.0 for p, q in segs)
    assert all(-80.0 - 1e-9 <= y <= 80.0 + 1e-9 for p, q in segs for y in (p[1], q[1]))
    s = _sched(50.0)
    z = rs.sizing(s, rs._flat(pat), next(iter(s.pads.values())), 3.0, rep=REP)
    assert z.lanes_s > 0.0
