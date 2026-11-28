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
    inp = s.inp
    m = inp.min_sep_m
    pad = s.pads[x]
    assert r.pad == pad and r.t0 >= t_off + 13.0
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
            late = s.takeoff_at(j) >= t_off + 13.0 + s.t_eff - 1e-9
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
