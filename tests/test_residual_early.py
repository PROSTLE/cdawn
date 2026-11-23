"""07 D223 (branch forest-1km): earlier rounds of B12's sweep only where its final round cannot fly every lane."""
from cdawn.twin.sim import Simulation


def _planner(scenario, r_comm, fleet):
    s = Simulation(scenario, seed=1, fleet=fleet, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   params_override={"R_COMM": r_comm})
    for _ in range(3):
        s.step()
    return s.gcs.residual


def test_no_earlier_round_on_500m():
    p = _planner("uavsim_forest_500", 50.0, 20)
    flown = sum(len(seg) for part in p._parts for seg in part)
    assert flown > 0 and p._early == []                       # B12's final round flies every lane there


def test_earlier_rounds_cover_every_lane_on_1km():
    p = _planner("uavsim_forest_1000", 100.0, 24)
    final = sum(len(seg) for part in p._parts for seg in part)
    early = sum(len(seg) for part in p._early for seg in part)
    assert early > final and p._early_until < p._sizing[3]    # more lanes than the final round, down before its launch
