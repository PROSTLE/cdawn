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
