"""Brief B02 Part 2, gate item 2 (07 D88): clock slots (cdawn/autonomy/conveyor.py, 07 D92) in the
protocol harness in metres (cdawn/eval/conveyor_harness.py).

The default suite flies six of the gate's cases at 0 % and 100 % beacon loss
(clock slots use no message for a scheduled move, so these bracket the rest); the whole matrix (every
case at 0, 30, 60 and 100 %, five seeds per lossy rate) is `test_gate_item_2_full_matrix`, marked
slow, and `python tools/conveyor_gate.py --fleet cdawn.eval.conveyor_harness:clock_fleet`, whose
output is the gate's evidence (eval_results/b02_worker4_20261117/).
"""

from __future__ import annotations

import dataclasses
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.eval.conveyor_harness import World, cases, clock_fleet, matrix, run_case
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

ROOT = Path(__file__).resolve().parents[1]
SC = load_scenario("uavsim_forest_500")
EP = load_params()
WORLD_ = build_world(SC, 1)
MANIFEST = parse_manifest(make_manifest(SC, WORLD_, len(WORLD_.pads)), "<test>")
W = World.build(SC, MANIFEST, EP.r_comm_m, EP.r_safe_m, EP.t_max_battery_s)
FILL_LIMIT = 3.0 * W.ch.n_slots * W.ch.period_s


def schedule(world: World = W) -> cv.Schedule:
    return clock_fleet(world).pilots[0].s


# ---------------------------------------------------------------------------------------- the clock
def test_step_times_increase_and_last_step_inverts_them():
    ck = schedule().clock
    ts = [ck.step_time(j) for j in range(1, 3 * ck.n_fill)]
    assert all(b > a for a, b in zip(ts, ts[1:]))
    assert ck.step_time(1) == ck.t0
    rng = random.Random(1)
    for _ in range(500):
        t = rng.uniform(ck.t0 - 50.0, ts[-1])
        j = ck.last_step(t)
        assert (j == 0 and t < ck.t0) or (ck.step_time(j) <= t + 1e-9 < ck.step_time(j + 1))


def test_every_step_has_exactly_one_owner_with_no_message():
    """Each drone computes the owner of a step from the manifest alone; the turns it computes for
    itself never coincide with another drone's (two pad drones never launch on one step)."""
    r = schedule().roster
    mine = {s: set() for s in r.sysids}
    for s in r.sysids:
        g = r.turns(s)
        for _ in range(50):
            mine[s].add(next(g))
    for j in range(1, 50 * len(r.sysids)):
        assert sum(j in v for v in mine.values()) == 1
        assert j in mine[r.owner(j)]


def test_roster_turnaround_fits_the_battery_and_the_apron():
    """A drone is home and charged before its next turn comes round, and no sortie is planned above
    T_MAX_BATTERY."""
    s = schedule()
    for e in range(1, 3 * len(s.roster.sysids)):
        nxt = s.next_entry(s.roster.owner(e), s.ready_at(e), after=e)
        assert nxt == e + len(s.roster.sysids)
        down = s.descent_start(e) + fm.leg_time(s.zr, s.descent, s.inp.a_max_mps2)
        assert down - s.takeoff_at(e) <= s.inp.t_max_s + 1e-6


def test_slot_coordinate_follows_the_clock():
    s = schedule()
    ck, n = s.clock, s.ch.n_slots
    for e in (1, n, n + 3):
        assert s.slot_q(ck.step_time(e) + 1.0, e) == 1.0
        for k in range(1, n):
            tj = ck.step_time(e + k)
            c, sl = s.phases(e + k)                     # a fill step: no phase 1, the faster slide (07 D116)
            assert (c, sl) == ((0.0, s.tm.fill_slide_s) if e + k <= ck.n_fill else (s.tm.climb_s, s.tm.slide_s))
            if c:
                assert s.slot_q(tj + c / 2.0, e) == pytest.approx(k)                    # phase 1: nobody slides
            assert s.slot_q(tj + c + sl / 2.0, e) == pytest.approx(k + 0.5)
            assert s.slot_q(tj + c + sl + 1e-6, e) == pytest.approx(k + 1)
        assert s.slot_q(ck.step_time(e + n) + 0.1, e) is None                           # it leaves


def test_where_is_continuous_and_never_faster_than_the_vehicle():
    """The setpoint a drone follows is a continuous path flown within v_max and the climb and
    descent limits: a drone that keeps up with it is exactly on the schedule."""
    s = schedule()
    e = s.ch.n_slots + 2
    pad = W.pads[s.roster.owner(e)]
    t, end, dt = s.takeoff_at(e) - 5.0, s.descent_start(e) + fm.leg_time(s.zr, s.descent, s.inp.a_max_mps2) + 5.0, 0.1
    prev = s.where(t, e, pad).pos
    while t < end:
        t += dt
        p = s.where(t, e, pad).pos
        h = ((p[0] - prev[0]) ** 2 + (p[1] - prev[1]) ** 2) ** 0.5 / dt
        v = (p[2] - prev[2]) / dt
        assert h <= s.inp.v_max_mps * (1 + 1e-6) + 1e-6, (t, h)
        assert -s.descent - 1e-6 <= v <= s.inp.climb_max_mps + 1e-6, (t, v)
        prev = p


# ---------------------------------------------------------------------------------------- gate item 2
SLICE = ["fill", f"lost_slot_{W.ch.n_slots // 2}", "lost_during_step", "two_lost_adjacent", "radio_off",
         "radio_off_on_pad"]


@pytest.mark.parametrize("drop", [0.0, 1.0])
@pytest.mark.parametrize("case", SLICE)
def test_gate_item_2_slice(case, drop):
    r = run_case(W, clock_fleet, case, drop, 1, FILL_LIMIT)
    assert r.full_at_s is not None, "the chain never filled"
    assert r.breach_ticks == 0, (r.min_pair_m, r.first_breach, r.breach_kind)
    assert r.min_pair_m >= W.min_sep - fm.TOL_M
    assert r.doubled_after_settling == 0
    assert r.longest_sortie_s <= W.inp.t_max_s


def test_slice_names_are_cases():
    assert set(SLICE) <= set(cases(W.ch.n_slots))


@pytest.mark.slow
@pytest.mark.skipif(not os.environ.get("CDAWN_SLOW"), reason="set CDAWN_SLOW=1: the whole gate matrix (minutes)")
def test_gate_item_2_full_matrix(tmp_path):
    out = tmp_path / "gate"
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "conveyor_gate.py"), "--fleet",
                        "cdawn.eval.conveyor_harness:clock_fleet", "--out", str(out)], cwd=ROOT,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-4000:]
    assert len(matrix(W.ch.n_slots)) == sum(1 for _ in open(out.with_suffix(".jsonl")))


# ---------------------------------------------------------------------------------------- step 1 (07 D111)
@pytest.mark.parametrize("case", ["tmax_drop_fill", "tmax_drop_rotation"])
def test_a_live_tmax_drop_keeps_separation_and_never_lengthens_a_sortie(case):
    """Brief B02 fifth session, step 1: every drone sees the drop at once (its battery) and builds the same
    schedule; the line shortens, drones beyond it leave one per pause step, oldest first."""
    from cdawn.eval.conveyor_harness import run_change_case
    res = run_change_case(W, clock_fleet, case, 0.0, 1, FILL_LIMIT)
    assert res.passed, (res.first_breach, res.over_limit, res.longer_than_planned)
    assert res.min_pair_m >= W.min_sep - fm.TOL_M
    # the line shortens, or (07 D117) unwinds completely at the apron's rate when that leaves fewer sorties
    # over the new limit: in rotation the drones near the far end have flown more than it already
    assert res.n_line is not None and 0 <= res.n_line < W.ch.n_slots
    if case == "tmax_drop_fill":
        assert res.pauses == 0 and res.tolerated == 0          # a drop during the fill is honoured in full


@pytest.mark.parametrize("case", ["rcomm_100_to_75", "rsafe_20_to_25"])
def test_a_geometry_change_unwinds_the_old_line_before_the_new_one_launches(case):
    """From R_COMM 100 (the R_COMM change is defined from it). At R_COMM 50 an R_SAFE of 25 leaves no line:
    the old one unwinds and nobody relaunches (eval_results/b02_worker5_20261117/step1_gate.md)."""
    from cdawn.eval.conveyor_harness import run_geometry_case
    w100 = World.build(SC, MANIFEST, 100.0, EP.r_safe_m, EP.t_max_battery_s)
    lim = 3.0 * w100.ch.n_slots * w100.ch.period_s
    res = run_geometry_case(w100, clock_fleet, case, 0.0, 1, lim, SC.num("policy.change_effect_s"))
    assert res.passed, res.first_breach
    assert res.gap_s is not None and res.new_line_whole_s is not None
    assert res.min_pair_new_line_m >= w100.inp.buffer_m + w100.inp.r_safe_m + (5.0 if case == "rsafe_20_to_25" else 0.0) - fm.TOL_M


def test_a_tmax_drop_is_the_same_schedule_on_every_drone_and_a_rise_keeps_the_flights_in_the_air():
    s = schedule()
    t = s.clock.step_time(s.ch.n_slots + 3) + 7.0
    a, b = s.with_tmax(t, 0.75 * s.inp.t_max_s), s.with_tmax(t, 0.75 * s.inp.t_max_s)
    assert a.changes == b.changes and a.pause_exit == b.pause_exit
    assert all(a.where(t + k, e, (0.0, 0.0)) == b.where(t + k, e, (0.0, 0.0))
               for e in range(1, 3 * s.ch.n_slots) for k in (0.0, 100.0, 900.0))
    # W9.2 F5 (07 D240): a rise no longer changes nothing: no launch from its effect step on, every flight before it
    # as it was, and the line for the longer limit after it (when one flies)
    up = s.with_tmax(t, 1.1 * s.inp.t_max_s)
    assert up is s or (up.last_entry == up.changes[-1][3] - 1 and up.successor.inp.t_max_s == 1.1 * s.inp.t_max_s
                       and all(up.takeoff_at(j) == s.takeoff_at(j) for j in range(1, up.changes[-1][3])))
    J = a.changes[-1][3]
    assert all(not a.launches_on(j) for j in a.pause_exit) and min(a.pause_exit) == J
    assert all(a.takeoff_at(j) == s.takeoff_at(j) for j in range(1, J))   # the past is not rewritten


# ---------------------------------------------------------------------------------------- step 2 (07 D114)
def test_the_end_rule_unwinds_from_the_far_end_and_lands_everyone_with_no_longer_sortie():
    """Brief B02 step 2: from the end step nobody launches and the outermost drone leaves on every step
    (pause steps); in the harness every pair stays R_SAFE + buffer apart, every drone ends on its pad, and
    no sortie is longer than rotation's."""
    from cdawn.autonomy.conveyor import ClockPilot, Schedule
    from cdawn.eval.conveyor_harness import Harness
    sysids = sorted(W.pads)[: W.ch.n_slots + 6]
    base = Schedule.build(W.ch, W.inp, W.timing, W.timing.takeoff_s, sysids, W.descent_mps, W.landing_budget_s, W.swap_s)
    t_end = base.clock.step_time(W.ch.n_slots + 4) + 5.0
    s = base.with_line_end(t_end)
    J = s.changes[-1][3]
    assert s.last_entry == J - 1 and all(not s.launches_on(j) for j in range(J, J + 3 * W.ch.n_slots))
    exits = sorted((s.exit_step(e), -s.slides(e, J - 1)) for e in range(J - W.ch.n_slots, J))
    assert [x[0] for x in exits] == list(range(J, J + W.ch.n_slots))          # one a step
    assert [x[1] for x in exits] == sorted(x[1] for x in exits)               # outermost first
    for e in range(J - W.ch.n_slots, J):            # 07 D262: the end flies D117's unwind, never later than the clock
        assert s.exit_step(e) == base.exit_step(e) and s.sortie_s(e) <= base.sortie_s(e) + 1e-6
        assert s.clock.step_time(s.exit_step(e)) <= base.clock.step_time(base.exit_step(e)) + 1e-6
    pilots = [ClockPilot(i, W.pads[i], s, heard_max_age_s=W.beacon_s) for i in sysids]
    h = Harness(W, pilots, seed=1, drop=0.3)
    h.run_until(s.last_landing_s() + 30.0)
    assert h.rep.breach_ticks == 0 and h.rep.min_pair_m >= W.min_sep - fm.TOL_M
    assert not h.flying() and all(b.pos[2] == 0.0 for b in h.bodies.values())
    assert h.rep.longest_sortie_s <= W.ch.sortie_s + 1e-6


# ------------------------------------------------------------------ the entry and the mast (step 3, 07 D115)
def _mast_routes(s: cv.Schedule, pads: dict, mast: tuple, r: float, j: int, dt: float = 0.5) -> tuple[float, float]:
    """(share of airborne drones with a route to the mast, planned closest pair) over step j, from the
    schedule alone (links at most `r` in 3D, the mast at its antenna height)."""
    import math
    n = s.ch.n_slots
    entries = range(max(1, j - n - 2), j + 2)
    t0, t1 = s.clock.step_time(j), s.clock.step_time(j + 1)
    shares, closest, t = [], math.inf, t0
    while t < t1:
        pos = [p for p in (s.where(t, e, pads[s.roster.owner(e)]).pos for e in entries) if p[2] > 0.3]
        for a in range(len(pos)):
            for b in range(a + 1, len(pos)):
                closest = min(closest, math.dist(pos[a], pos[b]))
        seen, todo = set(), [mast]
        while todo:
            x = todo.pop()
            for i, p in enumerate(pos):
                if i not in seen and math.dist(x, p) <= r:
                    seen.add(i)
                    todo.append(p)
        shares.append(len(seen) / max(len(pos), 1))
        t += dt
    return sum(shares) / len(shares), closest


def test_the_entrant_follows_the_gate_drone_in_keeping_separation_and_the_mast_link():
    """At R_COMM 50 the gate drone passes out of the mast's range in the middle of its slide (brief B02
    step 3). The entrant now leaves its waiting point before the slide ends, never later than before and
    by at most the slide; over a sweep of steps the schedule keeps every pair R_SAFE + buffer apart and
    keeps more airborne drones routed to the mast than entering after the slide did."""
    r = 50.0
    w50 = World.build(SC, MANIFEST, r, EP.r_safe_m, EP.t_max_battery_s)
    tm = w50.timing
    assert len(tm.enter_lead_w) == fm.SWEEP_SAMPLES and tm.enter_lead_s == min(tm.enter_lead_w)
    assert 0.0 < tm.enter_lead_s <= max(tm.enter_lead_w) <= tm.slide_s
    sysids = sorted(w50.pads)[: w50.ch.fleet_needed]
    new = cv.Schedule.build(w50.ch, w50.inp, tm, tm.takeoff_s, sysids, w50.descent_mps, w50.landing_budget_s, w50.swap_s)
    old = cv.Schedule.build(w50.ch, w50.inp, dataclasses.replace(tm, enter_lead_s=0.0, enter_lead_w=()), tm.takeoff_s, sysids,
                            w50.descent_mps, w50.landing_budget_s, w50.swap_s)
    mast = (*w50.inp.gcs_xy, SC.num("comms.gcs_antenna_m"))
    j0 = new.clock.n_fill + 1
    got, before = [], []
    for j in range(j0, j0 + 6):
        end = new.clock.step_time(j) + tm.climb_s + tm.slide_s
        assert end - tm.slide_s - 1e-9 <= new.enter_start(j) <= end - tm.enter_lead_s + 1e-9
        assert old.enter_start(j) == pytest.approx(end)
        share, closest = _mast_routes(new, w50.pads, mast, r, j)
        assert closest >= w50.inp.min_sep_m - fm.TOL_M, (j, closest)
        got.append(share)
        before.append(_mast_routes(old, w50.pads, mast, r, j)[0])
    assert sum(got) > sum(before) + 0.5, (got, before)


def test_a_drop_just_after_a_fast_fill_unwinds_at_the_apron_rate_and_honours_every_sortie():
    """07 D117. After the fast fill (07 D116) the airborne drones are close in age; one exit a period lands
    too few of them in time after a drop to 75 %. The schedule unwinds the whole line instead, oldest first,
    every leaver home at once and down on arrival; arrivals over the apron at least a landing budget apart
    (any pad); no planned sortie over the new limit; a successor line for the new limit after the last
    landing, with the same end."""
    w100 = World.build(SC, MANIFEST, 100.0, EP.r_safe_m, EP.t_max_battery_s)
    s = schedule(w100)
    t_c = s.sweep_t0 + 5.0                              # the chain has just become whole
    new = s.with_tmax(t_c, 0.75 * s.inp.t_max_s)
    kind, J, n2 = new.changes[-1][0], new.changes[-1][3], new.changes[-1][4]
    assert kind == "t_max_unwind" and n2 == 0 and new.last_entry == J - 1
    air = [e for e in range(1, J) if s.exit_step(e) >= J]
    assert len(air) >= s.ch.n_slots and not any(new.overruns(e) for e in air)
    steps = sorted(new.exit_step(e) for e in air)
    assert steps == list(range(J, J + len(air))) and set(steps) <= new.fast
    order = sorted(air, key=new.exit_step)
    assert [new.exit_q(e) for e in order] == sorted((new.exit_q(e) for e in air), reverse=True)   # far end first
    for a, b in zip(order, order[1:]):
        ta, tb = new.clock.step_time(new.exit_step(a)), new.clock.step_time(new.exit_step(b))
        go_a, xy_a, _ = new._fast_home(ta, new.exit_q(a))              # 07 D183: home from where it stopped
        go_b, xy_b, _ = new._fast_home(tb, new.exit_q(b))
        late_a = go_a + new._legs(xy_a)[1]
        early_b = go_b + new._legs(xy_b)[0]
        assert early_b >= late_a + new.landing_budget - 1e-6
    assert new.successor is not None and new.successor.clock.t0 - new.successor.tm.takeoff_s >= new.last_landing_s() - 1e-6
    assert new.successor.line_end_t == s.line_end_t

    # at R_COMM 50 (15 slots) the youngest's planned sortie ends 1.1 s past T - reserve (the spacing assumes
    # the farthest and the nearest pad, as any drone may fly a turn); still fewer than the partial replan
    s50 = schedule()
    J50 = s50.effect_step(s50.sweep_t0 + 5.0)
    air50 = [e for e in range(1, J50) if s50.exit_step(e) >= J50]
    un = s50.with_tmax(s50.sweep_t0 + 5.0, 0.75 * s50.inp.t_max_s)
    assert un.changes[-1][0] == "t_max_unwind" and sum(un.overruns(e) for e in air50) <= 1
    assert max(un.sortie_s(e) for e in air50) <= 0.75 * s50.inp.t_max_s
