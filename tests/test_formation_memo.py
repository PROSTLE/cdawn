"""B05 review F2 (07 D181): what a live T_MAX_BATTERY drop computes is computed once and fast, with the same results.
- `formation.design` and `step_timing` are memoised on `repr` of their inputs and on the `_design` in use;
- `formation._entry_point` (the pruned search) gives `_entry_point_reference`'s answer;
- `Schedule.with_tmax`, `with_turn` and `land_out.plan` are memoised per schedule object (`Schedule.derived`), and a
  copy made by `__dict__.update` does not inherit the memo.
Also 07 D183 (a fast exit from an inner slot brakes before its home leg) and 07 D182 (the successor after an unwind
flies one pass once whole)."""
from __future__ import annotations

import math
from dataclasses import replace

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import formation as fm
from cdawn.autonomy import land_out
from cdawn.eval import batch


def _sim(r_comm=50.0, fleet=20):
    job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": fleet,
           "params": {"R_COMM": r_comm, "T_MAX_BATTERY": 20.0}, "overrides": {"policy": {"mode": "conveyor"}},
           "log_dir": None, "use_tuned": False}
    return batch.make_sim(job)


@pytest.fixture(scope="module")
def s50():
    return _sim().conveyor


def test_design_memo_keys_on_repr_and_on_the_design_in_use(s50):
    inp = replace(s50.inp, t_max_s=900.0)
    a = fm.design(inp)
    assert fm.design(replace(s50.inp, t_max_s=900.0)) is a           # the same question: the same answer object
    assert fm.design(replace(s50.inp, t_max_s=900)) is not a          # an int is another key (its repr differs)
    keep = fm._design
    fm._design = fm._design_classic
    try:
        c = fm.design(inp)
    finally:
        fm._design = keep
    assert c is not a and not c.split and a.split                     # the swapped design is not answered from the memo
    assert fm.step_timing(a, inp) is fm.step_timing(a, inp)


@pytest.mark.parametrize("r_comm,t_max", [(50.0, 1200.0), (50.0, 900.0), (75.0, 900.0), (100.0, 900.0),
                                          (100.0, 600.0), (50.0, 600.0)])
def test_the_pruned_entry_search_gives_the_reference_answer(s50, r_comm, t_max, monkeypatch):
    """Every geometry `design` asks about (each line length and shape it tries), answered by both searches."""
    asked = []
    real = fm._entry_point
    monkeypatch.setattr(fm, "_entry_point", lambda ch, inp: asked.append((ch, inp)) or real(ch, inp))
    fm._entry_point_cached.cache_clear()
    fm._design_memo.cache_clear()
    fm._step_timing_memo.cache_clear()
    fm.design(replace(s50.inp, r_comm_m=r_comm, t_max_s=t_max))
    assert asked
    for ch, inp in asked:
        assert real(ch, inp) == fm._entry_point_reference(ch, inp)


def test_with_tmax_is_computed_once_per_schedule_and_arguments(s50):
    calls = []
    real = cv.Schedule._with_tmax

    def spy(self, *a):
        calls.append(a)
        return real(self, *a)
    cv.Schedule._with_tmax = spy
    try:
        a = s50.with_tmax(1250.2, 900.0)
        b = s50.with_tmax(1250.2, 900.0)
        c = s50.with_tmax(1250.2, 900.0000000000001)
    finally:
        cv.Schedule._with_tmax = real
    assert a is b and c is not a and len(calls) == 2
    drop_tmax = lambda ch: [x[:2] + x[3:] for x in ch]               # noqa: E731  the log keeps the raw limit
    assert drop_tmax(a.changes) == drop_tmax(c.changes) and a.successor.clock.t0 == c.successor.clock.t0


def test_a_copy_does_not_inherit_the_memo(s50):
    a = s50.with_tmax(1250.2, 900.0)
    t = s50.with_turn(700.0)
    if t is s50:
        pytest.skip("no turn allowed at 700 s on this line")
    assert t.with_tmax(1250.2, 900.0) is not a                       # its own memo, not its parent's
    assert t.with_turn(700.0) is t


def test_land_out_plan_once_per_schedule_and_pads(s50):
    new = s50.with_tmax(1250.2, 900.0)
    J = new.changes[-1][3]
    owner = lambda k: new.pads.get(new.roster.owner(k))               # noqa: E731
    a = land_out.plan(new, J, owner, 1250.2)
    b = land_out.plan(new, J, owner, 1250.2)
    assert a == b and a is not b                                      # a fresh dict each time, the same routes
    other = land_out.plan(new, J, lambda k: None, 1250.2)            # other pads: another key
    assert other == {}


def test_a_fast_inner_exit_brakes_before_its_home_leg(s50):
    new = s50.with_tmax(1250.2, 900.0)
    fast = sorted(new.fast)
    inner = [(j, e) for j, e in new.pause_exit.items() if j in new.fast and new.exit_q(e) < new.ch.n_slots - 1e-9]
    assert fast and inner
    a = new.inp.a_max_mps2
    braked = 0
    for j, e in inner:
        pad = new.pads.get(new.roster.owner(e)) or new.inp.pads_xy[0]
        tl = new.clock.step_time(j)
        go, start, brake = new._fast_home(tl, new.exit_q(e))
        if brake is None:                                             # at rest at the top (the sweep held): no brake
            assert go == pytest.approx(tl + new.tm.climb_s)
            continue
        braked += 1
        t1, xy, _, v = brake
        assert go == pytest.approx(t1 + v / a)
        assert math.dist(xy, start) == pytest.approx(v * v / (2 * a))
        p = lambda t: new.where(t, e, pad).pos                        # noqa: E731
        for t in (t1, go):                                            # continuous where one part hands to the next
            assert math.dist(p(t - 1e-4), p(t + 1e-4)) < 0.01
        sp = [math.dist(p(go - 0.05), p(go)) / 0.05, math.dist(p(go), p(go + 0.05)) / 0.05]
        assert max(sp) < 0.2                                          # at rest when the home leg starts
        assert new.where(go + 1.0, e, pad).phase == cv.HOME
        assert new.descent_start(e) >= new.arrives_home_s(e, pad) - 1e-6
    assert braked


def test_the_successor_flies_one_pass_once_whole(s50):
    s = s50.with_line_end(1919.74) if s50.line_end_t is None else s50
    new = s.with_tmax(1250.2, 900.0)
    succ = new.successor
    assert succ is not None and succ.line_end_t >= succ.sweep_t0 + succ.ch.pass_s - 1e-6
    assert succ.line_end_t >= s.line_end_t
    J = succ.clock.last_step(succ.line_end_t - 1e-9) + 1
    assert any(succ.launches_on(k) for k in range(1, J))              # it launches before its end
