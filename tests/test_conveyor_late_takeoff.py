"""Brief B02 sixth session, F1 (07 D127): a take-off that runs late, and the launch hold on the apron.

In `uavsim` the run's first launch takes 17.5-20.25 s from the launch command to velocity control; the
schedule plans 9 s. With the fill at the apron's take-off rate, the late drone chased its setpoint and flew
its out leg low over the next pad as that pad's drone lifted off: 12.38 m in the twin (B02 fifth review,
`eval_results/b02_review5_20261118/slow_takeoff/`). Now the late drone flies its take-off on its own
timeline (`Schedule.where_late`) and the next drone holds its launch while it is near
(`Agent._conv_apron_held`).
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.eval import batch
from cdawn.twin import sim as simmod


def _sim(first_arm_s: float | None, duration: float, fleet: int = 8, r_comm: float = 100.0):
    job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": fleet,
           "params": {"R_COMM": r_comm, "T_MAX_BATTERY": 10.0},
           "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": duration}},
           "log_dir": False, "use_tuned": False}
    sim = batch.make_sim(job)
    if first_arm_s is not None:
        # the twin's autopilot only (the schedule keeps the scenario's value): the run's first launch is slow,
        # as in uavsim; a per-instance wrapper, so no other test sees it
        orig = simmod.Simulation._takeoff
        state = {"first": None}

        def _takeoff(v, tau):
            tp = sim.takeoff_handoff
            if state["first"] is None and v.on_ground and sim.agents[v.name].state == "TAKEOFF":
                state["first"] = v.name
            if v.name != state["first"] or v.extra.get("_late_done"):
                return orig(sim, v, tau)
            sim.takeoff_handoff = {**tp, "arm_to_air_s": first_arm_s}
            try:
                had = "takeoff_t" in v.extra
                out = orig(sim, v, tau)
                if had and "takeoff_t" not in v.extra:
                    v.extra["_late_done"] = True
                return out
            finally:
                sim.takeoff_handoff = tp

        sim._takeoff = _takeoff
    return sim


def _schedule():
    return _sim(None, 1.0).conveyor


def test_where_late_with_no_lag_is_where():
    s = _schedule()
    for v in list(s.pads.items())[:4]:
        pad = v[1]
        for e in (1, 2, s.clock.n_fill + 1):
            for t in np.arange(s.takeoff_at(e) - 5.0, s.clock.step_time(e + 2), 0.37):
                assert s.where_late(t, e, pad, 0.0) == s.where(t, e, pad)


@pytest.mark.parametrize("e", [1, 2, "rotation"])
def test_a_late_take_off_climbs_over_its_pad_waits_and_is_on_the_clock_before_slot_1_moves(e):
    s = _schedule()
    e = s.clock.n_fill + 1 if e == "rotation" else e
    inp, tm = s.inp, s.tm
    lim = s.late_limit_s(e)
    assert lim > inp.arm_to_air_s, "a launch as late as uavsim's first (11.25 s) must fit in the fill"
    te = s.clock.step_time(e)
    for pad in list(s.pads.values())[:: max(1, len(s.pads) // 6)]:
        for late in (0.5, 5.0, 11.25, lim):
            prev = None
            t = s.takeoff_at(e) + late
            # straight up over its own pad until the search layer, `late` behind the plan
            while s.where(t - late, e, pad).phase == cv.TAKEOFF and s.where(t - late, e, pad).pos[2] < s.zs - 1e-9:
                sp = s.where_late(t, e, pad, late)
                assert math.dist(sp.pos[:2], pad) < 1e-9
                t += 0.25
            # then out to the waiting point, at rest there by te + late; it never passes it
            sp = s.where_late(te + late - 1e-6, e, pad, late)
            assert sp.phase in (cv.TAKEOFF, cv.WAIT) and math.dist(sp.pos[:2], tm.entry_xy) < 1e-3
            # it leaves when the plan says or once it is there, and holds slot 1 before slot 1 moves
            es = s.enter_start_late(e, late)
            assert es == pytest.approx(max(s.enter_start(e), te + late))
            assert es + tm.enter_s <= te + lim + tm.enter_s + 1e-9      # te + lim is the latest it may leave
            j = e + 1
            move = s.clock.step_time(j) + s.phases(j)[0]
            for tt in np.arange(es + tm.enter_s, move + 1e-9, 0.25):
                a, b = s.where_late(tt, e, pad, late), s.where(tt, e, pad)
                assert a.phase == b.phase == cv.STATION and math.dist(a.pos, b.pos) < 1e-6
            # no jump in what it is asked for: at most v_max a tick, as the plan's own legs
            for tt in np.arange(s.takeoff_at(e) + late, move, 0.05):
                p = s.where_late(tt, e, pad, late).pos
                if prev is not None:
                    assert math.dist(p, prev) <= max(inp.v_max_mps, inp.climb_max_mps) * 0.05 + 1e-6
                prev = p


def test_apron_path_is_the_distance_to_the_rest_of_the_way_out():
    s = _schedule()
    w = s.tm.entry_xy
    pad = next(iter(s.pads.values()))
    assert s.apron_path_m(pad, pad) == pytest.approx(0.0)
    assert s.apron_path_m(w, pad) == pytest.approx(math.dist(w, pad))
    # a take-off whose way out passes over this pad is not clear of it, wherever it is now
    far = (pad[0] - (w[0] - pad[0]), pad[1] - (w[1] - pad[1]))
    assert s.apron_path_m(far, pad) == pytest.approx(0.0, abs=1e-9)


def test_the_run_s_first_launch_as_late_as_in_uavsim_keeps_the_apron_apart_in_the_twin():
    """The fifth review's case on B08's fleet: the run's first launch 20.25 s to velocity control, the rest as
    planned. Before 07 D127 the fill at the apron's rate put the next drone's lift-off under the late drone's
    out leg."""
    sim = _sim(20.25, 160.0)
    s = sim.conveyor
    closest = math.inf
    while sim.t < sim.duration - 1e-9:
        sim.step()
        air = [v.pos for v in sim.vehicles.values() if v.alive and not v.on_ground]
        for i in range(len(air)):
            for j in range(i + 1, len(air)):
                closest = min(closest, math.dist(air[i], air[j]))
    ev = [e for e in sim.rec.events if e.get("ev", "").startswith("conveyor_")]
    held = [e for e in ev if e["ev"] == "conveyor_launch_held"]
    late = [e for e in ev if e["ev"] == "conveyor_takeoff_late"]
    missed = [e for e in ev if e["ev"] == "conveyor_turn_missed"]
    assert held and late, "the late first take-off must be seen and the next launch held"
    assert not missed, "a hold as long as uavsim's first take-off must not cost a turn"
    assert closest >= s.inp.r_safe_m + s.inp.buffer_m / 2.0, closest
