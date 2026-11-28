"""07 D260: a live R_COMM change hands over to the line a run would start with at the new values (`Schedule.line_for`:
spacing, band and pivot chosen for the new range, as a T_MAX drop's successor is designed for its limit, 07 D208).
Before, the successor (and the GCS's "does a line fit" test, 07 D207) took the old line's inputs with the new R_COMM:
on the 1 km mirror the R_COMM 100 pivot at spacing 0.95 does not fly at 50, so the GCS kept 94.86 m hops out of radio.
An R_SAFE change alone, and a schedule built by hand (no `base_inp`), design from the old inputs as before."""
from __future__ import annotations

import os
from dataclasses import replace

import pytest

from cdawn.autonomy import formation as fm
from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.config.loader import load_scenario
from cdawn.twin.sim import Simulation

CHOICE = fm.CHOICE_FIELDS


def _sched(world: str, r_comm: float, r_safe: float = 20.0, fleet: int = 20):
    sim = Simulation(world, seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}}, fleet=fleet,
                     params_override={"R_COMM": r_comm, "R_SAFE": r_safe}, use_tuned=False)
    return sim, sim.gcs.turns.s


def test_line_for_is_the_line_a_start_at_the_new_values_flies():
    sim, s100 = _sched("uavsim_forest_500", 100.0)
    got = s100.line_for(50.0, 20.0)
    assert got is not None
    start50 = schedule_from_scenario(sim.sc, sim.manifest, 50.0, 20.0, s100.inp.t_max_s, len(sim.manifest.vehicles))
    assert got[0] == start50.inp
    assert got[1].n_slots == start50.ch.n_slots and got[1].period_s == pytest.approx(start50.ch.period_s)
    assert s100.line_for(50.0, 20.0) is got                     # once per schedule object (07 D181's memo)


def test_no_line_at_the_new_range_itself_is_none():
    _, s50 = _sched("uavsim_forest_500", 50.0)
    assert s50.line_for(30.0, 20.0) is None                     # below about 45 m nothing flies (07 D207)


def test_an_rcomm_drop_hands_over_to_the_new_ranges_line():
    sim, s100 = _sched("uavsim_forest_500", 100.0)
    inp = replace(s100.inp, r_comm_m=50.0)
    new = s100.with_change(300.0, inp, s100.t_eff, s100.fleet_sysids)
    succ = new.successor
    assert succ is not None
    assert succ.inp == s100.line_for(50.0, 20.0)[0]
    assert succ.inp.r_comm_m == 50.0 and succ.ch.max_hop_m <= 50.0 + 1e-6
    assert succ.base_inp is s100.base_inp and succ.start_args == s100.start_args
    assert new.changes[-1][0] == "geometry" and new.last_entry is not None


def test_an_rsafe_change_alone_designs_from_the_old_inputs():
    _, s50 = _sched("uavsim_forest_500", 50.0)
    inp = replace(s50.inp, r_safe_m=22.0)
    new = s50.with_change(300.0, inp, s50.t_eff, s50.fleet_sysids)
    bare = s50._copy()
    bare.base_inp = None                               # as before 07 D260: no start inputs to design from
    old = bare.with_change(300.0, inp, s50.t_eff, s50.fleet_sysids)
    assert new.changes == old.changes and new.last_entry == old.last_entry
    assert (new.successor is None) == (old.successor is None)
    assert new.successor is None or new.successor.inp == inp


def test_a_hand_built_schedule_designs_from_its_inputs():
    _, s100 = _sched("uavsim_forest_500", 100.0)
    s = s100._copy()
    s.base_inp = None
    assert s.line_for(50.0, 20.0) is None
    inp = replace(s100.inp, r_comm_m=50.0)
    new = s.with_change(300.0, inp, s.t_eff, s.fleet_sysids)
    assert new.successor is None or new.successor.inp == inp


@pytest.mark.slow
@pytest.mark.skipif(not os.environ.get("CDAWN_SLOW"), reason="1 km designs take minutes on a cold design cache")
def test_1km_rcomm_100_to_50_is_announced_with_the_50_m_start_line():
    sc = load_scenario("uavsim_forest_1000")
    sim = Simulation("uavsim_forest_1000", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}}, fleet=24,
                     params_override={"R_COMM": 100.0, "R_SAFE": 20.0}, use_tuned=False)
    s100 = sim.gcs.turns.s
    assert not fm.design(replace(s100.inp, r_comm_m=50.0)).feasible   # the old test said: no line fits
    while sim.t < 300.0:
        sim.step()
    sim.set_param("r_comm", 50.0)
    while sim.t < 302.0:
        sim.step()
    ev = sim.rec.events
    ann = [e for e in ev if e.get("ev") == "conveyor_change_announced"]
    assert len(ann) == 1 and ann[0]["successor_t0"] is not None
    assert not [e for e in ev if e.get("ev") == "conveyor_change_kept"]
    succ = sim.gcs.turns.chain()[-1]
    start50 = schedule_from_scenario(sc, sim.manifest, 50.0, 20.0, s100.inp.t_max_s, 24)
    assert {k: getattr(succ.inp, k) for k in CHOICE} == {k: getattr(start50.inp, k) for k in CHOICE}
