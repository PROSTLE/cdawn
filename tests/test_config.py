"""Gate 1 config checks (06 B1.1–B1.3) and manifest fair-play guard."""

import math
from pathlib import Path

import pytest
import yaml

from cdawn.config import CameraModel, ConfigError, LiveParams, load_params, load_scenario, parse_manifest
from cdawn.config.loader import SCENARIOS_DIR


def test_both_presets_load():
    assert load_scenario("forest_1km").name == "forest_1km"
    sc = load_scenario("uavsim_forest_500")
    assert sc.get("world.extent_enu") == [-250, 250, -250, 250]      # S1, via extends + override
    assert sc.get("vehicle.v_max_mps") == 10.0                        # inherited


def test_missing_key_names_key_and_file(tmp_path: Path):
    data = yaml.safe_load((SCENARIOS_DIR / "forest_1km.yaml").read_text(encoding="utf-8"))
    del data["comms"]["report_deadline_s"]
    p = tmp_path / "broken.yaml"
    p.write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(ConfigError) as e:
        load_scenario(p)
    assert "comms.report_deadline_s" in str(e.value) and "broken.yaml" in str(e.value)


def test_non_number_is_rejected(tmp_path: Path):
    data = yaml.safe_load((SCENARIOS_DIR / "forest_1km.yaml").read_text(encoding="utf-8"))
    data["vehicle"]["v_max_mps"] = "fast"
    p = tmp_path / "bad.yaml"
    p.write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(ConfigError):
        load_scenario(p).num("vehicle.v_max_mps")


def test_intrinsics_and_footprint_check_values():
    cam = CameraModel.from_fov(640, 480, 2.0)                      # S8; numbers live only in this test
    assert abs(cam.fx - 205.5) / 205.5 < 0.01                      # B1.2
    w, _ = cam.footprint_m(20.0)
    assert abs(w / 20.0 - 3.115) / 3.115 < 0.01                     # B1.3 (manual: 20 m -> 62 m)
    assert abs(cam.object_px(3.0, 20.0) - 31) < 1                    # S15 table: 31 px at 20 m


def test_params_file_and_live_clamp(tmp_path: Path):
    p = tmp_path / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 50\nT_MAX_BATTERY: 20\n", encoding="utf-8")
    ep = load_params(p)
    assert (ep.r_safe_m, ep.r_comm_m, ep.t_max_battery_s) == (20, 50, 1200)
    live = LiveParams.from_eval(ep, r_comm_ceiling_m=100.0)
    assert live.set("r_comm_m", 500) == 100.0                       # C2: never above the S21 ceiling
    assert live.set("ber", 3.0) == 1.0


def test_params_missing_key(tmp_path: Path):
    p = tmp_path / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 50\n", encoding="utf-8")
    with pytest.raises(ConfigError) as e:
        load_params(p)
    assert "T_MAX_BATTERY" in str(e.value)


def _manifest():
    return {"world": {"name": "rescue", "origin": {"latitude_deg": 0, "longitude_deg": 0, "elevation_m": 0}},
            "roi": {"mission_extent_enu": [-1, 1, -1, 1]}, "gcs": {"pose_enu": [-2, 0, 0, 0, 0, 0], "pads": 24},
            "targets": {"roi_count": 10, "marker": {"dictionary": "4x4_50", "size_m": 3.0, "ids": list(range(10))}},
            "vehicles": [{"name": "a", "sysid": 1, "spawn": {"enu": [0, 0, 0, 0, 0, 0]},
                          "endpoints": {"mavlink": "x"}, "capabilities": {"sensors": [{"kind": "camera.rgb", "ros": {"topic": "/a/cam"}}]}}]}


def test_manifest_parses_and_refuses_site_positions():
    m = parse_manifest(_manifest())
    assert m.vehicles[0].sensor("camera.rgb").topic == "/a/cam"
    bad = _manifest()
    bad["targets"]["rois"] = [{"enu": [1, 2]}]
    with pytest.raises(ConfigError):
        parse_manifest(bad)
