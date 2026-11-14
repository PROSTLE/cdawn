"""Hill terrain and the apron airspace (07 D20, D21): relief is real and configured, and a drone
holding at its own hold point is inside radio range of the GCS mast and above the safety floor."""

import math

import numpy as np
import pytest

from cdawn.autonomy.maps import CanopyMap, CellGrid
from cdawn.config import ConfigError, load_scenario
from cdawn.twin.sim import Simulation
from cdawn.twin.world import build_world


def test_relief_matches_config_and_ridges_change_the_ground():
    sc = load_scenario("forest_1km")
    w = build_world(sc, 3)
    x0, x1, y0, y1 = w.extent
    i0, j0 = w.grid.ij(x0, y0)
    i1, j1 = w.grid.ij(x1, y1)
    ptp = float(np.ptp(w.ground[i0:i1, j0:j1]))
    assert ptp > 0.75 * sc.num("world.terrain.relief_m")            # the hills are in the search area
    gx, gy = np.gradient(w.ground, w.grid.res)
    slope = np.hypot(gx, gy)[i0:i1, j0:j1]
    assert 0.08 < slope.mean() < 0.25                                # hill country, not a cliff (D20)
    plain = build_world(sc.with_overrides({"world": {"terrain": {"ridge_weight": 0.0}}}), 3)
    assert plain.fingerprint() != w.fingerprint()
    assert abs(float(np.ptp(plain.ground)) - float(np.ptp(w.ground))) < 1.0   # relief_m stays the range


def test_ridge_weight_out_of_range_names_the_key():
    sc = load_scenario("forest_1km").with_overrides({"world": {"terrain": {"ridge_weight": 1.5}}})
    with pytest.raises(ConfigError) as e:
        build_world(sc, 1)
    assert "world.terrain.ridge_weight" in str(e.value)


def test_apron_is_level_at_pad_height():
    w = build_world(load_scenario("forest_1km"), 3)
    for px, py, pz in w.pads:
        assert abs(w.ground_z(px, py) - pz) < 1e-6                   # a pad must be level with its apron


def test_window_beyond_the_grid_is_empty():
    grid = CellGrid.over((0.0, 100.0, 0.0, 100.0), 10.0)
    for x, y in ((-200.0, 50.0), (300.0, 50.0), (50.0, -200.0), (50.0, 300.0)):
        si, sj = grid.window(x, y, 15.0)
        assert np.zeros((grid.nx, grid.ny))[si, sj].size == 0     # was most of the grid (negative stop index)
    si, sj = grid.window(50.0, 50.0, 15.0)
    assert np.zeros((grid.nx, grid.ny))[si, sj].shape == (4, 4)


def test_floor_uses_forest_prior_inside_and_outside_prior_beyond():
    grid = CellGrid.over((0.0, 100.0, 0.0, 100.0), 10.0)
    cm = CanopyMap(grid, prior_gap=0.5, prior_canopy_m=42.0, prior_outside_m=0.0)   # check values
    assert cm.floor_z(50.0, 50.0, 15.0, 3.0) == 45.0                 # unmeasured forest: ground + forest prior
    assert cm.floor_z(-200.0, 50.0, 15.0, 3.0) == 3.0                # far outside the search area: open ground
    assert cm.floor_z(-5.0, 50.0, 15.0, 3.0) == 45.0                 # window touching the forest stays cautious
    high = CanopyMap(grid, 0.5, 42.0, 12.0)
    assert high.floor_z(-200.0, 50.0, 15.0, 3.0) == 15.0             # the outside prior is a value, not a constant


@pytest.mark.parametrize("scenario", ["forest_1km", "uavsim_forest_500"])
def test_inner_hold_ring_is_in_radio_range_and_above_the_floor(scenario):
    sim = Simulation(scenario, seed=3, log_dir=False)
    sc, air = sim.sc, sim.air
    mast = (air.gcs_xy[0], air.gcs_xy[1], sim.world.gcs_pose[2] + sc.num("comms.gcs_antenna_m"))
    r_comm = sim.live.r_comm_m
    look_r = next(iter(sim.agents.values()))._look_r()
    inner = 0
    for name, ag in sim.agents.items():
        hx, hy, ring = air.hold_point(ag.sysid)
        gz = sim.world.ground_z(hx, hy)
        ag.ground_here = gz                                          # what its rangefinder reads on arrival
        z = ag._hold_z(np.array([hx, hy, gz + 1.0]), hx, hy, "hold", look_r)
        assert z >= ag._floor(hx, hy, look_r) - 1e-6                 # reachable: never below the safety floor
        assert z - gz <= sc.num("policy.hold_agl_m") + sc.num("policy.canopy_clearance_m")
        if ring == 0:
            inner += 1
            assert math.dist((hx, hy, z), mast) <= r_comm, f"{name} holds outside R_COMM"
    assert inner > 0
