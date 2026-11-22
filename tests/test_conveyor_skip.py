"""07 D202 (fault recovery step 3): a switched-off drone's turn that no drone can take is skipped. The line holds at
that step: nobody launches, the drone due to leave leaves, every drone on the line holds a slot one nearer the mast,
and the far slot stays empty until those drones are out. Before, the turn took off empty and its hole rode out from
the gate, cutting every drone beyond it off the mast (twin: with the spare grounded, a drone switched off on its pad
at 500 s cost the same 3973 drone-seconds with no route as with no spare at all on `19ff025`,
`eval_results/fault_recovery_20261122/`)."""
from __future__ import annotations

import math

import pytest

from cdawn.autonomy import formation as fm
from cdawn.autonomy.conveyor import ClockPilot, Schedule
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.eval.conveyor_harness import Harness, World
from cdawn.twin.sim import Simulation, make_manifest
from cdawn.twin.world import build_world

SC = load_scenario("uavsim_forest_500")
EP = load_params()
WORLD_ = build_world(SC, 1)
MANIFEST = parse_manifest(make_manifest(SC, WORLD_, len(WORLD_.pads)), "<test>")


@pytest.fixture(scope="module", params=[50.0, 100.0])
def case(request):
    W = World.build(SC, MANIFEST, request.param, EP.r_safe_m, EP.t_max_battery_s)
    sysids = sorted(W.pads)[: W.ch.fleet_needed]
    base = Schedule.build(W.ch, W.inp, W.timing, W.timing.takeoff_s, sysids, W.descent_mps, W.landing_budget_s,
                          W.swap_s)
    base = base.with_line_end(base.clock.step_time(3 * W.ch.n_slots) + 5.0)
    j = base.clock.n_fill + W.ch.n_slots + 2                # a step in rotation, the line full
    return W, sysids, base, j, base.with_skip(j)


def test_a_skip_holds_the_line_and_changes_no_exit_or_landing(case):
    W, _, base, j, s = case
    n = W.ch.n_slots
    assert s is not base and s.skips == (j,) and not s.launches_on(j) and base.launches_on(j)
    assert all(s.launches_on(i) == base.launches_on(i) for i in range(1, s.last_entry + 1) if i != j)
    for e in range(max(1, j - n - 2), s.last_entry + 1):
        if e == j:
            continue
        assert s.exit_step(e) == base.exit_step(e)               # every drone leaves when it would have
        assert s.descent_start(e) == pytest.approx(base.descent_start(e))   # the same landing window
        assert s.sortie_s(e) <= base.sortie_s(e) + 1e-6
        if j - n <= e < j and s.exit_step(e) > j:                 # on the line at the skip: one slot nearer the mast
            assert s.exit_q(e) == base.exit_q(e) - 1
    # at the skip step nobody slides; every flown slot point is one the line itself flies
    t_mid = s.clock.step_time(j) + 0.5 * (s.clock.step_time(j + 1) - s.clock.step_time(j))
    on = [e for e in range(j - n, j) if s.slot_q(t_mid, e) is not None]
    assert on and all(s.slot_q(t_mid, e) == float(int(s.slot_q(t_mid, e))) for e in on)
    qs = sorted(s.slot_q(t_mid, e) for e in on)
    assert qs == [float(k) for k in range(1, len(qs) + 1)]       # no hole: slots 1 .. k held, the far one empty
    # once the newer entries reach the far end the line is whole again
    t_late = s.clock.step_time(j + n + 1) + 1.0
    assert sorted(q for q in (s.slot_q(t_late, e) for e in range(j - 2 * n, j + n + 2)) if q is not None) == \
        sorted(q for q in (base.slot_q(t_late, e) for e in range(j - 2 * n, j + n + 2)) if q is not None)


def test_a_skip_is_the_same_on_every_drone_and_refused_where_it_must_be(case):
    W, _, base, j, s = case
    assert base.with_skip(j) is s                                 # one object for every drone (07 D181)
    assert s.with_skip(j) is s and s.with_skip(j + 1) is s        # one skip at a time
    assert base.with_skip(2) is base                              # not during the fill
    assert base.with_skip(base.last_entry + 1) is base            # not where nobody launches anyway


def test_the_harness_flies_a_skip_with_no_pair_below_the_separation(case):
    """The line's own proof (gate item 2 in metres): every drone on the clock, every pair at every tick, here with the
    skip held by every drone from the start and the skipped step's owner on its pad throughout."""
    W, sysids, base, j, s = case
    owner = s.roster.owner(j)
    pilots = [ClockPilot(i, W.pads[i], s, heard_max_age_s=W.beacon_s) for i in sysids]
    h = Harness(W, pilots, seed=1, drop=0.3)
    h.run_until(s.last_landing_s() + 30.0)
    assert h.rep.breach_ticks == 0 and h.rep.min_pair_m >= W.min_sep - fm.TOL_M
    assert not h.flying() and all(b.pos[2] == 0.0 for b in h.bodies.values())
    assert h.rep.longest_sortie_s <= W.ch.sortie_s + 1e-6
    assert all(e != j for (e, _tag, _t) in h.pilots[owner].launches)


def test_with_the_spare_grounded_a_pad_drone_switched_off_leaves_no_hole_at_the_gate():
    s = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   fleet=20, params_override={"R_COMM": 50.0}, use_tuned=False)
    while s.t < 5.0:
        s.step()
    spare = next(n for n, ag in s.agents.items() if ag.sysid not in s.conveyor.roster.sysids)
    s.fail_uav(spare)                                    # the spare switched off on its pad: no drone to take a turn
    while s.t < 450.0:
        s.step()
    sch = s.conveyor
    pads = [(sch.takeoff_at(ag.conv_entry), n, ag.conv_entry) for n, ag in s.agents.items()
            if s.vehicles[n].on_ground and s.vehicles[n].status == "ok" and ag.conv_entry is not None
            and sch.takeoff_at(ag.conv_entry) > s.t + 30.0]
    tk, name, j = min(pads)
    s.fail_uav(name)
    t_step = sch.clock.step_time(j)
    while s.t < t_step + 3.0 * sch.ch.period_s:
        s.step()
    ev = s.rec.events
    assert [e["step"] for e in ev if e.get("ev") == "conveyor_skip"] == [j], f"turn {j} of {name} not skipped"
    assert not [e for e in ev if e.get("ev") == "conveyor_entry" and e.get("entry") == j]
    assert s.min_sep >= s.live.r_safe_m
    # from the step after the skip every drone on station has a route to the mast (no hole riding out from the gate)
    rows = [e for e in ev if e.get("ev") == "state" and "drones" in e and t_step + sch.ch.period_s <= e["t"]]
    topo = {round(e["t"]): set(e["connected"]) for e in ev if e.get("ev") == "topology"}
    cut = [(r["t"], n) for r in rows for n, d in r["drones"].items()
           if d.get("state") == "WORKING" and round(r["t"]) in topo and n not in topo[round(r["t"])]]
    assert len(cut) <= 0.02 * max(1, sum(1 for r in rows for d in r["drones"].values() if d.get("state") == "WORKING")), cut[:5]
