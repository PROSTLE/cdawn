"""The twin agrees with the organisers' simulator (brief B02 Part 1, 07 D58).

Every expected value is read from the logged evidence through tools/twin_calibration.py, never
typed here, so a test cannot pass against a number nobody measured."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import twin_calibration as cal  # noqa: E402

from cdawn.config import load_scenario  # noqa: E402
from cdawn.twin.sim import Simulation  # noqa: E402


@pytest.fixture(scope="module")
def sim500():
    return Simulation("uavsim_forest_500", seed=3, log_dir=False)


@pytest.fixture(scope="module")
def decode_ev():
    return cal.decode_evidence()


# ---------------------------------------------------------------------------------------- 1a
def test_scenario_rows_are_the_pooled_evidence(decode_ev):
    """The rows in uavsim_forest_500.yaml are exactly what the tool pools from the W1.5 files."""
    sc = load_scenario("uavsim_forest_500")
    assert [list(map(float, r)) for r in sc.get("sensors.rgb.decode_calibration")] == \
           [list(map(float, r)) for r in decode_ev["rows"]]
    assert sc.num("sensors.rgb.decode_min_px") == cal.decode_fit(sc, decode_ev)["min_px"]


def test_twin_decode_inside_the_measured_range(sim500, decode_ev):
    """Per-frame p of the twin's own decode model: inside the range of measured rates at 15, 18 and
    20 m, and not above the pooled measured rate at 25 m and higher."""
    s = sim500.sensors
    pooled = {h: k / n for h, k, n in decode_ev["rows"]}
    for h in pooled:
        p = float(s.decode.p(s.rgb.object_px(s.plate, h)))
        if h in cal.GATE_HEIGHTS_IN_RANGE:
            lo, hi = decode_ev["range"][h]
            assert lo <= p <= hi, (h, p, lo, hi)
        if h >= cal.GATE_HEIGHT_NOT_ABOVE:
            assert p <= pooled[h], (h, p, pooled[h])
    assert 20.0 in pooled and 25.0 in pooled          # the two heights the brief names were measured


def test_frozen_world_keeps_the_organisers_table():
    """forest_1km keeps S15 and has no cap (frozen world, 00 §6)."""
    sc = load_scenario("forest_1km")
    assert sc.get("sensors.rgb.decode_calibration") == [[15, 30, 30], [20, 30, 30], [25, 26, 30],
                                                         [30, 30, 30], [35, 12, 30]]
    assert sc.opt("sensors.rgb.decode_min_px", None) is None
    assert sc.get("sensors.rgb.plate_px_from") == "slant_range"
    assert load_scenario("uavsim_forest_500").get("sensors.rgb.plate_px_from") == "height"


def test_decode_depends_on_height_not_offset(sim500):
    """A nadir camera images a ground plate at f * size / depth anywhere in the frame (W1.5 run 2:
    marker 1 decodes 0.90-0.99 per frame out to 28 m off-centre at 20 m), so an off-centre plate
    in the twin decodes as often as a centred one."""
    from cdawn.twin.world import Site
    s = sim500.sensors
    agl = sim500.sc.num("policy.search_agl_m")
    half_w = s.rgb.footprint_m(agl)[0] / 2
    w = sim500.world
    offs = (0.0, 0.9 * half_w)
    # a place where both plate positions have open sky to the camera, so only the geometry differs
    x0 = next(x for x in np.arange(-200.0, 200.0, 2.0)
              if all(w.ray_transmittance(np.array([x, 0.0, w.ground_z(x, 0.0) + agl]),
                                         np.array([x, o, w.ground_z(x, o) + 0.3])) >= 0.99 for o in offs))
    rates = []
    for off in offs:
        site = Site(index=999, marker_id=7, type="survivor", x=x0, y=off, z=w.ground_z(x0, off), appear_s=0.0,
                    under_canopy=False, vertical_transmittance=1.0)
        hits = 0
        rng_state = s.rng.bit_generator.state
        for k in range(400):
            obs = s.observe(float(k), 0.1, "uav_0", np.array([x0, 0.0, w.ground_z(x0, 0.0) + agl]),
                            np.array([6.0, 0.0, 0.0]), [site], {"camera.rgb"})
            hits += any(type(o).__name__ == "MarkerObs" for o in obs)
        s.rng.bit_generator.state = rng_state
        rates.append(hits / 400)
    assert abs(rates[0] - rates[1]) < 0.1, rates
