"""07 D266: a bridge, a refill or a rejoin is launched only on a route whose straight legs at its cruise layer (pad to the
join point; for a bridge also the leave point to its pad) stay inside the organisers' geofence. Before, the planner
checked those legs against traffic only; one that cut the apron's side was slid along the edge by the safety layer, off
the checked route, and met a line drone coming home on the same layer (twin, fail2 R_COMM 100 seed 1 on the climb-out
fix: 18.38 m at R_SAFE 20, that drone 4.43 m outside the apron).

The traffic check is switched off here (every span clear), so each planner returns its first candidate in time order:
the test is about the geometry the planner accepts, not about traffic. On 35b0e74's bridge.py this fails: refills from
the back rows to slots north or south of the apron cut its side."""
from __future__ import annotations

import pytest

from cdawn.autonomy import bridge as br
from cdawn.autonomy import geofence
from cdawn.twin.sim import Simulation

SCEN = "uavsim_forest_1000"


@pytest.fixture(scope="module")
def sched():
    sim = Simulation(SCEN, seed=1, fleet=24, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     params_override={"R_COMM": 100.0})
    for _ in range(3):
        sim.step()
    return sim.gcs.residual._sched


def _inside(f, a, b) -> bool:
    """As `land_out.reachable` (07 D263): the margin inside when the leg starts that far inside, else just inside."""
    return f.segment_inside(a, b, f.margin if f.contains(a[0], a[1], f.margin) else 0.0)


def _legs(r):
    out = [(r.pad, r.join_xy)]
    if not r.rejoin and r.t_leave < float("inf"):
        out.append((r.leave_xy, r.spot or r.pad))
    return out


def _plans(s, monkeypatch):
    monkeypatch.setattr(br._Check, "clear_span", lambda self, r, t1, t2: True)
    monkeypatch.setattr(br._Check, "hits", lambda self, p, k, col=None: False)
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    own = s.roster.owner
    got = []
    for t_order in (900.0, 1200.0):
        e0 = s.clock.last_step(t_order)
        for e in range(max(1, e0 - 2 * s.ch.n_slots), e0 + 1):
            if not s.launches_on(e):
                continue
            for x in spares:
                r = br.plan_refill(s, e, x, t_order, own, (), spares=spares, gone_from=t_order,
                                   min_cover_s=s.ch.period_s)
                if r is not None:
                    got.append(("refill", e, x, r))
                r = br.plan(s, e, x, t_order, own, (), spares=spares)
                if r is not None:
                    got.append(("bridge", e, x, r))
    return got


def test_bridges_and_refills_fly_inside_the_geofence(sched, monkeypatch):
    s = sched
    f = geofence.of_schedule(s)
    assert f is not None
    got = _plans(s, monkeypatch)
    assert sum(k == "refill" for k, *_ in got) >= 10 and sum(k == "bridge" for k, *_ in got) >= 1
    bad = [(k, e, x, a, b) for k, e, x, r in got for a, b in _legs(r) if not _inside(f, a, b)]
    assert not bad, bad[:5]


def test_a_leg_across_the_apron_side_is_refused(sched):
    f = geofence.of_schedule(sched)
    back_north = max((p for p in sched.pads.values()), key=lambda p: (p[1], -p[0]))
    assert not br.leg_inside(sched, back_north, (back_north[0] + 15.0, back_north[1] + 30.0))   # across the side
    assert br.leg_inside(sched, back_north, (f.main[0] + 10.0, back_north[1]))                  # straight to the corridor
