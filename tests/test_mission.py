"""Short headless missions (06 Gate 3 smoke): hard constraints hold, failures are detected and re-planned."""

import math

import pytest

from cdawn.twin.sim import Simulation


@pytest.fixture(scope="module")
def run():
    sim = Simulation("uavsim_forest_500", seed=21, log_dir=False)
    sim.run(until=420)
    victim = next(n for n, v in sim.vehicles.items() if v.alive and not v.on_ground)
    sim.fail_uav(victim)
    sim.run(until=600)
    return sim, victim


def test_no_collision_no_flat_battery_no_geofence(run):
    sim, _ = run
    bad = [e for e in sim.rec.judge if e["ev"] in ("collision", "out_of_charge", "geofence_exit")]
    assert not bad, bad


def test_landed_drones_are_on_their_own_pads(run):
    sim, victim = run
    for n, v in sim.vehicles.items():
        if v.on_ground and v.status == "ok":
            assert math.dist(v.pos[:2], v.pad[:2]) < sim.world.pad_radius_m


def test_failure_is_detected_and_replanned(run):
    sim, victim = run
    ev = sim.rec.events
    lost = [e for e in ev if e["ev"] == "drone_lost_detected" and e["drone"] == victim]
    if not lost:   # it may have been out of contact (expected silence) — then it must be flagged so
        assert any(e["ev"] == "out_of_contact" and e["drone"] == victim for e in ev)
    else:
        t = lost[0]["t"]
        assert any(e["ev"] == "plan_status" and e["t"] > t for e in ev)


def test_no_rtl_and_provenance_first(run):
    sim, _ = run
    assert sim.rec.events[0]["ev"] == "provenance"
    assert sim.rec.events[0]["params"]["R_COMM"] > 0
    assert all("RTL" != e.get("to") for e in sim.rec.events)
