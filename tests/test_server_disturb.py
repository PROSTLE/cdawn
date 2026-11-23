"""Brief B06 step 6 (11 §3): the console's disturbance controls added on 2026-11-20, in both modes. Packet loss: the
panel's `set_param loss` reaches the twin or the `uavsim` runner, is logged as one `disturbance`, and the value in force
comes back in the state's `params.loss`. The `uavsim` half runs on B05's fake fleet and is skipped without pymavlink."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from cdawn.server import app as server
from tests.test_server_panel import _controller


def _log(run_dir):
    return [json.loads(x) for x in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


# ---------------------------------------------------------------- twin

def test_twin_packet_loss_from_the_panel_is_logged_and_shown_in_force(tmp_path):
    c = _controller(tmp_path)
    assert c.state_payload(0)["params"]["loss"] == 0.0
    assert c.command({"cmd": "set_param", "name": "loss", "value": 0.3}) == {"value": 0.3}
    assert c.sim.net.loss == 0.3 and c.state_payload(0)["params"]["loss"] == 0.3
    c.sim.finish()
    dist = [e for e in _log(c.sim.run_dir) if e.get("ev") == "disturbance"]
    assert len(dist) == 1 and dist[0]["kind"] == "param" and dist[0]["name"] == "loss" and dist[0]["value"] == 0.3


def test_packet_loss_slider_sits_with_the_bit_error_controls():
    html = (server.WEB / "index.html").read_text(encoding="utf-8")
    params = html[html.index("<h2>Parameters</h2>"):html.index("</section>", html.index("<h2>Parameters</h2>"))]
    assert 'id="n-ber"' in params and 'id="s-loss"' in params
    assert params.index('id="n-ber"') < params.index('id="s-loss"')
    assert 'min="0" max="100"' in params[params.index('id="s-loss"') - 40:params.index('id="s-loss"') + 80]


# ---------------------------------------------------------------- uavsim, B05's fake fleet

@pytest.fixture(scope="module")
def flight(tmp_path_factory):
    pytest.importorskip("pymavlink")
    from cdawn.backends.uavsim.inject import Injector
    from cdawn.server import uavsim_source as U
    from tests.test_uavsim_conveyor_hook import _runner
    d = tmp_path_factory.mktemp("disturb")
    p = d / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    r, m, _ = _runner(str(p), d)
    r.connect()
    r.injector = Injector(r, [], t0=r.t_start)
    port = r.injector.serve(0)
    while r.t < r.t_start + 120.0:
        r.step()
    uc = U.UavsimController(d / "run", port, start_thread=False)
    yield SimpleNamespace(r=r, m=m, port=port, uc=uc, run=d / "run")
    r.injector.close()


def _step_for(r, s):
    t0 = r.t
    while r.t < t0 + s:
        r.step()


def test_uavsim_packet_loss_from_the_panel_reaches_the_runner(flight):
    r, uc = flight.r, flight.uc
    uc.poll()
    assert uc.state_payload(0)["params"]["loss"] == 0.0
    res = uc.command({"cmd": "set_param", "name": "loss", "value": 0.2})
    assert res.get("ok") and res.get("queued")
    _step_for(r, 3.0)
    uc.poll()
    assert r.net.loss == pytest.approx(0.2)
    dist = [e for e in _log(flight.run) if e.get("ev") == "disturbance" and e.get("kind") == "param"]
    assert len(dist) == 1 and dist[0]["name"] == "loss" and dist[0]["value"] == pytest.approx(0.2)
    assert uc.state_payload(0)["params"]["loss"] == pytest.approx(0.2)
    assert any("Packet loss" in x["text"] or "loss" in x["text"] for x in uc.state_payload(0)["log"])
    uc.command({"cmd": "set_param", "name": "loss", "value": 0.0})
    _step_for(r, 3.0)
    uc.poll()
    assert r.net.loss == 0.0 and uc.state_payload(0)["params"]["loss"] == 0.0


def test_uavsim_gcs_outage_from_the_panel_reaches_the_runner(flight):
    r, uc = flight.r, flight.uc
    uc.poll()
    assert "gcs_outage" in uc.init_payload()["commands"]                  # the button is no longer twin-only
    assert uc.state_payload(0)["gcs_up"] is True
    res = uc.command({"cmd": "gcs_outage", "on": True})
    assert res.get("ok") and res.get("queued")
    _step_for(r, 3.0)
    uc.poll()
    assert r.gcs_up is False and uc.state_payload(0)["gcs_up"] is False
    kinds = [e["kind"] for e in _log(flight.run) if e.get("ev") == "disturbance"]
    assert kinds.count("gcs_outage") == 1
    uc.command({"cmd": "gcs_outage", "on": False})
    _step_for(r, 3.0)
    uc.poll()
    assert r.gcs_up is True and uc.state_payload(0)["gcs_up"] is True
    kinds = [e["kind"] for e in _log(flight.run) if e.get("ev") == "disturbance"]
    assert kinds.count("gcs_restored") == 1
    texts = [x["text"].lower() for x in uc.state_payload(0)["log"]]   # 07 D219: "GCS outage" in words
    assert any("gcs outage" in x for x in texts) and any("gcs restored" in x for x in texts)


# ---------------------------------------------------------------- the bit-error slider (07 D176 removed it; QA Q33)

def test_bit_error_slider_bounds_come_from_the_scenario_and_sit_with_the_number_box(tmp_path):
    c = _controller(tmp_path)
    lo, hi, k = c.init_payload()["ber_slider"]
    assert c.sim.sc.get("console.ber_slider") == [lo, hi, k] and 0 < lo < hi <= 1 and k >= 1
    html = (server.WEB / "index.html").read_text(encoding="utf-8")
    params = html[html.index("<h2>Parameters</h2>"):html.index('id="s-loss"')]
    assert params.index('id="n-ber"') < params.index('id="s-ber"') < params.index('id="ber-presets"')
    js = (server.WEB / "app.js").read_text(encoding="utf-8")
    assert "'s-ber': 'set_param'" in js and "1e-6" not in js            # bounds are read, not typed in web/


# ---------------------------------------------------------------- the banner after a T_MAX drop (07 D188)

def test_recovery_payload_carries_the_line_called_home_by_a_t_max_drop(tmp_path):
    """The user's run of 2026-11-20: T_MAX_BATTERY to 8 min and a switch-off in the same second. metrics.py gives the
    loss 0 s because the line in force had no slot left; the payload carries that line so the banner can say so."""
    c = _controller(tmp_path)
    s = c.sim
    while s.t < 190.0:
        s.step()
    c.command({"cmd": "set_param", "name": "t_max_battery_min", "value": 8})
    pad = next(n for n, v in s.vehicles.items() if v.on_ground and v.status == "ok")
    c.command({"cmd": "fail_uav", "name": pad})
    for _ in range(20):
        s.step()
    c._ingest()
    sl = c.slow_payload()
    loss = next(x for x in sl["losses"] if x["drone"] == pad)
    assert sl["line_slots"][0][1] > 0 and sl["line_slots"][0][0] == 0.0
    called_home = [t for t, n in sl["line_slots"] if n == 0]
    assert called_home and abs(called_home[0] - loss["t"]) < 2.0
    js = (server.WEB / "app.js").read_text(encoding="utf-8")
    assert "line called home" in js and "sl.line_slots" in js


def test_selected_aircraft_card_offers_only_what_works_in_both_simulators():
    """07 D189: Battery drain and Return to service are off the panel (the runner takes neither, and a drain early in a
    sortie ran the drone flat in the twin, `eval_results/b06_20261120/battery_drain_fresh/`); the twin's commands stay
    for scripts."""
    html = (server.WEB / "index.html").read_text(encoding="utf-8")
    assert 'id="sel-fail"' in html and 'id="sel-radio"' in html
    assert 'id="sel-batt"' not in html and 'id="sel-restore"' not in html
    js = (server.WEB / "app.js").read_text(encoding="utf-8")
    assert "sel-batt" not in js and "sel-restore" not in js
