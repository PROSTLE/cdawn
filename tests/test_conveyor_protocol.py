"""Brief B02 Part 2, gate item 2 (07 D88): clock slots (cdawn/autonomy/conveyor.py, 07 D92) in the
protocol harness in metres (cdawn/eval/conveyor_harness.py).

The default suite flies six of the gate's cases at 0 % and 100 % beacon loss
(clock slots use no message for a scheduled move, so these bracket the rest); the whole matrix (every
case at 0, 30, 60 and 100 %, five seeds per lossy rate) is `test_gate_item_2_full_matrix`, marked
slow, and `python tools/conveyor_gate.py --fleet cdawn.eval.conveyor_harness:clock_fleet`, whose
output is the gate's evidence (eval_results/b02_worker4_20261117/).
"""

from __future__ import annotations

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
            assert s.slot_q(tj + s.tm.climb_s / 2.0, e) == pytest.approx(k)           # phase 1: nobody slides
            assert s.slot_q(tj + s.tm.climb_s + s.tm.slide_s / 2.0, e) == pytest.approx(k + 0.5)
            assert s.slot_q(tj + s.tm.climb_s + s.tm.slide_s + 1e-6, e) == pytest.approx(k + 1)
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
