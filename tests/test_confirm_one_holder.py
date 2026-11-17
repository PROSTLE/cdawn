"""Brief B02 fifth session, step 8 (07 D86, D122): a confirm task has one holder at a time. A drone whose last
telemetry says CONFIRM holds the cue it is near, heard since or not, so the GCS sends no second drone within
one orbit spacing of it; in the old planner two drones sent to one confirm point closed to 13.1 m again and again
(`eval_results/b02_review2_20261116/breach_pairs.txt`)."""
from __future__ import annotations

import math

from cdawn.twin.sim import Simulation


def _confirms(packets):
    return {p.dst: p.payload.task for p in packets
            if p.kind == "plan" and p.payload.task is not None and p.payload.task.kind == "confirm"}


def test_no_second_drone_is_sent_to_a_cue_someone_is_orbiting():
    sim = Simulation("uavsim_forest_500", seed=4, log_dir=False, params_override={"R_COMM": 100.0})
    while sim.t < 300.0:
        sim.step()
    g = sim.gcs
    airborne = [f for f in g.fleet.values() if f.tel is not None and not f.tel["on_ground"]]
    assert len(airborne) >= 2
    holder = airborne[0]
    xy = tuple(holder.tel["pos"][:2])
    holder.tel = {**holder.tel, "state": "CONFIRM"}             # its last word: orbiting here
    holder.t_tel = sim.t - 60.0                                 # and nothing heard from it for a minute
    g.candidates.append({"id": "Ctest", "xy": xy, "kind": "thermal", "strength": 9.0, "t0": 0.0, "t_last": 0.0,
                         "by": "nobody"})                       # orphaned: the GCS would order a confirm
    g.t_last_plan = -1e9
    out = g.step(sim.t)
    gap = g.air.sep + 2.0 * g.confirm_orbit_r
    sent = {n: tk for n, tk in _confirms(out).items() if n != holder.name and math.dist(tk.target, xy) < gap}
    assert sent == {}, sent


def _flying_sim():
    sim = Simulation("uavsim_forest_500", seed=4, log_dir=False, params_override={"R_COMM": 100.0})
    while sim.t < 300.0:
        sim.step()
    return sim


def test_with_nobody_holding_it_an_orphaned_cue_is_confirmed():
    sim = _flying_sim()
    g = sim.gcs
    assert not any(f.tel is not None and f.tel["state"] == "CONFIRM" for f in g.fleet.values())
    f0 = next(f for f in g.fleet.values() if f.tel is not None and not f.tel["on_ground"])
    xy = tuple(f0.tel["pos"][:2])
    g.candidates.append({"id": "Ctest", "xy": xy, "kind": "thermal", "strength": 9.0, "t0": 0.0, "t_last": 0.0,
                         "by": "nobody"})
    g.t_last_plan = -1e9
    g.step(sim.t)
    assert any(f.current is not None and f.current.key == "confirm:Ctest" for f in g.fleet.values())


def test_a_confirm_stays_with_its_holder_until_it_reports_it_done():
    """The market used to move a confirm from one drone to another between plans while the first kept orbiting."""
    sim = _flying_sim()
    g = sim.gcs
    f0 = next(f for f in g.fleet.values() if f.tel is not None and not f.tel["on_ground"])
    g.candidates.append({"id": "Ctest", "xy": tuple(f0.tel["pos"][:2]), "kind": "thermal", "strength": 9.0,
                         "t0": 0.0, "t_last": 0.0, "by": "nobody"})
    g.t_last_plan = -1e9
    g.step(sim.t)
    a = next(f for f in g.fleet.values() if f.current is not None and f.current.key == "confirm:Ctest")
    a.tel = {**a.tel, "pos": [240.0, 240.0, a.tel["pos"][2]], "state": "CONFIRM", "task": "confirm:Ctest",
             "task_done": False}                               # far from the cue: the market would rather pick another
    g.t_last_plan = -1e9
    g.step(sim.t + 0.2)
    holders = [f.name for f in g.fleet.values() if f.current is not None and f.current.key == "confirm:Ctest"]
    assert holders == [a.name]
    a.tel = {**a.tel, "task_done": True}                        # done with it: released
    g.t_last_plan = -1e9
    g.step(sim.t + 0.4)
    assert a.current is None or a.current.key != "confirm:Ctest" or a.tel["task_done"]
