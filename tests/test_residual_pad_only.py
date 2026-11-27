"""Pad-only outer search (`policy.residual_land_out: false`): an outer-search piece lands only on its own pad at the
GCS, never on open ground; its pieces are sized for the pad landing and its wait for a gap; the wait and the launch
search are bounded."""
from __future__ import annotations

import math

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import residual as rs
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import Simulation, make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_1000").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")
T_SEARCH = float(SC.get("sites.timing.window_s")[1])
T_END = SC.num("mission.duration_s")
REP = rs.Report.from_scenario(SC)


def _sched(r_comm: float):
    return cv.schedule_from_scenario(SC, MAN, r_comm, EP.r_safe_m, EP.t_max_battery_s, None)


def _planner(r_comm: float, land_out: bool):
    s = Simulation("uavsim_forest_1000", seed=1, fleet=24, log_dir=False, params_override={"R_COMM": r_comm},
                   overrides={"policy": {"mode": "conveyor", "residual_land_out": land_out}})
    for _ in range(3):
        s.step()
    return s.gcs.residual


def test_switch_defaults_to_landing_out_and_reads_the_scenario():
    assert rs.Planner.from_scenario(SC).land_out is True
    off = SC.with_overrides({"policy": {"residual_land_out": False}})
    assert rs.Planner.from_scenario(off).land_out is False


def test_pad_only_pieces_are_sized_for_the_pad_landing():
    # the pad tail (drop, pad descent, hold and one line period of waiting) is longer than the spot descent, so the
    # same lanes take more, shorter pieces; every lane is still in some piece
    out, pad = _planner(100.0, True), _planner(100.0, False)
    lanes = lambda parts: sum(len(seg) for part in parts for seg in part)
    assert pad._sizing[2] > out._sizing[2]
    assert len(pad._early) >= len(out._early) and lanes(pad._early) == lanes(out._early)


def test_a_pad_only_route_never_comes_down_on_open_ground():
    # the planner in a short twin run (R_COMM 50): the first pieces it orders land on their own pads, after at most one
    # line period of waiting over their climb point, inside the battery limit
    sim = Simulation("uavsim_forest_1000", seed=1, fleet=24, log_dir=False, params_override={"R_COMM": 50.0},
                     overrides={"policy": {"mode": "conveyor", "residual_land_out": False}})
    p = sim.gcs.residual
    while sim.t < 120.0 and not p.routes:
        sim.step()
    assert p.routes, "no outer-search piece ordered in the first 120 s"
    s = sim.gcs.turns.s
    for r in p.routes.values():
        assert r.spot is None                                     # its own pad, never an open-ground spot
        assert r.t_down - r.t_home <= s.ch.period_s + 1e-6         # it waits at most one line period for a gap
        assert r.t_land - r.t0 <= s.inp.t_max_s - s.inp.landing_reserve_s + 1e-6
