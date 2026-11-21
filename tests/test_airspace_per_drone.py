"""07 D197: every drone holds its own airspace and safety layer, in the twin and in the `uavsim` runner, and the GCS
holds its own. Before, one `Airspace` was shared by the GCS, every agent and the safety layer, so the GCS's live
R_SAFE reached every drone's deconfliction without the radio (fair play, CLAUDE.md §3 rule 2), and after a live rise
to 21 m the safety layer deconflicted at 26 m against a line planned at 25 m: two drones on station came to 18.23 m
at a sweep turn (twin, `eval_results/b05_rsafe_20261121/`). Now a drone takes the new value only from a plan, and on
the conveyor it never deconflicts at more than the spacing of the line it flies."""
from __future__ import annotations

import math

import numpy as np
import pytest

from cdawn.autonomy.observations import Beacon
from cdawn.twin.sim import Simulation


def _distinct(gcs_air, agents) -> None:
    airs = [a.air for a in agents.values()]
    layers = [a.safety for a in agents.values()]
    assert len({id(x) for x in airs}) == len(airs), "two drones share an Airspace"
    assert len({id(x) for x in layers}) == len(layers), "two drones share a SafetyLayer"
    assert all(x is not gcs_air for x in airs), "a drone shares the GCS's Airspace"
    assert all(s.air is a.air for s, a in zip(layers, agents.values())), "a drone's layer reads another airspace"


def test_twin_drones_hold_their_own_airspace_and_safety_layer():
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     params_override={"R_COMM": 100.0}, use_tuned=False)
    _distinct(sim.gcs.air, sim.agents)
    # the drones' layers write to one log, so every reader of `sim.safety.interventions` still sees them all
    assert all(a.safety.interventions is sim.safety.interventions for a in sim.agents.values())


def test_uavsim_runner_drones_hold_their_own_airspace_and_safety_layer(tmp_path):
    pytest.importorskip("pymavlink")
    from tests.test_uavsim_conveyor_hook import _runner
    p = tmp_path / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    r, _, _ = _runner(str(p), tmp_path)
    _distinct(r.gcs.air, r.agents)
    assert all(a.safety.interventions is r.safety.interventions for a in r.agents.values())


def test_a_live_r_safe_reaches_a_drone_only_in_a_plan():
    """Frontier mode (the agent takes the plan's R_SAFE + buffer as it is): the GCS steps with the new value and its
    plans are not yet delivered: no drone deconflicts at it. One plan delivered: that drone does, the others not."""
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "frontier"}},
                     fleet=4, params_override={"R_COMM": 100.0}, use_tuned=False)
    while sim.t < 30.0:
        sim.step()
    before = {n: a.safety.air.sep for n, a in sim.agents.items()}
    assert set(before.values()) == {25.0}
    sim.set_param("r_safe", 21.0)
    sim.gcs.t_last_plan = -1e9                     # the GCS plans now
    plans = [p for p in sim.gcs.step(sim.t) if p.kind == "plan" and p.dst in sim.agents]
    assert sim.gcs.air.sep == pytest.approx(26.0)
    assert {n: a.safety.air.sep for n, a in sim.agents.items()} == before, "the GCS's value reached a drone"
    assert plans, "the GCS sent no plan"
    pkt = plans[0]
    sim.agents[pkt.dst].on_plan(pkt.payload, sim.t)
    assert sim.agents[pkt.dst].safety.air.sep == pytest.approx(26.0)
    assert all(a.safety.air.sep == 25.0 for n, a in sim.agents.items() if n != pkt.dst)


def test_a_conveyor_drone_at_r_safe_21_deconflicts_at_its_lines_25_m():
    """R_SAFE 20 -> 21 at 200 s, R_COMM 100 (B05's case): a drone that has heard the new value and still flies the
    line planned at 25 m keeps 26 m as its own separation but its safety layer deconflicts at the line's 25 m: a
    neighbour holding still 25.5 m away is no conflict."""
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     fleet=17, params_override={"R_COMM": 100.0}, use_tuned=False)
    while sim.t < 200.0:
        sim.step()
    sim.set_param("r_safe", 21.0)
    while sim.t < 230.0:
        sim.step()
    assert sim.gcs.air.sep == pytest.approx(26.0)
    heard = [a for n, a in sim.agents.items() if a.params.get("r_safe_m") == 21.0
             and a.conv.inp.min_sep_m == pytest.approx(25.0) and not sim.vehicles[n].on_ground]
    assert len(heard) >= 3, "no airborne drone on the 25 m line has heard the change"
    for a in heard:
        assert a.sep == pytest.approx(26.0)
        assert a.safety.air.sep == pytest.approx(25.0)
        p = np.array([0.0, 0.0, 40.0])
        nb = Beacon("n", 999, (25.5, 0.0, 40.0), (0.0, 0.0, 0.0), sim.t, "SEARCH", False)
        assert not a.safety._conflict(p, np.zeros(3), [nb])
        assert math.isclose(a.safety.air.sep, a.conv.inp.min_sep_m)
