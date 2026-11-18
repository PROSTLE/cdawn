"""Brief B02 sixth session (07 D128): the analyser's landing pattern keeps one lander at a time over the apron.

When the analyser had a returning drone hold over its own pad on the return layer until a later step (`_period`'s
"wait for step n" branch), the next leaver arrived over the next pad, 6 m away, while the first was still holding
or descending: gate item 2's `rotations` case (no loss, no failure) broke R_SAFE on the apron at 11.43 m with the
scenario's 45 s landing budget at R_COMM 80, T_MAX_BATTERY 20 min, and at 7.67 m with a 38 s budget at R_COMM 50
(`eval_results/b02_worker6_20261118/hold_gate2_45.txt`, `budget_gate2_probe.txt`).
"""

from __future__ import annotations

import math

import pytest

from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.eval.conveyor_harness import World, clock_fleet, run_case
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500")
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")


def _inp(budget: float, r_comm: float, t_max_min: float) -> fm.ChainInputs:
    sc = SC.with_overrides({"apron": {"landing_budget_s": budget}})
    return fm.inputs_from_scenario(sc, MAN, r_comm, EP.r_safe_m, t_max_min * 60.0)


@pytest.mark.parametrize("d", [5.0, 40.0, 300.0])
@pytest.mark.parametrize("a", [1.5, 4.0, math.inf])
def test_leg_time_to_inverts_leg_pos(d, a):
    v = 10.0
    for k in range(51):
        tau = fm.leg_time(d, v, a) * k / 50.0
        s = fm.leg_pos(d, v, a, tau)
        assert fm.leg_time_to(d, v, a, s) == pytest.approx(tau, abs=1e-6)


@pytest.mark.parametrize("budget", [36.5, 38.0, 45.0])
@pytest.mark.parametrize("r_comm", [50.0, 60.0, 75.0, 80.0, 90.0, 100.0, 110.0])
@pytest.mark.parametrize("t_max_min", [12.0, 15.0, 20.0])
def test_the_next_leaver_reaches_the_apron_only_after_the_lander_is_a_separation_down(budget, r_comm, t_max_min):
    inp = _inp(budget, r_comm, t_max_min)
    ch = fm.design(inp)
    if not ch.feasible:
        return
    reach, clear = fm._apron_reach(inp, ch)
    assert 0.0 < clear < inp.landing_budget_s
    assert reach <= ch.time_home_s + 1e-9
    # landing start and reach measured from the same step: the next leaver is one period behind
    assert ch.landing_start_s - reach + clear <= ch.period_s + 1e-6


def test_the_scenario_s_own_lines_are_unchanged():
    """At the three ranges of the check set the rule changes nothing (the lander there lands on arrival or nearly).
    Today's line (`_design_classic`): at R_COMM 50 `design` may now return a split chain instead (07 D133), whose own
    apron margins the test above checks."""
    for r, slots, period in ((50.0, 15, 69.46), (75.0, 14, 73.83), (100.0, 13, 79.37)):
        ch = fm._design_classic(_inp(45.0, r, 20.0))
        assert ch.n_slots == slots and ch.period_s == pytest.approx(period, abs=0.01)


@pytest.mark.parametrize("point", [(45.0, 80.0, 20.0), (38.0, 50.0, 20.0)])
def test_gate_item_2_rotations_where_a_hold_broke_the_apron(point):
    budget, r, t_max_min = point
    sc = SC.with_overrides({"apron": {"landing_budget_s": budget}})
    w = World.build(sc, MAN, r, EP.r_safe_m, t_max_min * 60.0)
    res = run_case(w, clock_fleet, "rotations", 0.0, 1, 3.0 * w.ch.n_slots * w.ch.period_s)
    assert res.full_at_s is not None
    assert res.breach_ticks == 0, (res.min_pair_m, res.first_breach, res.breach_kind)
    assert res.min_pair_m >= w.min_sep - fm.TOL_M
