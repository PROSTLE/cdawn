"""Brief B06 step 6 (11 §3): the panel's packet loss on the `uavsim` runner, through `inject.py`, against the fake fleet
of `test_uavsim_conveyor_hook.py`. `set_param loss` sets the share of attempts lost on every link, logs the twin's
`disturbance` (`param`, `loss`) and is carried in the runner's `topology.params`. Skipped where pymavlink is not
installed."""

from __future__ import annotations

import pytest

pytest.importorskip("pymavlink")

from cdawn.backends.uavsim.inject import Injector  # noqa: E402

from tests.test_uavsim_conveyor_hook import _runner, b08_params  # noqa: E402,F401


def _disturbances(r, kind=None):
    return [e for e in r.rec.events if e.get("ev") == "disturbance" and (kind is None or e["kind"] == kind)]


@pytest.fixture
def short(b08_params, tmp_path):
    r, m, copters = _runner(b08_params, tmp_path)
    r.connect()
    r.injector = Injector(r, [], t0=r.t_start)
    return r, m, copters


def _attempts(r):
    return sum(s.attempts for s in r.net.stats.values()), sum(s.delivered for s in r.net.stats.values())


def test_packet_loss_is_applied_by_the_runner_and_logged(short):
    r, _, _ = short
    while r.t < r.t_start + 20.0:
        r.step()
    assert r.net.loss == 0.0
    r.injector.submit({"cmd": "set_param", "name": "loss", "value": 0.25})
    r.step()
    assert r.net.loss == pytest.approx(0.25)
    d = _disturbances(r, "param")
    assert len(d) == 1 and d[0]["name"] == "loss" and d[0]["value"] == pytest.approx(0.25)
    assert d[0]["mission_t"] == pytest.approx(d[0]["t"] - r.t_start, abs=1e-3)
    topo = [e for e in r.rec.events if e.get("ev") == "topology"]
    while not topo or topo[-1]["t"] <= d[0]["t"]:
        r.step()
        topo = [e for e in r.rec.events if e.get("ev") == "topology"]
    assert topo[-1]["params"]["loss"] == pytest.approx(0.25)       # the value in force, for the console


def test_total_packet_loss_stops_every_delivery_on_the_next_tick(short):
    r, _, _ = short
    while r.t < r.t_start + 20.0:
        r.step()
    r.injector.submit({"cmd": "set_param", "name": "loss", "value": 1.0})
    r.step()
    a0, d0 = _attempts(r)
    for _ in range(10):
        r.step()
    a1, d1 = _attempts(r)
    assert a1 > a0 and d1 == d0                                     # attempts made, none got through
    r.injector.submit({"cmd": "set_param", "name": "loss", "value": 0.0})
    r.step()
    assert r.net.loss == 0.0
    assert [e["value"] for e in _disturbances(r, "param")] == [1.0, 0.0]


def test_packet_loss_is_clamped_to_a_share(short):
    r, _, _ = short
    r.step()
    r.injector.submit({"cmd": "set_param", "name": "loss", "value": 3.0})
    r.step()
    assert r.net.loss == 1.0 and _disturbances(r, "param")[0]["value"] == 1.0


# ---------------------------------------------------------------- GCS outage (the twin's `gcs_outage {on}`)

def test_gcs_outage_silences_the_gcs_node_and_is_logged(short):
    r, _, _ = short
    while r.t < r.t_start + 30.0:
        r.step()
    into, gcs_steps = [], []
    orig_on, orig_step = r.gcs.on_packet, r.gcs.step
    r.gcs.on_packet = lambda pkt, t: (into.append(t), orig_on(pkt, t))[1]
    r.gcs.step = lambda t: (gcs_steps.append(t), orig_step(t))[1]
    hops_from_gcs = []
    orig_hop = r.net._hop
    def hop(pkt, a, b):
        if "GCS" in (a, b):
            hops_from_gcs.append((a, b))
        return orig_hop(pkt, a, b)
    r.net._hop = hop
    r.injector.submit({"cmd": "gcs_outage", "on": True})
    r.step()
    assert r.gcs_up is False
    d = _disturbances(r, "gcs_outage")
    assert len(d) == 1 and d[0]["mission_t"] == pytest.approx(d[0]["t"] - r.t_start, abs=1e-3)
    t_on = d[0]["t"]
    into.clear(); gcs_steps.clear(); hops_from_gcs.clear()
    while r.t < t_on + 20.0:
        r.step()
    assert into == [] and gcs_steps == [] and hops_from_gcs == []      # no packet in or out, the GCS waits
    assert not any(e for e in r.net.edges if "GCS" in e)                 # the GCS node has no link
    assert all(not r.net.connected(n) for n in r.agents)
    topo = [e for e in r.rec.events if e.get("ev") == "topology" and e["t"] > t_on]
    assert topo and all(e["gcs_up"] is False and e["connected"] == [] for e in topo)
    r.injector.submit({"cmd": "gcs_outage", "on": False})
    r.step()
    assert r.gcs_up is True and [e["kind"] for e in _disturbances(r) if e["kind"].startswith("gcs")] == [
        "gcs_outage", "gcs_restored"]
    t_off = _disturbances(r, "gcs_restored")[0]["t"]
    while r.t < t_off + 10.0:
        r.step()
    assert gcs_steps and into                                             # it plans and hears again
    topo = [e for e in r.rec.events if e.get("ev") == "topology" and e["t"] > t_off]
    assert topo and topo[-1]["gcs_up"] is True
