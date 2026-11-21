"""07 D195: a drone that missed its own conveyor turn (held on its pad through a radio blackout, 07 D149) flies that
entry late: out at the cruise layer, straight down onto its slot, then the entry's own schedule to its landing. The
route is clear of every other scheduled drone by R_SAFE + buffer at every sample (take-offs and landings as columns
over their pads), lands inside the battery limit, and from the descent onto the slot is `Schedule.where` itself."""
from __future__ import annotations

import math

import pytest

from cdawn.autonomy import bridge as br
from cdawn.autonomy import conveyor as cv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

from test_bridge import _sched, _spares, _traffic

EP = load_params()
DT = 0.25


def _on_slot(s, t: float, slot: float) -> int:
    on = [(abs(s.slot_q(t, e) - slot), e) for e in range(1, 80) if s.slot_q(t, e) is not None]
    return min(on)[1]


@pytest.mark.parametrize("r_comm,t_back,slot", [(50.0, 330.0, 4.0), (50.0, 330.0, 8.0), (100.0, 330.0, 6.0)])
def test_rejoin_is_clear_and_ends_on_the_entry_schedule(r_comm, t_back, slot):
    s = _sched(r_comm)
    e = _on_slot(s, t_back, slot)
    owner = s.roster.owner
    me = owner(e)
    spares = _spares(s)
    r = br.plan(s, e, me, t_back, owner, spares=spares)
    assert r is not None and r.rejoin
    assert r == br.plan(s, e, me, t_back, owner, spares=spares)                       # deterministic
    inp = s.inp
    m = inp.min_sep_m
    pad = s.pads[me]
    assert r.t0 >= t_back
    assert r.t_land - r.t0 <= inp.t_max_s - inp.landing_reserve_s + 1e-6                 # inside the battery limit
    assert r.t_desc == s.descent_start(e) and r.ready_s(s) == pytest.approx(s.ready_at(e))
    t_on = r.t_join + r.layer_s
    assert s.slot_q(t_on, e) is not None                                                 # down on its slot in time
    entries = [j for j in range(1, e + 3 * s.ch.n_slots + 4) if s.launches_on(j) and j != e]
    t = r.t0
    while t <= r.t_land:
        b = br.band(s, r, t)
        p = None if b is not None else br.route_pos(s, r, t)
        if t >= t_on:
            assert p is None or math.dist(p, s.where(t, e, pad).pos) < 1e-9             # the entry's own schedule
        for j in entries:
            late = s.takeoff_at(j) >= t_back + s.t_eff - 1e-9
            pads = [s.pads[owner(j)]] + ([s.pads[x] for x in spares if x != me] if late else [])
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


def test_a_spare_still_bridges_and_no_rejoin_once_the_slot_is_nearly_gone():
    s = _sched(50.0)
    e = _on_slot(s, 750.0, 4.0)
    r = br.plan(s, e, _spares(s)[0], 760.0, s.roster.owner, spares=_spares(s))
    assert r is not None and not r.rejoin                                                # another drone: a bridge
    late = s.clock.step_time(s.exit_step(e)) - 30.0
    assert br.plan(s, e, s.roster.owner(e), late, s.roster.owner) is None


def test_recall_keeps_a_rejoined_drone_on_the_new_schedule():
    s = _sched(50.0)
    e = _on_slot(s, 330.0, 6.0)
    r = br.plan(s, e, s.roster.owner(e), 330.0, s.roster.owner)
    t_c = r.t_join + r.layer_s + 20.0
    new = s.with_tmax(t_c, s.inp.t_max_s - 60.0)
    r2, clear = br.recall(new, r, t_c, s.roster.owner)
    assert clear and r2 is not None
    if r2.rejoin:
        assert r2.t_desc == new.descent_start(e)
    else:                                                                                # past its limit: a bridge home
        assert r2.t_leave >= t_c


def test_a_missed_entry_not_yet_on_station_is_reported():
    """B05 review of 07 D195: the drone reports a missed entry from the miss until its slot leaves the line, also
    before the slot is on station, so the GCS holds the older missed entries back until the innermost one is tried
    (twin, `eval_results/b05_blackout_20261121/`: entries 9 and 10 were refilled 2 s before entry 11 came on station,
    and sat cut off beyond it)."""
    from types import SimpleNamespace

    from cdawn.autonomy.agent import Agent
    s = _sched(50.0)
    e = 11
    t_before = s.clock.step_time(e) - 1.0                # missed, its slot not on station yet
    assert s.slot_q(t_before, e) is None
    ag = SimpleNamespace(conv=s, conv_missed=[(s.tag, e)])
    assert Agent._missed_open(ag, t_before) == [e]
    t_on = s.clock.step_time(e) + 1.0
    assert s.slot_q(t_on, e) is not None and Agent._missed_open(ag, t_on) == [e]
    t_gone = s.clock.step_time(s.exit_step(e)) + 1.0     # its slot has left the line: dropped
    assert Agent._missed_open(ag, t_gone) == [] and ag.conv_missed == []
