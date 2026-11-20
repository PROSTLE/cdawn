"""B05 F3: a drone sent to land on open ground (07 D142, D145, D175) cannot launch again, so the GCS hands its launch
turns to drones on their pads. It kept them: after a T_MAX_BATTERY drop at 900 s (R_COMM 50) the successor gave three
entries to the three drones that had landed out, none flew, and the chain to the mast held 7-18 % of airborne time."""
from __future__ import annotations

import pytest

from cdawn.twin.sim import Simulation


@pytest.fixture(scope="module")
def sim():
    s = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   fleet=20, params_override={"R_COMM": 50.0}, use_tuned=False)
    while s.t < 120.0:
        s.step()
    return s


def _pad_drone(g):
    return next(f for f in g.fleet.values() if f.tel is not None and f.tel["on_ground"]
                and f.tel["state"] == "PAD_READY" and f.tel.get("conv_tag") is not None)


@pytest.mark.parametrize("state", ["LANDING_OUT", "LANDED_OUT"])
def test_a_drone_sent_to_land_out_loses_its_turns(sim, state):
    g = sim.gcs
    f = _pad_drone(g)
    tel0 = f.tel
    n0 = len(g.turns.log)
    g._conveyor_turns(sim.t)
    assert not [x for x in g.turns.log[n0:] if x[3] == f.sysid], "a drone on its pad keeps its turns"
    try:
        f.tel = dict(tel0, state=state, on_ground=state == "LANDED_OUT")
        n1 = len(g.turns.log)
        g._conveyor_turns(sim.t)
        moved = [x for x in g.turns.log[n1:] if x[3] == f.sysid]
        assert moved, f"a drone in {state} kept its turns"
        assert all(x[4] != f.sysid for x in moved)
    finally:
        f.tel = tel0
