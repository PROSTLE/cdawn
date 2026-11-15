"""05 W3.1: the 500 m mirror carries the RGB camera only (S8, S56); forest_1km keeps all three sensors.

The sensor list per vehicle comes from the scenario (`fleet.sensors`) into the manifest; the twin
observes only with sensors a vehicle carries, and the autonomy plans with the sensors in the manifest.
"""

import numpy as np
import pytest

from cdawn.autonomy.observations import CandidateObs, CanopyObs, MarkerObs
from cdawn.autonomy.sensing import SensorSuite
from cdawn.config import load_scenario
from cdawn.twin.sim import Simulation


def _kinds_seen(scenario: str, until: float, seed: int = 3, fleet: int = 4) -> set[str]:
    sim = Simulation(scenario, seed=seed, fleet=fleet, log_dir=False)
    seen: set[str] = set()
    for ag in sim.agents.values():
        orig = ag.on_obs

        def spy(obs, t, _orig=orig):
            if isinstance(obs, CanopyObs):
                seen.add("canopy")
            elif isinstance(obs, CandidateObs):
                seen.add(obs.kind)
            elif isinstance(obs, MarkerObs):
                seen.add("marker")
            return _orig(obs, t)
        ag.on_obs = spy
    sim.run(until=until)
    sim.finish()
    return seen


def test_500m_manifest_has_one_rgb_camera_per_vehicle():
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False)
    assert sim.manifest.vehicles
    for v in sim.manifest.vehicles:
        assert [s.kind for s in v.sensors] == ["camera.rgb"], v.name
    sim.rec.close()


def test_1km_manifest_keeps_all_three_sensors():
    sim = Simulation("forest_1km", seed=1, fleet=2, log_dir=False)
    for v in sim.manifest.vehicles:
        assert sorted(s.kind for s in v.sensors) == ["camera.rgb", "camera.thermal", "lidar"], v.name
    sim.rec.close()


def test_suite_plans_with_rgb_only_when_that_is_all_there_is():
    sc = load_scenario("uavsim_forest_500")
    suite = SensorSuite.from_scenario(sc, kinds={"camera.rgb"})
    assert suite.thermal is None and not suite.has_lidar
    sw = suite.swaths_m(30.0)
    assert sw["rgb"] > 0 and sw["thermal"] == 0 and sw["lidar"] == 0
    gap = np.full(10, 0.5)
    w = {t: 1.0 for t in suite.types}
    assert np.all(suite.p_lidar_pass(30.0, 5.0, gap, 1.0, 2.0) == 0)
    lane = suite.lane_spacing_m(30.0, 5.0, gap, w, 0.1, 0.05)
    assert lane == pytest.approx(sw["rgb"] * 0.9)
    full = SensorSuite.from_scenario(sc)                 # default: every sensor in the scenario
    assert full.thermal is not None and full.has_lidar


def test_500m_mission_emits_no_thermal_lidar_or_canopy_observation():
    seen = _kinds_seen("uavsim_forest_500", 600.0)
    assert seen & {"plate", "marker"}                    # the RGB camera is working
    assert not seen & {"thermal", "lidar", "canopy"}, seen


def test_1km_mission_still_emits_every_kind():
    seen = _kinds_seen("forest_1km", 1200.0)      # thermal cues are rare: none in the first 600 s of seed 3
    assert {"thermal", "lidar", "canopy"} <= seen, seen
    assert seen & {"plate", "marker"}
