"""07 D250: the console marks an emergency covered (a green tick on the map, a log line) at the first time a drone's RGB
footprint is over it: in the twin from the judge's own record, in uavsim mode from the logged poses with the same
footprint geometry (`twin.sensors.rgb_footprint_over`). An emergency carries no marker, so it is never "reported"."""

from __future__ import annotations

import json
import math

import pytest

from cdawn.config import load_scenario
from cdawn.server import uavsim_source as U
from tests.test_server_panel import _controller


def test_twin_state_and_log_say_when_and_by_whom(tmp_path):
    c = _controller(tmp_path)
    s = c.sim
    while not [n for n, v in s.vehicles.items() if not v.on_ground and v.pos[2] - s.world.ground_z(*v.pos[:2]) > 10]:
        s.step()
    n, v = next((n, v) for n, v in s.vehicles.items() if not v.on_ground and v.pos[2] - s.world.ground_z(*v.pos[:2]) > 10)
    x, y = float(v.pos[0]), float(v.pos[1])
    assert c.command({"cmd": "emergency", "x": x, "y": y}) == {"ok": True}
    assert "covered_t" not in c.state_payload(0)["emergencies"][0]
    for _ in range(20):
        s.step()
    c._ingest()
    e = c.state_payload(0)["emergencies"][0]
    assert e["covered_t"] >= e["t"] and e["covered_by"] in s.vehicles
    line = [x_ for x_ in c.log if x_["text"].startswith(f"Emergency at ({x:.0f}, {y:.0f}) covered")]
    assert len(line) == 1 and line[0]["cat"] == "detection" and e["covered_by"] in line[0]["text"]


def _run(tmp_path, ground_z):
    """A runner log written by hand: drone `a` flies east at 20 m over (0, 0); the emergency is marked at 50 s."""
    run = tmp_path / "run"
    run.mkdir()
    ev = [{"ev": "provenance", "backend": "uavsim", "scenario": "uavsim_forest_500", "seed": 1, "fleet": 1,
           "params": {"R_SAFE": 20.0, "R_COMM": 100.0, "T_MAX_BATTERY_s": 1200.0}, "feasibility": None},
          {"t": 1.0, "ev": "drone_ready", "drone": "a", "pos": [-356.0, -15.0, ground_z], "pad": [-356.0, -15.0, ground_z]},
          {"t": 50.0, "ev": "disturbance", "kind": "emergency", "x": 0.0, "y": 0.0}]
    for k in range(0, 40):
        t = 40.0 + k
        ev.append({"t": t, "ev": "state", "drones": {"a": {"pos": [-60.0 + 5.0 * k, 0.0, ground_z + 20.0], "phase": "AIR",
                                                          "state": "WORKING", "batt": 0.8}}})
    (run / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ev), encoding="utf-8")
    return run


def test_uavsim_mode_marks_coverage_from_the_logged_poses(tmp_path):
    sc = load_scenario("uavsim_forest_500")
    from cdawn.config.geometry import CameraModel
    cam = CameraModel.from_fov(int(sc.get("sensors.rgb.width_px")), int(sc.get("sensors.rgb.height_px")),
                               sc.num("sensors.rgb.hfov_rad"))
    half_l = cam.footprint_m(20.0)[1] / 2
    uc = U.UavsimController(_run(tmp_path, sc.num("uavsim.ground_z_m")), 1, start_thread=False)
    uc.init_payload()
    e = uc.state_payload(0)["emergencies"][0]
    assert (e["x"], e["y"]) == (0.0, 0.0)                     # the twin's shape: the map reads x and y
    # first logged pose at or after the mark with (0, 0) inside the footprint: x >= -half_l, 5 m a second from -60 m
    k = max(10, math.ceil((60.0 - half_l) / 5.0))
    assert e["covered_by"] == "a" and e["covered_t"] == pytest.approx(uc.mission_t(40.0 + k))
    assert any(x["text"].startswith("Emergency at (0, 0) covered: a's camera") for x in uc.log)
