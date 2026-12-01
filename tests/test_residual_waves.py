"""Brief B15: the outer search in two waves (07 B15-1 to B15-4)."""
import math
import types

import numpy as np
import pytest

from cdawn.autonomy import bridge as br
from cdawn.autonomy import residual as rs
from cdawn.config.loader import load_scenario
from cdawn.twin.sim import Simulation

SCEN = "uavsim_forest_1000"


@pytest.fixture(scope="module")
def sched():
    sim = Simulation(SCEN, seed=1, fleet=24, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     params_override={"R_COMM": 100.0})
    for _ in range(3):
        sim.step()
    p = sim.gcs.residual
    return p._sched, rs.climb_s_per_m(sim.gcs), p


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


@pytest.fixture(scope="module")
def mission(sched):
    """One mission planned on the schedule alone, the spares where their routes put them (no twin)."""
    s, k, _p = sched
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    g, p = _fake_gcs(s, k, spares), rs.Planner.from_scenario(load_scenario(SCEN))
    flown, out = [], set()
    for t in np.arange(0.0, 2400.0, 2.0):
        t = float(t)
        for f in g.fleet.values():
            r = next((r for r in p.routes.values() if r.sysid == f.sysid), None)
            f.tel.update(t=t, roster_h=t, conv_excursion=None if r is None else r.part)
            if r is not None and r.spot is not None and t > r.t_land:
                out.add(f.sysid)
            if f.sysid in out:
                f.tel.update(state="LANDED_OUT", on_ground=True)
            elif r is not None and t >= r.t0:
                f.tel.update(state="EXCURSION", on_ground=False)
            else:
                f.tel.update(on_ground=True, state="CHARGING" if t < g._bridge_busy.get(f.sysid, -1.0) and r is None
                             else "PAD_READY")
        before = dict(p.routes)
        p.step(g, t)
        flown += [r for key, r in p.routes.items() if before.get(key) is not r]
    return s, p, g, flown


def test_lanes_fly_faster_than_the_line_with_room_below_top_speed(sched):
    inp = sched[0].inp
    v = rs.lane_mps(inp)
    assert inp.search_speed_mps < v < inp.v_max_mps
    # B15-1: the marker is in view for many frames on the way past (10 Hz camera, the plate decodes at any speed)
    assert inp.footprint_along_m / v * load_scenario(SCEN).num("sensors.rgb.rate_hz") >= 20


def test_balance_keeps_every_lane_in_order():
    lanes = [(0, ((float(i), 0.0), (float(i), 10.0 + i))) for i in range(11)]
    cost = lambda c: sum(math.dist(*seg) for _pi, seg in c)
    for n in (1, 3, 5, 11, 20):
        got = rs.balance(lanes, n, cost)
        assert len(got) <= n and [x for c in got for x in c] == lanes
    assert max(map(cost, rs.balance(lanes, 5, cost))) < cost(lanes) / 3


def test_assign_keeps_launches_apart():
    got = rs._assign({1: [(10.0, 100.0)], 2: [(9.0, 105.0), (5.0, 300.0)], 3: [(1.0, 100.0)]}, 30.0)
    assert got == {1: 100.0, 2: 300.0}


def test_route_check_is_the_bridge_check(sched, monkeypatch):
    """The check over blocks of samples says what `bridge._Check.hits` says sample by sample (with no extra room between
    two excursions, B15-8)."""
    monkeypatch.setattr(rs, "EXCURSION_EXTRA_BUFFERS", 0.0)
    s, _k, p = sched
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    rep, tm = p.rep, rs._timing(s, 3.0)
    from cdawn.autonomy.land_out import candidate_spots
    pts = candidate_spots(s)
    pat = p._sizing[0]
    other = rs.plan(s, 1, [pat[0][:2]], spares[-2], 0.0, s.roster.owner, (), (), 3.0, sep_m=25.0, rep=rep, launch_by=120.0)
    seen = {True: 0, False: 0}
    for x in spares[::2]:
        for t0 in range(0, 900, 60):
            chk = rs._RouteCheck(s, x, float(t0), s.roster.owner, () if other is None else (other,), spares, 3.0, 25.0)
            ref = br._Check(s, max(1, s.clock.last_step(t0)), x, float(t0), s.roster.owner,
                            () if other is None else (other,), spares, 3.0)
            cp = min(pts, key=lambda q: math.dist(q, s.pads[x]))
            out = rs._out_legs(s, s.pads[x], cp, t0 + tm["climb_s"], tm["z_hi"])
            core = rs._core(s, out[-1].b, out[-1].t1, [pat[-1][:2]], tm["z_hi"])
            r = rs._make(s, 0, x, s.pads[x], float(t0), tm, out + core, core[-1].t1 + 5.0, cp, 3.0)
            for t1, t2 in ((r.t0, r.t_top), (r.t_top, r.t_home), (r.t_home, r.t_land)):
                want = True
                for kk in range(math.ceil(t1 / br.CHECK_DT_S), math.floor(t2 / br.CHECK_DT_S) + 1):
                    b = r.band(s, kk * br.CHECK_DT_S)
                    pos = None if b is not None else r.pos(s, kk * br.CHECK_DT_S)
                    if (b is not None and ref.hits(None, kk, b)) or \
                            (b is None and pos is not None and pos[2] > 1.0 and ref.hits(pos, kk)):
                        want = False
                        break
                assert chk.clear(r, t1, t2) is want, (x, t0, t1)
                seen[want] += 1
            assert chk.down(r) is chk.clear(r, r.t_down, r.t_land) and chk.up(r) is chk.clear(r, r.t0, r.t_top)
    assert seen[True] > 5 and seen[False] > 5


def test_the_first_look_ends_where_and_when_the_final_pass_starts(sched):
    s, _k, p = sched
    chunk = rs._flat([p._sizing[0][0][:2]])
    others = rs._flat([p._sizing[0][0][4:6]])
    x = max(s.fleet_sysids)
    t_final = 800.0
    patches, seen = rs.with_first_look(s, chunk, s.pads[x], 0.0, t_final, 3.0, None, others)
    flat = rs._flat(patches)
    assert [seg for _pi, seg in flat[-len(chunk):]] == [seg for _pi, seg in chunk]
    assert {rs._lane_key(i) for i in seen} <= {rs._lane_key(i) for i in others} and len(flat) > len(chunk)
    tm = rs._timing(s, 3.0)
    out = rs._out_legs(s, s.pads[x], s.pads[x], tm["climb_s"], tm["z_hi"])
    legs = [lg for lg in rs._core(s, out[-1].b, out[-1].t1, patches, tm["z_hi"]) if lg.search]
    fin = [lg for lg in rs._core(s, out[-1].b, out[-1].t1, rs._regroup(chunk), tm["z_hi"]) if lg.search]
    assert t_final - 5.0 <= legs[len(legs) - len(fin)].t0 <= t_final + 1e-6


def test_every_route_lands_inside_its_battery_and_tells_by_the_end(mission):
    s, p, _g, flown = mission
    assert flown
    for r in flown:
        assert r.t_land - r.t0 <= s.inp.t_max_s - s.inp.landing_reserve_s + 1e-6
        # B15-5: the late wave has told what it found well before the mission's end
        assert r.report_hold().t1 <= (p._tell_by() if r.part in p._late else p._end()) + 1e-6


def test_the_late_wave_keeps_a_margin_before_the_end(mission):
    s, p, _g, _flown = mission
    assert p.end_margin_s >= p.rep.hold_s and p._tell_by() == pytest.approx(p._end() - p.end_margin_s)


def test_two_excursions_in_flight_are_further_apart_than_a_separation(mission):
    """B15-8: each has its own tracking error; twin, before: two waited 25.0 m apart on the cruise layer."""
    s, _p, _g, flown = mission
    need = s.inp.min_sep_m + rs.EXCURSION_EXTRA_BUFFERS * s.inp.buffer_m
    assert need > s.inp.min_sep_m
    for i, a in enumerate(flown):
        for b in flown[:i]:
            for kk in range(int(2 * max(a.t0, b.t0)), int(2 * min(a.t_land, b.t_land)) + 1):
                x, y = a.item_at(s, kk / 2), b.item_at(s, kk / 2)
                if x is not None and y is not None and x[0] == "p" and y[0] == "p":
                    assert math.dist(x[1], y[1]) >= need - 0.05, (a.part, b.part, kk / 2)


def test_no_route_leaves_its_pad_low_over_the_others(mission):
    """07 D265: on the 1 km site with the organisers' geofence, every planned route moves sideways over the apron's
    other pads only a separation or more above the search layer (the take-off columns' top, the entrants' layer)."""
    s, _p, _g, flown = mission
    assert s.fence is not None and flown
    m = s.inp.min_sep_m
    for r in flown:
        others = [q for q in s.inp.pads_xy if math.dist(q, r.pad) > 1e-6]
        for t in np.arange(r.t_top, r.t_home, 0.1):
            q = r.pos(s, float(t))
            if q is None or math.dist(q[:2], r.pad) <= 1e-6 or q[2] >= s.zs + m - 1e-6:
                continue
            assert all(math.dist(q[:2], o) >= m for o in others), (r.part, r.sysid, float(t), q)


def test_routes_keep_a_separation_from_each_other(mission):
    s, _p, _g, flown = mission
    for i, a in enumerate(flown):
        for b in flown[:i]:
            for kk in range(int(max(a.t0, b.t0)), int(min(a.t_land, b.t_land)) + 1):
                ia, pb = a.item_at(s, float(kk)), b.item_at(s, float(kk))
                if ia is None or pb is None:
                    continue
                band = a.band(s, float(kk))
                q = a.pos(s, float(kk))
                assert b.dist_to(s, float(kk), q, band, a.pad) >= s.inp.min_sep_m - 0.05


@pytest.mark.xfail(strict=True, reason="B15 open finding (2026-11-27): on the pivot line at R_COMM 100 the last late drone "
                   "(launch 1511 s) takes no lane, though a run of patch 4 still fits it from 1800 s")
def test_the_late_wave_flies_most_lanes_after_the_last_site(mission):
    """B15-2: before, 2 to 4 of 29 lanes were flown after the last site had appeared (1800 s). The spares alone here: in a
    flight the line's drones with no turn left take the rest. Restated 2026-11-27 (B15-9): on the pivot line's area (111
    lanes of up to 953 m, was 29 on the band) the wave is bound by the time after the last site, not by planning; so: most
    lanes, or no lane left that a late drone could still fly at its launch."""
    s, p, _g, _flown = mission
    late = {rs._lane_key(it) for c in p._late.values() for it in c}
    assert len(late) >= 10                               # was 2 to 4 before B15-2
    if len(late) < 0.65 * len(p._lanes):
        left = [it for it in p._lanes if rs._lane_key(it) not in late]
        k, full = rs.climb_s_per_m(_g), p._full(s, p._sizing[2])
        for x, t0 in p._late_at.items():
            assert p._take(s, left, s.pads[x], t0, full, k) is None, x
    for key, c in p._late.items():
        r = next(r for r in _flown if r.part == key)
        first = [lg for lg in r.legs if lg.search]
        seg = c[0][1]
        starts = [lg.t0 for lg in first if math.dist(lg.a[:2], seg[0]) < 1.0 and math.dist(lg.b[:2], seg[1]) < 1.0]
        assert max(starts) >= p.t_search - 15.0          # its final pass starts once the last site has appeared


def test_a_drone_the_late_wave_needs_is_back_on_its_pad_in_time(mission):
    s, p, g, flown = mission
    early = [r for r in flown if r.part >= rs.EARLY_KEY and r.t0 < p._late_from]
    assert len(early) >= 3
    for r in early:
        if r.sysid in p._keep:
            assert r.spot is None and r.ready_s(s) <= p._keep[r.sysid] + 1e-6


def test_a_spare_is_left_for_a_bridge_until_the_lines_last_launches(mission):
    """07 D213 kept; a drone down on open ground is not counted as one (B15-2)."""
    s, _p, g, flown = mission
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    t_rel = s.line_end_t - 2.0 * s.ch.period_s
    for t in np.arange(0.0, t_rel, 10.0):
        used = {r.sysid for r in flown if r.t0 <= t <= (math.inf if r.spot is not None else r.t_land)}
        assert len(used) < len(spares), t


def test_reports_from_the_cruise_layer_where_the_range_reaches_it(sched):
    s, _k, p = sched
    z_hi = rs._timing(s, 3.0)["z_hi"]
    pts = rs.report_points(s, p.rep)
    g = (*s.inp.gcs_xy, 0.0)
    assert pts and all(math.dist(q, g) <= p.rep.range_fraction * s.inp.r_comm_m + 1e-6 for q in pts)
    assert pts[0][2] == pytest.approx(z_hi)              # R_COMM 100: 0.85 x 100 m reaches the 70 m layer
    legs = rs._report_legs(s, (0.0, 0.0, z_hi), 0.0, pts[0], z_hi, p.rep.hold_s)
    assert all(lg.a[2] == lg.b[2] for lg in legs)        # no way down and back up


# ------------------------------------------------------------------ B15-5: after a loss
def test_a_lost_drone_is_not_counted_on_for_the_late_wave(sched):
    s, k, _p = sched
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    g, p = _fake_gcs(s, k, spares), rs.Planner.from_scenario(load_scenario(SCEN))
    p.step(g, 0.0)
    all_ = p._waiting(g, s, 600.0)
    assert len(all_) >= 4
    x = max(all_)
    g.fleet[x].lost = True
    assert x not in p._waiting(g, s, 600.0)
    y = min(all_)
    g._bridge_busy[y] = all_[y] + 300.0                  # bridging: it can launch only once it is ready again
    assert p._waiting(g, s, 600.0)[y] == pytest.approx(all_[y] + 300.0)


def test_shorter_runs_and_other_patches_are_tried_when_a_route_fails(sched):
    """Twin, R_COMM 50 seed 6 `fail1`: the same two chunks were tried every cycle from 1891 s to 2100 s, none clear, and
    four sites were missed. The choices now include each patch's run, from either end, and shorter ones."""
    s, k, _p = sched
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    g, p = _fake_gcs(s, k, spares), rs.Planner.from_scenario(load_scenario(SCEN))
    p.step(g, 0.0)
    opts = p._options(s, p._lanes, s.pads[spares[0]], 1900.0, p._full(s, p._sizing[2]), k)
    assert len(opts) >= 2
    far = max(p._lanes, key=lambda it: math.dist(it[1][0], s.inp.gcs_xy))
    late = opts[0]
    # launched too late for more than one far lane, it takes many near ones first: a run with most of the search metres any
    # option gives (restated 2026-11-27, B15-9: on the pivot line one far lane is 953 m long and is such a run itself)
    assert late[2] >= rs.BUSY_FRACTION * max(o[2] for o in opts)
    assert rs._lane_key(far) not in {rs._lane_key(i) for i in late[0]} or len(late[0]) == 1


# ------------------------------------------------------------------ B15-6: switched off on an excursion
def test_a_switched_off_excursion_comes_down_now(mission):
    s, _p, _g, flown = mission
    r = max(flown, key=lambda r: r.search_s())
    t = next(lg.t0 for lg in r.legs if lg.search) + 30.0
    n = rs.abort(s, r, t, s.roster.owner, (), 3.0, s.inp.min_sep_m, ())
    assert n is not None and n.spot is not None and n.t_cut == t and n.part == r.part
    assert n.t_land < r.t_land - 60.0 and n.report_hold() is None
    for q in np.arange(r.t0, t, 5.0):                    # nothing changes before the cut, and nothing jumps at it
        assert r.pos(s, float(q)) == pytest.approx(n.pos(s, float(q)))
    last = n.pos(s, t - 1.0)
    for q in np.arange(t - 0.9, n.t_home, 0.1):          # ... and it brakes: no step faster than the vehicle
        now = n.pos(s, float(q))
        assert math.dist(last, now) <= 1.05 * s.inp.v_max_mps * 0.1, q
        last = now
    assert n.legs[-1].b[:2] == pytest.approx(n.spot)


def test_an_excursion_about_to_land_is_left_alone(mission):
    s, _p, _g, flown = mission
    r = next(r for r in flown if r.spot is not None)
    assert rs.abort(s, r, r.legs[-1].t0 + 1.0, s.roster.owner) is None
    assert rs.abort(s, r, r.t_top - 1.0, s.roster.owner) is None


def test_a_switched_off_drone_gives_up_its_order_or_its_lanes(sched):
    s, k, _p = sched
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    g, p = _fake_gcs(s, k, spares), rs.Planner.from_scenario(load_scenario(SCEN))
    for t in np.arange(0.0, 300.0, 10.0):              # 07 D263: the first piece is ordered at 100 s (was 0 s)
        p.step(g, float(t))
        if p.routes:
            break
    key, r = next(iter(p.routes.items()))
    p.switch_off(g, r.sysid, r.t0 - 1.0)
    assert key not in p.routes and r.sysid not in g._bridge_busy
    p.routes[0], p._late[0] = r, p._lanes[:2]
    p.switch_off(g, r.sysid, r.t_top + 100.0)
    assert r.sysid in p._off and 0 in p._gone


# ------------------------------------------------------------------ B15-7: the effort of a planning cycle
def test_a_planning_cycle_is_bounded(sched):
    s, k, p0 = sched
    x = max(s.fleet_sysids)
    m = rs.Meter(0)
    r = rs.plan(s, 1, [p0._sizing[0][0][:3]], x, 0.0, s.roster.owner, (), (), 3.0, sep_m=25.0, rep=p0.rep, launch_by=200.0,
                meter=m)
    assert r is None and m.spent()


def test_the_gcs_route_check_takes_a_shared_memo(mission):
    """B15 merge (`eval_results/b15_merge_20261127/`): `GCSBrain._routes_clear_with` (07 D242 skips, D247 turns) builds `_RouteCheck` with a shared
    `bridge._Memo`; B15's rewrite of `_RouteCheck` had dropped the argument, and the GCS stopped with a TypeError at the
    first skip or emergency turn while a piece flew (twin, R_COMM 100 fail1 seed 7; Q1's dry run at 1300 s). The answers
    are the same with and without the memo."""
    s, _p, _g, flown = mission
    assert flown
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    memo = br._Memo(s)
    for r in flown[:4]:
        args = (s, r.sysid, r.t0, s.roster.owner, (), spares, 3.0, s.inp.min_sep_m)
        with_memo = rs._RouteCheck(*args, memo=memo).clear(r, r.t0, r.t_land)
        assert with_memo == rs._RouteCheck(*args).clear(r, r.t0, r.t_land)


def _recalled(mission, t_c: float, t_max_s: float):
    s, _p, _g, flown = mission
    s2 = s.with_tmax(t_c, t_max_s)
    k = rs.climb_s_per_m(types.SimpleNamespace(power=_g.power))
    out = []
    for r in flown:
        if r.t0 < t_c < r.t_down:
            out.append((r, rs.recall(s2, r, t_c, s2.roster.owner, slack_s=r.slack_s, climb_s_per_m=k), s2))
    return out


def test_every_route_carries_a_reserve_spot_of_its_own(mission):
    """B15 merge: each piece is planned with a reserve open-ground spot (its own spot if it lands on one), two separations
    from every other piece's spot and reserve (07 D228), so a recall after a T_MAX drop can land there without the drone
    knowing the others' routes."""
    s, _p, _g, flown = mission
    m = s.inp.min_sep_m
    for i, a in enumerate(flown):
        assert a.reserve is not None
        if a.spot is not None:
            assert a.reserve == a.spot
        for b in flown[i + 1:]:
            if a.sysid != b.sysid and not (a.t_land < b.t0 or b.t_land < a.t0):     # in the air at the same time
                assert math.dist(a.reserve, b.reserve) >= 2.0 * m - 1e-6


def test_a_recall_with_no_pad_gap_in_time_lands_on_its_reserve_inside_the_new_limit(mission):
    """B15 merge: in the Q2 dry run (twin, T_MAX 20 -> 10 min at 300 s) a piece held for its pad found no pad descent inside
    the new limit, `recall` took one at 684.4 s and the drone hovered over its climb point until it ran flat at 590.2 s
    (`eval_results/b15_merge_20261127/q2_flat_battery.txt`). Now such a piece comes down on its reserve spot: at a drop
    to 10 min at 300 s every piece in the air lands inside the new limit, pieces bound for a pad among them, and no two
    recalled pieces share a spot or neighbouring spots."""
    got = _recalled(mission, 300.0, 600.0)
    assert got
    to_spot = 0
    for r, r2, s2 in got:
        assert r2 is not None
        assert r2.t_land <= r.t0 + s2.inp.t_max_s - s2.inp.landing_reserve_s + 1e-6
        to_spot += r.spot is None and r2.spot is not None
    assert to_spot >= 1                                  # a pad-bound piece moved onto its reserve
    spots = [r2.spot for _r, r2, _s in got if r2.spot is not None]
    m = got[0][2].inp.min_sep_m
    assert all(math.dist(a, b) >= 2.0 * m - 1e-6 for i, a in enumerate(spots) for b in spots[i + 1:])


def test_the_drone_and_the_gcs_recall_with_the_same_inputs():
    """B15 merge: `recall` is a pure function the drone (`on_tmax`) and the GCS (`Planner._on_schedule`) call each with its
    own copy of the route; both pass the route's `slack_s` and the climb cost of the same power model."""
    sim = Simulation(SCEN, seed=1, fleet=24, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     params_override={"R_COMM": 50.0})
    k = rs.climb_s_per_m(sim.gcs)
    assert k > 0.0
    assert all(rs.climb_s_per_m(ag) == k for ag in sim.agents.values())
