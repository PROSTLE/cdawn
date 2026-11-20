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
