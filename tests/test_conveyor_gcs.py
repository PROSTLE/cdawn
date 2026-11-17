"""Brief B02 fifth session, step 7 (07 D121): the GCS in conveyor mode plans no frontier tasks; its plans carry the
launch roster and the live parameters; its feasibility answer is the analyser the drones fly by."""
from __future__ import annotations

from cdawn.twin.sim import Simulation


def test_conveyor_gcs_sends_rosters_not_tasks_and_reports_the_analysers_line():
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     fleet=17, params_override={"R_COMM": 100.0}, use_tuned=False)
    plans = []
    while sim.t < 60.0:
        sim.step()
        plans += [a.plan for a in sim.agents.values() if a.plan is not None]
    assert plans, "no plan reached any drone"
    assert all(p.task is None and p.roster is not None and "r_comm_m" in p.params for p in plans)
    ev = [e for e in sim.rec.events if e.get("ev") == "conveyor_schedule"]
    assert len(ev) == 1 and ev[0]["n_slots"] == sim.conveyor.ch.n_slots
    f = sim.gcs.feasibility(len(sim.vehicles))
    assert f["mode"] == "conveyor" and f["airborne"] == sim.conveyor.ch.n_slots
    assert f["fleet_needed"] == sim.conveyor.ch.fleet_needed and f["timed"]
    assert not any(e.get("ev") in ("role_change", "apron_timeout") for e in sim.rec.events)
