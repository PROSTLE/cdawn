"""07 D198, inside out: a spare not yet launched on a bridge over a slot outboard of a newer lost drone's slot is moved
to the newer one. Twin, B05 Flight 1's case: the spare was ordered at 278.8 s over missed entry 9 (launch 766 s); entry 17,
switched off inboard of it, then had no bridge, and the bridge over entry 9 sat cut off behind it. The agent takes a
replacing order only on its pad before the old launch; the GCS keeps the old route in its checks until the spare's
telemetry shows which it holds, and restores it if the spare flies it."""
from __future__ import annotations

from dataclasses import replace

import pytest

from cdawn.autonomy import bridge as br
from cdawn.twin.sim import Simulation


@pytest.fixture(scope="module")
def sim():
    s = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   fleet=20, params_override={"R_COMM": 50.0}, use_tuned=False)
    while s.t < 120.0:
        s.step()
    return s


def _spare(sim):
    sch = sim.gcs.turns.s
    x = next(x for x in sch.fleet_sysids if x not in sch.roster.sysids)
    return x, next(a for a in sim.agents.values() if a.sysid == x)


def _route(entry, sysid, pad, t0):
    return br.Route(entry=entry, sysid=sysid, pad=pad, t0=t0, t_top=t0 + 35.0, z=70.0, t_go=t0 + 35.0, t_join=t0 + 60.0,
                    t_leave=t0 + 300.0, join_xy=(0.0, 0.0), leave_xy=(0.0, 0.0), home_s=40.0, t_desc=t0 + 350.0,
                    descent_s=20.0, land_hold_s=49.0)


def test_the_agent_takes_a_replacing_order_only_on_its_pad_before_the_old_launch(sim):
    t = sim.t
    x, a = _spare(sim)
    assert a.state == "PAD_READY" and a.conv_bridge is None
    pad = (float(a.home[0]), float(a.home[1]))
    r9, r17 = _route(9, x, pad, t + 600.0), _route(17, x, pad, t + 620.0)
    try:
        a._on_bridge(r9, t)
        assert a.conv_bridge is r9
        a._on_bridge(r17, t)
        assert a.conv_bridge is r17, "an order over another hole did not replace the one held on the pad"
        assert any(e.get("ev") == "bridge_replaced_taken" and e.get("entry") == 9 and e.get("by") == 17 for e in a.events)
        n = len(a.events)
        a._on_bridge(r17, t)                             # the same order repeated in every plan: nothing changes
        assert a.conv_bridge is r17 and len(a.events) == n
        a._on_bridge(replace(r9, t0=t + 900.0), r17.t0 - a.cfg.response_delay + 0.1)
        assert a.conv_bridge is r17, "an order replaced the bridge at its launch"
    finally:
        a.conv_bridge = None


def test_the_gcs_restores_the_old_bridge_if_the_spare_flies_it_and_forgets_it_once_dropped(sim):
    g, t = sim.gcs, sim.t
    x, a = _spare(sim)
    f = next(f for f in g.fleet.values() if f.sysid == x)
    pad = (float(a.home[0]), float(a.home[1]))
    old, new = _route(9, x, pad, t + 600.0), _route(17, x, pad, t + 620.0)
    tel0, bridges0, busy0, rep0, ev0 = f.tel, dict(g.bridges), dict(g._bridge_busy), dict(g._replaced), len(g.events)
    try:
        # the spare's telemetry, sent after the swap, shows the new order: the old route is forgotten
        g.bridges.clear(); g.bridges[17] = new; g._replaced.clear(); g._replaced[x] = (old, t - 1.0)
        f.tel = dict(tel0, conv_bridge=17, t=t)
        g._conveyor_bridges(t)
        assert x not in g._replaced and g.bridges.get(17) is new
        # it is airborne on the old order (the new one never reached it): the old one stands, the new one is void
        g.bridges.clear(); g.bridges[17] = new; g._replaced.clear(); g._replaced[x] = (old, t - 1.0)
        f.tel = dict(tel0, conv_bridge=9, on_ground=False, state="TAKEOFF", t=t)
        g._conveyor_bridges(t)
        assert x not in g._replaced and g.bridges.get(9) is old and 17 not in g.bridges
        assert any(e.get("ev") == "bridge_replace_failed" for e in g.events[ev0:])
    finally:
        f.tel = tel0
        g.bridges.clear(); g.bridges.update(bridges0)
        g._bridge_busy.clear(); g._bridge_busy.update(busy0)
        g._replaced.clear(); g._replaced.update(rep0)
