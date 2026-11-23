"""Console panel, brief B06 (05 W7.1-W7.5): the default world, the per-row Switch off, the neutral feasibility line."""

import json
import threading

import pytest
from fastapi.testclient import TestClient

from cdawn.server import app as server


def _controller(tmp_path, **cfg):
    """A Controller without its background thread, so the test steps the twin itself."""
    c = server.Controller.__new__(server.Controller)
    c.lock = threading.RLock()
    c.speed, c.paused, c.judge_view, c.sim, c.metrics = 4.0, True, False, None, None
    c.log, c.seq, c._ei, c._ji, c.metric_cache, c.sitrep_cache, c.t_metrics = [], 0, 0, 0, {}, {}, -1e9
    # the panel's behaviour does not depend on the world: the 500 m regression scenario unless a test asks (the 1 km
    # default refuses its whole area for minutes before it picks the band, 07 D222)
    c.cfg = {"scenario": server.os.environ.get(server.SCENARIO_ENV, "uavsim_forest_500"), "seed": 3,
             "fleet": None, "params": {}, "log_dir": str(tmp_path), **cfg}
    c.reset(c.cfg)
    return c


def test_default_world_is_the_organisers_flying_the_conveyor(tmp_path, monkeypatch):
    monkeypatch.delenv(server.SCENARIO_ENV, raising=False)
    c = _controller(tmp_path, scenario=server.DEFAULT_SCENARIO)
    init = c.init_payload()
    # the scored world since 2026-11-24 (03 S68, S69, C13): their 1452 trees from ../upstream/uavsim at d7e9ca8 or later
    assert init["scenario"] == "uavsim_forest_1000" and init["trees"]["n"] == 1452
    assert init["policy_mode"] == "conveyor"
    assert init["backend"] == "twin" and init["commands"] is None and c.state_payload(0)["backend"] == "twin"
    f = init["feasibility"]
    assert len(init["fleet"]) == f["fleet_needed"] + c.sim.sc.num("console.spares")
    line = f["line"]
    assert line.startswith(f"fleet {len(init['fleet'])} at R_COMM ") and "INFEASIBLE" not in line.upper()


def test_feasibility_line_is_neutral():
    whole = server.feasibility_line({"mode": "conveyor", "fleet": 19, "fleet_needed": 18, "covered_fraction": 1.0,
                                     "full_area_reachable_simultaneously": True}, 100)
    assert whole == "fleet 19 at R_COMM 100 m: whole area held connected"
    part = server.feasibility_line({"mode": "conveyor", "fleet": 16, "fleet_needed": 19, "covered_fraction": 0.52,
                                    "full_area_reachable_simultaneously": False}, 50)
    assert part == ("fleet 16 at R_COMM 50 m: 52% of the area held connected, the rest searched by "
                    "store-and-forward; the line needs 19")
    front = server.feasibility_line({"fleet": 8, "full_area_reachable_simultaneously": False}, 50)
    assert "store-and-forward" in front and "infeasible" not in front.lower()


def test_too_small_fleet_is_refused_and_the_run_carries_on(tmp_path):
    c = _controller(tmp_path)
    before = c.sim
    res = c.command({"cmd": "reset", "fleet": 2})
    assert "error" in res and "cannot fly the conveyor" in res["error"] and c.sim is before


def test_one_switch_off_click_writes_one_disturbance(tmp_path):
    c = _controller(tmp_path)
    s = c.sim
    while s.t < 420.0:                                  # the line is airborne by then (any drone off its pad will do)
        s.step()
    c._ingest()
    up = [n for n, v in s.vehicles.items() if v.alive and not v.on_ground and v.status == "ok"]
    assert up
    server.CTRL = c
    client = TestClient(server.app)
    with client.websocket_connect("/ws") as ws:
        assert json.loads(ws.receive_text())["type"] == "init"
        for _ in range(2):                              # a double click: the second is refused, not logged twice
            ws.send_text(json.dumps({"cmd": "fail_uav", "name": up[0]}))
        acks = []
        while len(acks) < 2:
            m = json.loads(ws.receive_text())
            if m["type"] == "ack":
                acks.append(m)
    assert acks[0].get("ok") and "already switched off" in acks[1]["error"]
    s.finish()
    lines = [json.loads(x) for x in (s.run_dir / "events.jsonl").read_text().splitlines()]
    dist = [e for e in lines if e.get("ev") == "disturbance"]
    assert len(dist) == 1 and dist[0]["kind"] == "uav_failure" and dist[0]["drone"] == up[0]
    server.CTRL = None


@pytest.mark.parametrize("text", [">Switch off a UAV<", 'data-role="RLY"', 'data-role="SCT"', ">Switch off<"])   # 07 D217
def test_panel_says_switch_off(text):
    html = (server.WEB / "index.html").read_text(encoding="utf-8") + (server.WEB / "app.js").read_text(encoding="utf-8")
    assert text in html and "Fail UAV" not in html


def test_map_view_and_selected_fields(tmp_path):
    """07 D176/D177: the 3D | Map toggle and its module are served, and every drone in the twin's state carries the
    selected-aircraft card's `slot` and `sortie_s` (None when it has no slot or is on the ground)."""
    import threading
    from fastapi.testclient import TestClient
    server.CTRL = server.Controller.__new__(server.Controller)
    c = server.CTRL
    c.lock = threading.RLock()
    c.speed, c.paused, c.judge_view, c.sim, c.metrics = 4.0, True, False, None, None
    c.log, c.seq, c._ei, c._ji, c.metric_cache, c.sitrep_cache, c.t_metrics = [], 0, 0, 0, {}, {}, -1e9
    c.cfg = {"scenario": "uavsim_forest_500", "seed": 5, "fleet": 4, "params": {}, "log_dir": str(tmp_path),
             "policy_mode": "frontier"}
    c.reset(c.cfg)
    for _ in range(200):
        c.sim.step()
    client = TestClient(server.app)
    assert client.get("/static/scene/map2d.js").status_code == 200
    assert 'data-view="map"' in client.get("/").text
    drones = c.state_payload(0)["drones"]
    assert drones and all("slot" in d and "sortie_s" in d for d in drones)
    up = [d for d in drones if d["sortie_s"] is not None]
    assert all(0 <= d["sortie_s"] <= c.sim.t + 1e-6 for d in up)
    c.sim.close() if hasattr(c.sim, "close") else None
    server.CTRL = None
