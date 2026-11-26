"""07 D205 (fault recovery step 3): a switched-off drone's turn that no drone can take is skipped. The line holds at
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
    assert s.with_skip(j) is s                                    # the same step once
    assert base.with_skip(base.last_entry + 1) is base            # not where nobody launches anyway
    # 07 D242 (was refused, 07 D205): a second skip while the first still shortens the line, and a fill step
    s2 = s.with_skip(j + 1)
    assert s2 is not s and s2.skips == (j, j + 1) and s2.n_line(j + 1) == W.ch.n_slots - 2
    f = base.with_skip(2)
    assert f is not base and f.pause_exit[2] is None and not f.launches_on(2)     # nobody leaves on a fill step
    # with a drop in force (the line a T_MAX_BATTERY drop keeps, two slots shorter from step J): refused
    n, J = W.ch.n_slots, j - 2
    up = [e for e in range(max(1, J - 2 * n), J) if base.exit_step(e) >= J]
    d = base._replan(J, n - 2, up, base.clock.step_time(J) - 1.0, base.inp.t_max_s)
    assert d.n_line(j) == n - 2 and d.with_skip(j) is d and d.with_skip(J - 3) is d


@pytest.mark.parametrize("which", ["fill", "fill_and_rotation", "rotation"])
def test_skips_on_fill_steps_and_close_together_fly_clear_and_change_no_exit(case, which):
    """07 D242: a T_MAX rise from 10 to 20 min left two fill steps of the 20-minute line two apart to drones down on
    open ground (twin, R_COMM 50 on the 1 km mirror: steps 12 and 14). Both are skipped: every drone still leaves at its
    own step and lands in its own window, the line holds slots 1 .. k with no hole, and the harness flies it with no pair
    below the separation and no sortie longer."""
    W, sysids, base, _j, _s = case
    n, nf = W.ch.n_slots, base.clock.n_fill
    steps = {"fill": (nf - 2, nf), "fill_and_rotation": (nf - 1, nf + 3), "rotation": (nf + n + 2, nf + n + 4)}[which]
    s = base
    for j in steps:
        s2 = s.with_skip(j)
        assert s2 is not s and not s2.launches_on(j)
        s = s2
    for e in range(1, s.last_entry + 1):
        if s.launches_on(e):
            assert s.exit_step(e) == base.exit_step(e) and s.descent_start(e) == pytest.approx(base.descent_start(e))
    for j in range(1, s.last_entry + n + 2):                      # late in each step: slots 1 .. k held
        t = s.clock.step_time(j) + 0.99 * (s.clock.step_time(j + 1) - s.clock.step_time(j))
        qs = sorted(q for q in (s.slot_q(t, e) for e in range(max(1, j - 2 * n), j + 1) if s.launches_on(e))
                    if q is not None)
        assert qs == [float(k) for k in range(1, len(qs) + 1)], (j, qs)
    pilots = [ClockPilot(i, W.pads[i], s, heard_max_age_s=W.beacon_s) for i in sysids]
    h = Harness(W, pilots, seed=1, drop=0.3)
    h.run_until(s.last_landing_s() + 30.0)
    assert h.rep.breach_ticks == 0 and h.rep.min_pair_m >= W.min_sep - fm.TOL_M
    assert not h.flying() and all(b.pos[2] == 0.0 for b in h.bodies.values())
    assert h.rep.longest_sortie_s <= W.ch.sortie_s + 1e-6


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


def test_a_turn_of_a_drone_down_on_open_ground_is_skipped_when_nobody_can_take_it():
    """07 D242: a drone landed on open ground (`LAND_OUT_STATES`) never launches again, like a switched-off one. With
    no drone free to take its turn the GCS makes that step a pause step, as D205 does for a switched-off drone, and
    logs why. Before, the turn took off empty and its hole rode out from the gate (twin, R_COMM 50 on the 1 km mirror,
    T_MAX 10 -> 20 min at 300 s: steps 12 and 14 of the 20-minute line, route to the mast 0.07-0.68 from 1200 to
    1900 s). Here the drone is put in LANDED_OUT on its pad (where it lands does not matter to the line)."""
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
    ag = s.agents[name]
    ag._go("LANDED_OUT", s.t, "touchdown_out")           # down on open ground for good: it never launches again
    t_step = sch.clock.step_time(j)
    while s.t < t_step + 3.0 * sch.ch.period_s:
        s.step()
    ev = s.rec.events
    skips = [e for e in ev if e.get("ev") == "conveyor_skip"]
    assert [e["step"] for e in skips] == [j], f"turn {j} of {name} not skipped"
    assert skips[0]["owner"] == name and skips[0]["why"] == "landed_out"
    assert not [e for e in ev if e.get("ev") == "conveyor_entry" and e.get("entry") == j]
    assert s.min_sep >= s.live.r_safe_m
    rows = [e for e in ev if e.get("ev") == "state" and "drones" in e and t_step + sch.ch.period_s <= e["t"]]
    topo = {round(e["t"]): set(e["connected"]) for e in ev if e.get("ev") == "topology"}
    cut = [(r["t"], n) for r in rows for n, d in r["drones"].items()
           if d.get("state") == "WORKING" and round(r["t"]) in topo and n not in topo[round(r["t"])]]
    n_work = sum(1 for r in rows for d in r["drones"].values() if d.get("state") == "WORKING")
    assert len(cut) <= 0.02 * max(1, n_work), cut[:5]


def test_the_gcs_knows_a_drone_it_sent_down_on_a_spot_and_a_turn_its_owner_is_busy_for():
    """07 D242, from the GCS's own knowledge. (1) A piece that lands on an open-ground spot out of radio range leaves
    EXCURSION, airborne, as the drone's last telemetry for good (07 D240), so the GCS took it for a drone that may
    still launch: it kept its turns and was "fit" to take others. The planner now records the drones it sent down on a
    spot (order taken, landing time past), and the GCS counts them as never launching. An order the drone never
    took, or one that lands on its pad, is not recorded. (2) A step whose owner is heard flying an earlier turn that
    keeps it on the line at that step: the owner never flies it; a drone heard on its pad might."""
    from types import SimpleNamespace as NS
    from cdawn.autonomy import residual as rs
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     params_override={"R_COMM": 50.0}, use_tuned=False)
    while sim.t < 30.0:
        sim.step()
    g = sim.gcs
    s = g.turns.s
    if g.residual is None:
        g.residual = rs.Planner.from_scenario(SC.with_overrides({"policy": {"mode": "conveyor", "residual": True}}))
    p = g.residual
    p._sched = s                                          # no new schedule to react to
    names = sorted(g.fleet, key=lambda n: g.fleet[n].sysid)
    a, b, c = (g.fleet[n] for n in names[-3:])
    t_l = sim.t + 100.0
    p.routes = {7: NS(sysid=a.sysid, spot=(10.0, 20.0), t0=sim.t - 5.0, t_land=t_l),   # taken, lands on a spot
                8: NS(sysid=b.sysid, spot=(30.0, 20.0), t0=sim.t - 5.0, t_land=t_l),   # never taken (not seen)
                9: NS(sysid=c.sysid, spot=None, t0=sim.t - 5.0, t_land=t_l)}           # back on its pad
    p._seen = {7, 9}
    for f in (a, b, c):
        f.tel = dict(f.tel, on_ground=False, state="EXCURSION", t=sim.t)
    p.step(g, t_l + 1.0)
    assert p.down_out == {a.sysid: (7, (10.0, 20.0))}
    gone = g._never_launch()
    assert gone[a.sysid] == (a.name, "landed_out") and b.sysid not in gone and c.sysid not in gone
    # (2) a drone heard on the line on entry e is busy for a step it owns while still there, not one after it leaves
    view = g.turns.view(s)
    n = s.ch.n_slots
    e = s.clock.n_fill + n + 1
    o = view.owner(e)
    f = next(x for x in g.fleet.values() if x.sysid == o)
    f.tel = dict(f.tel, on_ground=False, state="WORKING", conv_tag=s.tag, conv_entry=e)
    assert g._busy_on_line(s, view, e + 2, o) == (f.name, "busy_on_line")
    assert g._busy_on_line(s, view, s.exit_step(e) + 1, o) is None
    f.tel = dict(f.tel, on_ground=True, state="PAD_READY")     # missed its turn: on its pad, it may still fly a later one
    assert g._busy_on_line(s, view, e + 2, o) is None
