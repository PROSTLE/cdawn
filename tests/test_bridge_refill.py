"""D259: a spare refills the slot of a drone switched off from the panel (07 D145), in the slot itself: out at a
cruise layer, down onto the slot, then the lost entry's own schedule (slot, exit, home leg) to a landing on the spare's
own pad in that entry's landing window. The route keeps one separation from every other scheduled drone at every
sample (take-offs and landings as columns over their pads), and from the lost entry's own schedule until the switched-off
drone leaves it (`gone_from`, its landing route's launch). A drone only judged lost by silence may still fly its slot,
so with no `gone_from` no refill exists."""
from __future__ import annotations

import math

import pytest

from cdawn.autonomy import bridge as br

from test_bridge import _sched, _spares, _traffic

DT = 0.25


def _on_slot(s, t: float, slot: float) -> int:
    on = [(abs(s.slot_q(t, e) - slot), e) for e in range(1, 80) if s.slot_q(t, e) is not None]
    return min(on)[1]


def _assert_clear_on_schedule(s, r, e: int, x: int, t_order: float, gone: float, spares) -> None:
    """Refill `r` of entry e by spare x: from its pad, inside the battery limit, in e's landing window, on e's own
    schedule from down on the slot, and one separation from every scheduled drone (from every pad it may fly from) at
    every sample, entry e itself only until `gone`."""
    owner = s.roster.owner
    inp = s.inp
    m = inp.min_sep_m
    pad = s.pads[x]
    assert r.pad == pad and r.t0 >= t_order
    assert r.t_land - r.t0 <= inp.t_max_s - inp.landing_reserve_s + 1e-6                 # inside the battery limit
    assert r.t_desc == s.descent_start(e)                                                # its entry's landing window
    t_on = r.t_join + r.layer_s
    assert s.slot_q(t_on, e) is not None                                                 # down on the slot in time
    entries = [j for j in range(1, e + 3 * s.ch.n_slots + 4) if s.launches_on(j)]
    t = r.t0
    while t <= r.t_land:
        b = br.band(s, r, t)
        p = None if b is not None else br.route_pos(s, r, t)
        if t >= t_on:
            assert p is None or math.dist(p, s.where(t, e, pad).pos) < 1e-9             # the entry's own schedule
        for j in entries:
            if j == e and t >= gone:
                continue                                 # the switched-off drone is on its own landing route now
            late = s.takeoff_at(j) >= t_order + s.t_eff - 1e-9
            pads = [s.pads[owner(j)]] + ([s.pads[y] for y in spares if y != x] if late else [])
            for q in pads:
                it = _traffic(s, t, j, q)
                if it is None:
                    continue
                if b is not None:
                    d = (br._seg_dist(it[1], pad, b[1], 1.0) if it[0] == "p"
                         else br._col_dist(pad, (1.0, b[1]), it[1], (1.0, it[2])))
                elif p is None or p[2] <= 1.0:
                    continue
                else:
                    d = math.dist(p, it[1]) if it[0] == "p" else br._seg_dist(p, it[1], it[2], 1.0)
                assert d >= m - 1e-6, (j, q, t, d)
        t += DT


@pytest.mark.parametrize("r_comm,t_off,slot", [(50.0, 700.0, 3.0), (50.0, 750.0, 1.0), (100.0, 600.0, 6.0)])
def test_refill_is_clear_and_flies_the_lost_entry_from_the_spares_pad(r_comm, t_off, slot):
    s = _sched(r_comm)
    e = _on_slot(s, t_off, slot)
    owner = s.roster.owner
    spares = _spares(s)
    x = spares[0]
    gone = t_off + 4.0                                   # the switched-off drone's landing route leaves the slot here
    r = br.plan_refill(s, e, x, t_off + 13.0, owner, spares=spares, gone_from=gone)
    assert r is not None and r.refill and r.rejoin and r.sysid == x
    assert r == br.plan_refill(s, e, x, t_off + 13.0, owner, spares=spares, gone_from=gone)     # deterministic
    _assert_clear_on_schedule(s, r, e, x, t_off + 13.0, gone, spares)


def test_no_refill_while_the_lost_drone_may_still_fly_its_slot():
    """Silence alone (07 D146): the drone may be alive with a dead radio on its own schedule, so the slot point is
    never free and no refill is planned; nor for the entry's own owner (that is a rejoin, 07 D195)."""
    s = _sched(50.0)
    e = _on_slot(s, 700.0, 3.0)
    owner = s.roster.owner
    spares = _spares(s)
    assert br.plan_refill(s, e, spares[0], 713.0, owner, spares=spares) is None
    assert br.plan_refill(s, e, owner(e), 713.0, owner, spares=spares, gone_from=704.0) is None
    late = s.clock.step_time(s.exit_step(e)) + 1.0                                       # its slot has left the line
    assert br.plan_refill(s, e, spares[0], late, owner, spares=spares, gone_from=704.0) is None


def test_refill_holds_its_slot_for_min_cover():
    """D259: the GCS asks for one step on the slot (`min_cover_s` = the period). A refill down on its slot for less than
    that never makes the line whole sooner (the hole rides out a step later anyway) and only takes a spare from outer
    search. Any route returned holds the slot that long; a slot that leaves the line too soon gets none."""
    s = _sched(50.0)
    owner = s.roster.owner
    spares = _spares(s)
    P = s.ch.period_s
    short = 0
    for t_off in (700.0, 760.0, 820.0):
        for slot in range(1, s.ch.n_slots + 1):
            e = _on_slot(s, t_off, float(slot))
            r0 = br.plan_refill(s, e, spares[0], t_off + 13.0, owner, spares=spares, gone_from=t_off + 4.0)
            rp = br.plan_refill(s, e, spares[0], t_off + 13.0, owner, spares=spares, gone_from=t_off + 4.0,
                                min_cover_s=P)
            if rp is not None:
                assert rp.t_leave - rp.t_join - 2.0 * rp.layer_s >= P - 1e-6
            if r0 is not None and r0.t_leave - r0.t_join - 2.0 * r0.layer_s < P:
                assert rp is None
                short += 1
    assert short > 0                                     # the scan reached a slot too near the line's end


def test_a_route_landing_near_the_ground_still_blocks_its_neighbours_pad():
    """D259: a planned route (bridge, rejoin, refill) on the apron is its whole column over its pad, as the schedule's
    own landers are, even once its planned height is under 1 m: the autopilot holds it near the ground after the planned
    descent. Twin, R_COMM 50 fail1 seed 26: a launch from the next pad was let through 6 m beside a refill still 1.2 m up."""
    s = _sched(50.0)
    owner = s.roster.owner
    spares = _spares(s)
    e = _on_slot(s, 700.0, 3.0)
    r = br.plan_refill(s, e, spares[0], 713.0, owner, spares=spares, gone_from=704.0)
    assert r is not None
    near = min(spares[1:], key=lambda y: math.dist(s.pads[y], r.pad))
    assert math.dist(s.pads[near], r.pad) < s.inp.min_sep_m
    low = [k for k in range(int(math.ceil(r.t_desc / br.CHECK_DT_S)), int(r.t_land / br.CHECK_DT_S) + 1)
           if br.band(s, r, k * br.CHECK_DT_S) is not None
           and (br.route_pos(s, r, k * br.CHECK_DT_S) or (0.0, 0.0, 0.0))[2] <= 1.0]
    assert low                                           # samples where the old check skipped the route
    chk = br._Check(s, e, near, r.t_desc, owner, (r,), (), gone_from=r.t0)     # the route alone, no spares (as
    # outer search checks, `residual.plan`) and entry e cut from the schedule: only the route itself can refuse
    for k in low:
        assert chk.hits(None, k, (0.0, 5.0))           # a take-off column from the next pad is refused


def test_a_refill_flies_out_at_the_search_layer_when_the_apron_has_no_gap_for_a_higher_climb():
    """D261: a refill may climb only to the search layer and fly out there onto its slot, as the line's entrants fly to
    the waiting point. Its take-off column then stays one separation under the drones flying home over the apron at the
    return layer; a climb to the return layer or above meets them, and with the landings and take-offs of the pads
    beside it no launch time was clear before the slot left the line (twin, Q3 with both losses at R_COMM 100: the gate
    link's refill ordered at 1511 s launched at 2184 s, after the line's end, and recovery stayed "never"). Here the
    gate slot at R_COMM 100 and a spare whose pad gets no refill on the higher layers. 07 D266: the case here was spare
    21 at 920 s until its leg to the slot (pad (-374, -3) -> (-304, -58)) was found to cut the apron's side outside the
    organisers' geofence; such a launch is refused now, so the case is spare 22 at 500 s, whose leg stays inside."""
    s = _sched(100.0)
    owner = s.roster.owner
    spares = _spares(s)
    t_off, x = 500.0, 22
    assert x in spares
    e = _on_slot(s, t_off, 1.0)
    gone = t_off + 4.0
    P = s.ch.period_s
    chk = br._Check(s, e, x, t_off + 13.0, owner, (), spares, 3.0, gone_from=gone)
    assert br._plan_rejoin(s, e, x, t_off + 13.0, chk, s.zs + 2.0 * s.inp.min_sep_m, 3.0, None, P) is None
    r = br.plan_refill(s, e, x, t_off + 13.0, owner, spares=spares, gone_from=gone, min_cover_s=P)
    assert r is not None and r.refill and r.z == pytest.approx(s.zs) and r.layer_s == 0.0
    assert br.leg_inside(s, r.pad, r.join_xy)
    assert r.t_join + P <= s.clock.step_time(s.exit_step(e))                             # on its slot a step at least
    _assert_clear_on_schedule(s, r, e, x, t_off + 13.0, gone, spares)
    # never a later launch than before, and the same route where the launch is the same: the search layer is tried last
    for t_o, sl in ((700.0, 3.0), (920.0, 2.0), (500.0, 1.0)):
        e2 = _on_slot(s, t_o, sl)
        for y in spares[:3]:
            chk = br._Check(s, e2, y, t_o + 13.0, owner, (), spares, 3.0, gone_from=t_o + 4.0)
            hi = br._plan_rejoin(s, e2, y, t_o + 13.0, chk, s.zs + 2.0 * s.inp.min_sep_m, 3.0, None, P)
            new = br.plan_refill(s, e2, y, t_o + 13.0, owner, spares=spares, gone_from=t_o + 4.0, min_cover_s=P)
            assert hi is None or (new is not None and new.t0 <= hi.t0)
            if hi is not None and new.t0 == hi.t0:
                assert new == br._with(hi, refill=True)
