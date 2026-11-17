"""Brief B02 fifth session, step 6(a) (07 D119): on the clock schedule the safety layer leaves a pair to the
schedule only while both drones are within a quarter of the buffer of their scheduled points; a drone off
its schedule stays traffic, and while a drone is off its own schedule every neighbour does."""
from __future__ import annotations

import math

import numpy as np
import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy.observations import Beacon
from cdawn.twin.sim import Simulation


@pytest.fixture(scope="module")
def flying():
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     fleet=17, params_override={"R_COMM": 100.0}, use_tuned=False)
    while sim.t < 420.0:
        sim.step()
    return sim


def _scheduled_beacons(sim, me):
    """Every other airborne drone, placed exactly on its scheduled point (as it would be with no tracking error)."""
    out = []
    for n, a in sim.agents.items():
        v = sim.vehicles[n]
        if n == me or not v.alive or v.on_ground or a.conv_entry is None:
            continue
        q = a.conv.where(sim.t, a.conv_entry, tuple(a.home[:2])).pos
        out.append(Beacon(n, v.sysid, (q[0], q[1], float(a.home[2]) + q[2]), tuple(v.vel), sim.t, a.state, False))
    return out


def _on_station(sim):
    for n, a in sim.agents.items():
        e = a.conv_entry
        if e is not None and a.conv.where(sim.t, e, tuple(a.home[:2])).phase == cv.STATION:
            return n, a
    raise AssertionError("no drone on station")


def test_pairs_on_their_schedules_are_left_to_the_schedule_and_a_drone_off_it_is_not(flying):
    sim = flying
    n, a = _on_station(sim)
    z0 = float(a.home[2])
    q = a.conv.where(sim.t, a.conv_entry, tuple(a.home[:2])).pos
    pos = np.array([q[0], q[1], z0 + q[2]])
    bs = _scheduled_beacons(sim, n)
    assert len(bs) >= 5
    assert a._conv_traffic(sim.t, pos, bs, a.conv, z0) == [], "drones on their schedules are still watched"
    tol = a.conv.inp.buffer_m / 4.0
    # a neighbour 2 tolerances off its scheduled point is watched again
    b0 = bs[0]
    off = Beacon(b0.name, b0.sysid, (b0.pos[0] + 2.0 * tol, b0.pos[1], b0.pos[2]), b0.vel, b0.t, b0.state,
                 b0.on_ground)
    assert a._conv_traffic(sim.t, pos, [off] + bs[1:], a.conv, z0) == [off]
    # this drone 2 tolerances off its own point: every neighbour is watched
    moved = pos.copy()
    moved[0] += 2.0 * tol
    assert a._conv_traffic(sim.t, moved, bs, a.conv, z0) == bs
    # a neighbour it cannot place (an unknown sysid) is watched
    stranger = Beacon("x", 10_000, b0.pos, b0.vel, b0.t, b0.state, b0.on_ground)
    assert a._conv_traffic(sim.t, pos, [stranger], a.conv, z0) == [stranger]

