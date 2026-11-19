"""07 D175: a bridge in flight when T_MAX_BATTERY drops (`bridge.recall`). Its route was checked against the old
schedule only; the drop re-plans the line's landings. Recalled, it is dropped if not launched, keeps a descent under
way, and otherwise goes home at the cruise layer and lands in a gap the new schedule leaves on the apron, or, when there
is none, on a free open-ground spot (07 D142's), clear of every scheduled drone and of the given-up drones' routes by
R_SAFE + buffer at every sample, inside the new battery limit. The case is the combined uavsim flight's twin dry run
with the drop moved to 900 s (fleet 20, R_COMM 50, the spare bridging entry 14 from 766 s), where no pad descent
was clear and the spare took one anyway."""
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
MAN = parse_manifest(make_manifest(SC, WD, 20), "<test>")
S = cv.schedule_from_scenario(SC, MAN, 50.0, EP.r_safe_m, EP.t_max_battery_s, None)
DT = 0.25


def _bridge():
    on = [(abs(S.slot_q(470.0, e) - 2.5), e) for e in range(1, 80) if S.slot_q(470.0, e) is not None]
    e = min(on)[1]
    spares = [x for x in S.fleet_sysids if x not in S.roster.sysids]
    r = br.plan(S, e, spares[0], 480.0, S.roster.owner, spares=spares)
    assert r is not None
    return r


R = _bridge()


def _drop(t_c: float, t_max_s: float = 900.0):
    u = S.with_tmax(t_c, t_max_s)
    return u, u.changes[-1][3]


def _assert_clear(u, r, t_c: float, gone: dict):
    """Every sample of r from t_c: one separation from every drone the new schedule flies (columns on the apron, as
    `test_bridge`) and from every given-up drone's route; none of r's samples tested for the lost drone's own turn."""
    owner = u.roster.owner
    m = u.inp.min_sep_m
    lost_pad = u.pads[owner(r.entry)]
    spares = [x for x in u.fleet_sysids if x not in u.roster.sysids]
    entries = [j for j in range(1, r.entry + 3 * u.ch.n_slots + 4) if u.launches_on(j) and j not in gone]
    t = math.ceil(t_c / DT) * DT
    while t <= r.t_land:
        b = br.band(u, r, t)
        p = None if b is not None else br.route_pos(u, r, t, lost_pad)
        if b is None and (p is None or p[2] <= 1.0):
            t += DT
            continue
        for j in entries:
            late = u.takeoff_at(j) >= t_c + u.t_eff - 1e-9
            pads = [u.pads[owner(j)]] + ([u.pads[x] for x in spares if x != r.sysid] if late else [])
            for pad in pads:
                sp = u.where(t, j, pad)
                t_to, ds = u.takeoff_at(j), u.descent_start(j)
                if t < t_to:
                    continue
                if t_to <= t <= t_to + u.inp.arm_to_air_s + 3.0 or ds <= t <= ds + u.landing_budget:
                    it = ("c", pad, max(u.inp.takeoff_handoff_m, sp.pos[2]))
                elif sp.phase == cv.PAD or sp.pos[2] <= 1.0:
                    continue
                else:
                    it = ("p", sp.pos)
                if b is not None:
                    d = (br._seg_dist(it[1], r.pad, b[1], 1.0) if it[0] == "p"
                         else br._col_dist(r.pad, (1.0, b[1]), it[1], (1.0, it[2])))
                else:
                    d = math.dist(p, it[1]) if it[0] == "p" else br._seg_dist(p, it[1], it[2], 1.0)
                assert d >= m - 1e-6, (j, pad, t, d)
        for g, q_r in gone.items():
            q = lo.route_pos(u, q_r, t) if t >= q_r.t0 else None
            if q is not None and q[2] > 1.0 and p is not None:
                assert math.dist(p, q) >= m - 1e-6, (g, t)
        t += DT


def test_an_order_not_yet_launched_is_dropped():
    u, _ = _drop(R.t0 - 5.0)
    assert br.recall(u, R, R.t0 - 5.0, u.roster.owner) == (None, True)


def test_a_descent_under_way_is_kept():
    t_c = R.t_desc + 2.0
    u, _ = _drop(t_c)
    assert br.recall(u, R, t_c, u.roster.owner) == (R, True)


@pytest.mark.parametrize("phase", ["out", "over"])
def test_it_leaves_now_and_lands_on_its_pad_in_a_clear_gap(phase):
    t_c = (R.t_top + R.t_join) / 2.0 if phase == "out" else R.t_join + 60.0
    u, J = _drop(t_c, 1020.0)
    r2, clear = br.recall(u, R, t_c, u.roster.owner)
    assert clear and r2 is not None and r2.spot is None
    assert r2.t_leave < R.t_leave                                 # it does not stay over the hole on the old plan
    assert r2.t_leave <= max(t_c + R.layer_s, R.t_join) + 1e-9
    assert r2.t_land - R.t0 <= u.inp.t_max_s - u.inp.landing_reserve_s + 1e-6     # inside the new limit
    gone = lo.plan(u, J, lambda k: u.pads.get(u.roster.owner(k)), t_c)
    _assert_clear(u, r2, t_c, gone)
    assert (r2, clear) == br.recall(u, R, t_c, u.roster.owner)    # the spare and the GCS compute the same route


def test_with_no_gap_on_the_apron_it_lands_on_a_free_open_ground_spot():
    t_c = 900.2
    u, J = _drop(t_c)
    owner = u.roster.owner
    r2, clear = br.recall(u, R, t_c, owner)
    assert clear and r2 is not None and r2.spot is not None       # before 07 D175's fallback: an unclear pad descent
    m = u.inp.min_sep_m
    gone = lo.plan(u, J, lambda k: u.pads.get(owner(k)), t_c)
    assert gone                                                   # the drop gives drones up: their spots are taken
    assert r2.spot in lo.candidate_spots(u) and lo._outside(u, r2.spot)
    assert all(math.dist(r2.spot, g.spot) >= m - 1e-6 for g in gone.values())
    assert r2.t_desc + r2.descent_s - R.t0 <= u.inp.t_max_s - u.inp.landing_reserve_s + 1e-6
    assert br.band(u, r2, r2.t_desc + 1.0) is None                # no apron column on open ground
    _assert_clear(u, r2, t_c, gone)
    # the agent flies it from its leave as 07 D142's landing (`land_out.Route`): the same positions
    out = lo.Route(r2.entry, r2.t_leave, r2.pad, 0.0, r2.leave_xy, r2.spot, r2.home_s, r2.z, r2.descent_s)
    t = r2.t_leave
    while t <= r2.t_desc + r2.descent_s:
        p, q = br.route_pos(u, r2, t), lo.route_pos(u, out, t)
        assert q is None or math.dist(p, q) < 1e-6, t
        t += DT
    assert (r2, clear) == br.recall(u, R, t_c, owner)
