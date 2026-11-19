"""Console server: the WebSocket must deliver init/state/slow, accept commands, and gate truth (06 B4)."""

import json

from fastapi.testclient import TestClient

from cdawn.server import app as server


def test_websocket_init_state_commands_and_truth_gate(tmp_path):
    server.CTRL = server.Controller.__new__(server.Controller)
    c = server.CTRL
    import threading
    c.lock = threading.RLock()
    c.speed, c.paused, c.judge_view, c.sim, c.metrics = 4.0, True, False, None, None
    c.log, c.seq, c._ei, c._ji, c.metric_cache, c.sitrep_cache, c.t_metrics = [], 0, 0, 0, {}, {}, -1e9
    c.cfg = {"scenario": "uavsim_forest_500", "seed": 5, "fleet": 4, "params": {}, "log_dir": str(tmp_path),
             "policy_mode": "frontier"}                     # four drones: too few for the conveyor line
    c.reset(c.cfg)
    for _ in range(50):
        c.sim.step()
    c._ingest()
    client = TestClient(server.app)
    assert client.get("/").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/vendor/three/three.module.js").status_code == 200
    with client.websocket_connect("/ws") as ws:
        init = json.loads(ws.receive_text())
        assert init["type"] == "init" and init["trees"]["n"] == 726 and len(init["fleet"]) == 4
        kinds = set()
        for _ in range(4):
            m = json.loads(ws.receive_text())
            kinds.add(m["type"])
            if m["type"] == "state":
                assert "truth" not in m                      # B4.5: no truth without judge view
        assert {"state", "slow"} <= kinds
        ws.send_text(json.dumps({"cmd": "set_param", "name": "r_comm", "value": 500}))
        for _ in range(10):
            m = json.loads(ws.receive_text())
            if m["type"] == "ack":
                assert m["value"] == 100.0                  # clamped to the S21 ceiling
                break
        else:
            raise AssertionError("no ack")
