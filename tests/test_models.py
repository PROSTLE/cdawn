"""Gate 2 physics checks (06 B2.1–B2.6)."""

import math

import numpy as np

from cdawn.comms.link import LinkModel
from cdawn.config import CameraModel, load_scenario
from cdawn.models.detection import DecodeModel, thermal_p_detect, thermal_snr
from cdawn.models.energy import Battery, RotorPowerModel
from cdawn.twin.world import build_world

SC = load_scenario("forest_1km")


def test_decode_fit_b21():
    cam = CameraModel.from_fov(640, 480, 2.0)
    dm = DecodeModel.fit(cam, 3.0, SC.get("sensors.rgb.decode_calibration"))
    px30, px35 = cam.object_px(3.0, 30), cam.object_px(3.0, 35)
    assert px35 <= dm.px50 <= px30                                   # (a) cliff between 30 and 35 m
    mae = np.mean([abs(float(dm.p(px)) - obs) for _, px, obs in dm.fit_points])
    assert mae <= 0.06                                               # (b)
    assert dm.deviance > 0                                           # (c) logged, known misfit (07 D7)


def test_transmittance_properties():
    w = build_world(load_scenario("forest_1km"), 5)
    x, y = w.forest.x[0], w.forest.y[0]
    top = w.canopy_z(x, y)
    above = np.array([x, y, top + 40])
    assert w.ray_transmittance(np.array([x + 3000, 0, 500]), np.array([x + 3000, 10, 500])) == 1.0
    through = w.ray_transmittance(above, np.array([x, y, w.ground_z(x, y) + 0.3]))
    assert 0.0 <= through < 1.0
    # longer path through the same crown attenuates more (strictly decreasing with chord)
    half = w.ray_transmittance(above, np.array([x, y, top - w.forest.crown_depth[0] * 0.3]))
    assert through <= half <= 1.0


def test_aos_integration_monotone():
    ps = [thermal_p_detect(thermal_snr(1.0, 0.2, n, 0.1, 0.5), 2.5) for n in (1, 5, 10, 20, 40)]
    assert all(b >= a for a, b in zip(ps, ps[1:])) and ps[-1] > 0.9 and ps[0] < 0.1


def test_per_of_ber():
    lm = LinkModel.from_scenario(SC)
    assert lm.per(0.0, 256) == 0.0 and lm.per(1.0, 256) == 1.0
    vals = [lm.per(b, 256) for b in (1e-7, 1e-5, 1e-3, 0.1)]
    assert all(b > a for a, b in zip(vals, vals[1:]))
    assert lm.ber_link(10, 50) < lm.ber_link(50, 50)                 # farther = worse


def test_energy_hover_endurance_and_interior_minimum():
    pm = RotorPowerModel.from_scenario(SC)
    b = Battery.full(pm, 1200.0)
    t = 0.0
    while b.energy_j > 0:
        b.drain(pm.hover, 1.0)
        t += 1.0
    assert abs(t - 1200.0) / 1200.0 <= 0.01                           # B2.6
    vs = np.linspace(0, 30, 301)
    p = [pm.level(v) for v in vs]
    k = int(np.argmin(p))
    assert 0 < k < len(vs) - 1                                         # interior minimum exists


def test_battery_rescale_keeps_time_already_flown():
    # was "keeps state of charge" (half of 15 min left after 10 of 20 flown, a 17.5 min sortie);
    # replaced 2026-11-16 by the W3.2 rule: time flown stays flown (07 D50, tests/test_sortie_cap.py)
    pm = RotorPowerModel.from_scenario(SC)
    b = Battery.full(pm, 1200.0)
    b.drain(pm.hover, 600.0)
    b.rescale_capacity(pm, 900.0)
    assert abs(b.energy_j - pm.hover * 300.0) < 1e-6 and abs(b.capacity_j - pm.hover * 900.0) < 1e-6
