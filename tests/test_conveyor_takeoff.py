"""Brief B02 fifth session, the take-off (B08 review F1 and F5, 07 D105, D106).

In the organisers' simulator ArduCopter takes 7-15 s from the launch command to velocity control
(arming, then its own climb to the hand-off height). The schedule allowed none, so an entrant chased
its setpoint and reached the waiting point at 6.6-8.5 m/s, going up to 7.5 m past it towards slot 1
(closest pair 23.56 m at the gate, 26 m planned). The twin now has that one delay
(`vehicle.takeoff`); these tests show the schedule accounting for it and the entrant able to stop.
Evidence: eval_results/b02_worker5_20261117/ (`takeoff_twin.py`: before 7.86 m past and 23.42 m in
the twin, after 1.24 m and 25.31 m).
"""

from __future__ import annotations

import math

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import formation as fm
from cdawn.eval import batch

PAST_M = 2.0      # the nine B08 take-offs that tracked their leg went at most 1.52 m past it (uavsim)


def _sim(arm_s: float | None = None, duration: float = 760.0):
    job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 8,
           "params": {"R_COMM": 100.0, "T_MAX_BATTERY": 10.0},
           "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": duration}},
           "log_dir": False, "use_tuned": False}
    sim = batch.make_sim(job)
    if arm_s is not None:                     # the twin's autopilot only: the schedule keeps the scenario's value
        sim.takeoff_handoff = {**sim.takeoff_handoff, "arm_to_air_s": arm_s}
    return sim


def test_the_schedule_launches_early_enough_for_the_autopilots_own_take_off():
    sim = _sim(duration=1.0)
    s = sim.conveyor
    inp = s.inp
    assert inp.arm_to_air_s > 0.0 and 0.0 < inp.takeoff_handoff_m < inp.search_agl_m
    assert s.tm.takeoff_s == pytest.approx(s.ch.takeoff_s)
    for v in sim.manifest.vehicles:
        pad = tuple(v.spawn_enu[:2])
        e = 1
        t_to = s.takeoff_at(e)
        # the autopilot's part: over the pad, up to the hand-off height, no horizontal motion
        for k in range(11):
            sp = s.where(t_to + k * inp.arm_to_air_s / 10.0 - 1e-6, e, pad)
            assert sp.phase in (cv.PAD, cv.TAKEOFF) and math.dist(sp.pos[:2], pad) < 1e-9
            assert sp.pos[2] <= inp.takeoff_handoff_m + 1e-9
        sp = s.where(t_to + inp.arm_to_air_s + 1e-6, e, pad)
        assert sp.pos[2] == pytest.approx(inp.takeoff_handoff_m, abs=1e-3)
        # at rest at the waiting point by the step time, from every pad
        a = s.where(s.clock.step_time(e) - 0.5, e, pad).pos
        b = s.where(s.clock.step_time(e), e, pad).pos
        assert math.dist(b[:2], s.tm.entry_xy) < 1e-6 and b[2] == pytest.approx(inp.search_agl_m)
        assert math.dist(a, b) / 0.5 < 1.0


@pytest.mark.parametrize("arm_s", [None, 15.1], ids=["scenario_9s", "first_arming_15s"])
def test_entrants_stop_at_the_waiting_point_in_the_twin(arm_s):
    """The B08 case (8 drones, R_COMM 100, 10 min) to the second sortie of drone 0 (B08's encounter,
    turn 9). With 15.1 s (the run's first arming in B08) on every take-off the entrant is late on its
    leg and must still stop."""
    sim = _sim(arm_s)
    s = sim.conveyor
    wp, gate = s.tm.entry_xy, s.ch.gate_xy
    ux, uy = ((gate[0] - wp[0]) / math.dist(wp, gate), (gate[1] - wp[1]) / math.dist(wp, gate))
    past: dict[tuple[str, int], float] = {}
    reached: set[tuple[str, int]] = set()
    closest = math.inf
    while sim.t < sim.duration - 1e-9:
        sim.step()
        air = []
        for n, v in sim.vehicles.items():
            ag = sim.agents[n]
            if v.alive and not v.on_ground:
                air.append(v.pos)
            e = ag.conv_entry
            if e is None or ag.state not in ("TAKEOFF", "ENROUTE"):
                continue
            if sim.t > s.enter_start_late(e, ag._conv_late or 0.0):
                continue                      # its entry to the line has begun (later if its take-off ran late, 07 D127)
            key = (n, e)
            if math.dist(v.pos[:2], wp) <= 3.0:
                reached.add(key)
            if key in reached:
                along = (v.pos[0] - wp[0]) * ux + (v.pos[1] - wp[1]) * uy
                if along > 0:
                    past[key] = max(past.get(key, 0.0), math.dist(v.pos[:2], wp))
        for i in range(len(air)):
            for j in range(i + 1, len(air)):
                closest = min(closest, math.dist(air[i], air[j]))
    assert len(reached) >= 9, "every turn to drone 0's second sortie reaches the waiting point"
    assert max(past.values(), default=0.0) <= PAST_M, past
    assert closest >= s.inp.r_safe_m
    assert fm.takeoff_vertical_s(s.inp) > s.inp.arm_to_air_s
