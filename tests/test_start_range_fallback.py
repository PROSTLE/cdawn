"""Brief B11 round 4 (07 D209): a run whose R_COMM has no conveyor line (R_COMM 40 or 30 at R_SAFE 20) starts with the
line of the smallest R_COMM that has one, flown at the live R_COMM; the GCS keeps it (07 D207). A start that has a line
at its own R_COMM is unchanged."""
from __future__ import annotations

import pytest

from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.config import load_scenario, parse_manifest
from cdawn.server.app import console_run
from cdawn.twin.sim import Simulation, make_manifest
from cdawn.twin.world import build_world


@pytest.fixture(scope="module")
def world():
    sc = load_scenario("uavsim_forest_500")
    w = build_world(sc, 1)
    return sc, parse_manifest(make_manifest(sc, w, len(w.pads)), "<test>")


@pytest.mark.parametrize("r_comm", [40, 30])
def test_the_console_starts_a_run_with_no_line_at_its_r_comm(r_comm):
    run = console_run({"scenario": "uavsim_forest_500", "seed": 1,
                       "params": {"R_COMM": r_comm, "R_SAFE": 20, "T_MAX_BATTERY": 20}})
    assert run["fleet"] > 0


def test_r_comm_40_flies_the_line_built_for_the_next_range_that_fits(world):
    sc, man = world
    s = schedule_from_scenario(sc, man, 40.0, 20.0, 1200.0)
    assert 40.0 < s.inp.r_comm_m <= sc.num("comms.r_comm_ceiling_m")
    assert s.inp.r_safe_m == 20.0 and s.inp.t_max_s == 1200.0
    assert s.ch.max_hop_m <= 40.0                    # here every hop is still inside the live range


def test_r_comm_40_takes_the_nearest_range_at_a_finer_spacing(world):
    """B11's 5198c88 (its D205, on its own branch): with 07 D199's three spacings alone R_COMM 40 skipped to the R_COMM
    50 line (hops of 40.0 m, at the edge of the live range; twin: connectivity 0.314 against 0.525). On main 07 D210's
    finer grid gives the line one step up with every hop inside 40 m (eval_results/b11_followup_20261122/)."""
    sc, man = world
    s = schedule_from_scenario(sc, man, 40.0, 20.0, 1200.0)
    assert s.inp.r_comm_m == 40.0 + sc.num("policy.start_range_fallback_step_m")
    assert s.ch.max_hop_m < 40.0


def test_a_start_with_a_line_is_unchanged(world):
    sc, man = world
    s = schedule_from_scenario(sc, man, 50.0, 20.0, 1200.0)
    assert s.inp.r_comm_m == 50.0 and s.inp.spacing_fraction == sc.num("policy.relay_spacing_fraction")


def test_the_gcs_keeps_the_line_at_the_live_r_comm():
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     fleet=20, params_override={"R_COMM": 40.0, "R_SAFE": 20.0}, use_tuned=False)
    while sim.t < 120.0:
        sim.step()
    ev = sim.rec.events
    assert not [e for e in ev if e.get("ev") == "conveyor_change_announced"]
    kept = [e for e in ev if e.get("ev") == "conveyor_change_kept"]
    assert len(kept) == 1 and kept[0]["why"] == "no line fits" and kept[0]["r_comm_m"] == 40.0
    assert [e for e in ev if e.get("ev") == "conveyor_entry"]


def test_the_console_and_the_twin_agree_on_t_max_8():
    """Round 4's first flight set: the console took T_MAX 8 (a line the designer called feasible) and the twin then
    could not build its schedule (step timing). Whatever the console accepts, the twin must fly."""
    params = {"R_COMM": 50, "R_SAFE": 20, "T_MAX_BATTERY": 8}
    try:
        run = console_run({"scenario": "uavsim_forest_500", "seed": 1, "params": params})
    except ValueError:
        return                                       # refused with a sentence for the panel: consistent
    Simulation("uavsim_forest_500", seed=run["seed"], fleet=run["fleet"], params_override=params,
               overrides=run["overrides"], log_dir=False)
