"""07 D201: a drone the GCS switched off (the control panel, 07 D145) never launches again, so its turns inside T_eff
are handed over at once, not left to take off empty. Fault-recovery step 2 (`eval_results/fault_recovery_20261122/`):
a drone switched off on its pad left its next turn to nobody, and the hole rode out from the gate cutting every drone
beyond it off the mast (twin, R_COMM 50: 3338-5725 drone-seconds with no route over the undisturbed flight)."""
from __future__ import annotations

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.eval.conveyor_harness import World
from cdawn.twin.sim import Simulation, make_manifest
from cdawn.twin.world import build_world


@pytest.fixture(scope="module")
def world50():
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<test>")
    return World.build(sc, man, 50.0, ep.r_safe_m, ep.t_max_battery_s)


def _sched(W, n_line, n_fleet):
    sysids = sorted(W.pads)[:n_fleet]
    s = cv.Schedule.build(W.ch, W.inp, W.timing, W.timing.takeoff_s, sysids[:n_line], W.descent_mps,
                          W.landing_budget_s, W.swap_s)
    s.t_eff = W.t_eff_s
    return s, sysids


def test_keeper_hands_a_switched_off_drones_turn_inside_t_eff(world50):
    s, sysids = _sched(world50, len(world50.pads) - 1, len(world50.pads))
    t = 600.0
    j = s.effect_step(t + 60.0)                          # a turn about a minute ahead: well inside T_eff
    while not s.launches_on(j):
        j += 1
    tk = s.takeoff_at(j)
    assert t < tk < t + s.t_eff
    gone = s.roster.owner(j)
    movable = {s.tag: set(sysids)}
    fit = set(sysids) - {gone}
    # not switched off (only judged lost): D99 keeps the turn inside T_eff, it may still launch on an old roster
    k0 = cv.TurnKeeper(s, s.t_eff)
    assert not any(jj == j for (_t, _g, jj, _a, _b) in k0.update(t, sysids, fit, movable))
    # switched off by the GCS: handed over now, to a drone that is free by the take-off and has no turn of its own then
    k = cv.TurnKeeper(s, s.t_eff)
    made = k.update(t, sysids, fit, movable, gone={gone}, lead_s=10.0)
    moved = [(a, b) for (_t, _g, jj, a, b) in made if jj == j]
    assert len(moved) == 1 and moved[0][0] == gone and moved[0][1] in fit, (
        f"turn {j} (take-off {tk:.1f} s) of switched-off drone {gone} not handed: {made}")
    new = moved[0][1]
    v = k.view(s)
    assert v.owner(j) == new and s.may_launch(j, t)    # the new owner launches on this roster (D99's launch rule)
    assert not any(s.launches_on(j2) and v.owner(j2) == new and s.takeoff_at(j) < s.takeoff_at(j2) < s.ready_at(j)
                   for j2 in range(j + 1, j + 60)), "the new owner holds another turn before it is ready again"
    # never inside the lead: a turn about to launch stays where it is
    k2 = cv.TurnKeeper(s, s.t_eff)
    assert not any(jj == j for (_t, _g, jj, _a, _b) in k2.update(tk - 5.0, sysids, fit, movable, gone={gone},
                                                               lead_s=10.0))


def test_a_drone_switched_off_on_its_pad_has_its_next_turn_flown():
    s = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   fleet=20, params_override={"R_COMM": 50.0}, use_tuned=False)
    while s.t < 150.0:
        s.step()
    sch = s.conveyor
    pads = [(sch.takeoff_at(ag.conv_entry), n, ag.conv_entry) for n, ag in s.agents.items()
            if s.vehicles[n].on_ground and s.vehicles[n].status == "ok" and ag.conv_entry is not None
            and sch.takeoff_at(ag.conv_entry) > s.t + 30.0]
    tk, name, j = min(pads)
    assert tk < s.t + float(s.sc.num("policy.change_effect_s"))
    s.fail_uav(name)                                     # the panel's switch off (cdawn/server/app.py)
    while s.t < tk + 30.0:
        s.step()
    flown = [e for e in s.rec.events if e.get("ev") == "conveyor_entry" and e.get("entry") == j]
    assert flown and flown[0]["drone"] != name, (
        f"{name} switched off on its pad at 150 s: its turn {j} (take-off {tk:.1f} s) was flown by nobody")
    assert s.min_sep >= s.live.r_safe_m
