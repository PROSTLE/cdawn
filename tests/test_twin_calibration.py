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
if not (ROOT / "eval_results" / "uavsim_w15_20261116").exists():
    pytest.skip("the measured evidence is not in this checkout (the twin's Docker image excludes eval_results)",
                allow_module_level=True)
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


# ---------------------------------------------------------------------------------------- 1b
def _fly(sim, v0, cmd, seconds: float):
    """Drive the twin's own integrator (Simulation._integrate) for one airborne vehicle holding the
    velocity setpoint `cmd`; returns times and velocities after each tick."""
    from types import SimpleNamespace
    name = next(iter(sim.vehicles))
    v = sim.vehicles[name]
    v.on_ground, v.pos, v.vel = False, np.array([0.0, 0.0, 30.0]), np.array(v0, float)
    v.extra.pop("sp_hist", None)          # a fresh airframe: it holds v0 until the new command arrives
    sim.setpoints = {n: None for n in sim.vehicles}
    sim.setpoints[name] = SimpleNamespace(vel=np.array(cmd, float), landing=False)
    ts, vs, ps = [], [], []
    for k in range(int(round(seconds / sim.dt))):
        sim._integrate(sim.dt)
        ts.append((k + 1) * sim.dt)
        vs.append(v.vel.copy())
        ps.append(v.pos.copy())
    return ts, vs, ps


@pytest.fixture()
def sim1():
    return Simulation("uavsim_forest_500", seed=3, fleet=1, log_dir=False)


def test_velocity_step_matches_ardupilot(sim1):
    """A 0 -> 5 m/s step reaches 90 % in 2.25-3.0 s, as ArduCopter did in the organisers'
    simulator (W1.2: every straight leg); the step size and the window come from the evidence.
    Nothing moves before the dead time has passed (07 D78), and it is the twin's own integrator
    that shows it."""
    legs = cal.velocity_fit(cal.velocity_evidence())["legs"]
    v_step = legs[0]["v_cmd"]
    lo, hi = min(s["t90_s"] for s in legs), max(s["t90_s"] for s in legs)
    ts, vs, _ = _fly(sim1, [0, 0, 0], [v_step, 0, 0], 10.0)
    t90 = next(t for t, v in zip(ts, vs) if v[0] >= cal.STEP_FRACTION * v_step)
    assert lo <= t90 <= hi, (t90, lo, hi)
    assert max(v[0] for v in vs) <= v_step * 1.0 + 1e-9          # first order: no overshoot
    delay = sim1.sc.num("vehicle.response_delay_s")
    assert delay > 0
    k = int(math.floor(delay / sim1.dt + 1e-9))                  # whole ticks of dead time
    assert all(abs(v[0]) < 1e-12 for v in vs[:k]), vs[:k + 1]    # the command has not arrived yet
    assert vs[k][0] > 0                                          # the fraction of the next tick has


def test_dead_time_is_the_one_record_fit():
    """vehicle.response_delay_s, response_tau_s and a_max_mps2 are what tools/twin_calibration.py
    fits on the W1.2 flight as one record (07 D78), to the precision it prints them, and the dead
    time fits the record better than none."""
    fit = cal.velocity_fit_record(cal.velocity_evidence())
    sc = load_scenario("uavsim_forest_500")
    assert sc.num("vehicle.response_delay_s") == round(fit["delay_s"], 2)
    assert sc.num("vehicle.response_tau_s") == round(fit["tau_s"], 3)
    assert sc.num("vehicle.a_max_mps2") == round(fit["a_max_mps2"], 2)
    assert fit["sse"] < fit["no_delay"]["sse"]
    assert fit["longest_gap_s"] <= 1.5 * min(b - a for a, b in zip(*[cal.velocity_record(cal.velocity_evidence())["t"][i:]
                                                                     for i in (0, 1)]))   # one record, no gap


def test_agents_stop_where_the_twin_stops(sim1):
    """What the agents plan with (safety.stopping_distance, used by horizon_speed and the geofence)
    is not shorter than how far the twin's airframe really travels when told to stop (07 D74): the
    9.3 m pass in W2.1 came from planning a stop faster than the airframe could make it."""
    from cdawn.autonomy.safety import stopping_distance
    sc = sim1.sc
    a, tau, delay = sc.num("vehicle.a_max_mps2"), sc.num("vehicle.response_tau_s"), sc.num("vehicle.response_delay_s")
    assert delay > 0                                             # the dead time is in both (07 D78)
    for v0 in (0.5, 1.0, 2.0, 4.0, 6.0, 8.0, sc.num("vehicle.v_max_mps")):
        _, vs, ps = _fly(sim1, [v0, 0, 0], [0, 0, 0], 30.0)
        travelled = ps[-1][0] - 0.0
        planned = stopping_distance(v0, a, tau, delay)
        assert abs(vs[-1][0]) < 0.01
        assert travelled <= planned + 1e-6, (v0, travelled, planned)
        assert travelled >= planned - v0 * sim1.dt, (v0, travelled, planned)   # and not far below
        assert travelled >= stopping_distance(v0, a, tau) + v0 * delay - v0 * sim1.dt   # the dead time is flown


def test_head_on_at_horizon_speed_keeps_r_safe(sim1):
    """Two airframes closing head-on at the cruise the agents allow themselves, both braking the
    moment they are R_COMM apart, stop at least R_SAFE apart (07 D36 with the measured response)."""
    from cdawn.autonomy.safety import horizon_speed
    sc = sim1.sc
    a, tau, v_max = sc.num("vehicle.a_max_mps2"), sc.num("vehicle.response_tau_s"), sc.num("vehicle.v_max_mps")
    delay = sc.num("vehicle.response_delay_s")
    for r_comm, r_safe in ((50.0, 20.0), (40.0, 20.0), (30.0, 25.0), (100.0, 20.0)):
        v = horizon_speed(v_max, a, r_comm, r_safe, tau, delay)
        _, _, ps = _fly(sim1, [v, 0, 0], [0, 0, 0], 30.0)
        closed = 2 * ps[-1][0]                                   # both brake the same way, symmetric
        assert r_comm - closed >= r_safe - 1e-6, (r_comm, r_safe, v, closed)
