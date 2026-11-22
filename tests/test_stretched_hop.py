"""Brief B11 round 2 (07 D208, merged as 07 D210): when no conveyor line flies at the planned relay spacing
(T_MAX_BATTERY 10 min at R_COMM 50 m), the line takes a wider spacing of `policy.relay_spacing_fallback`, still inside
R_COMM (`fit_spacing`'s rule, 07 D199, D200), so a run at that limit starts and a live drop to it gets a successor line.
A case that flies as planned is not changed."""
from __future__ import annotations

from dataclasses import replace

import pytest

from cdawn.autonomy import formation as fm
from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.config import load_scenario, parse_manifest
from cdawn.server.app import console_run
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world


@pytest.fixture(scope="module")
def world():
    sc = load_scenario("uavsim_forest_500")
    w = build_world(sc, 1)
    return sc, parse_manifest(make_manifest(sc, w, len(w.pads)), "<test>")


def test_t_max_10_at_r_comm_50_gets_a_stretched_line(world):
    sc, man = world
    inp0 = replace(fm.inputs_from_scenario(sc, man, 50.0, 20.0, 600.0),      # the planned spacing, before the fallback
                   spacing_fraction=sc.num("policy.relay_spacing_fraction"))
    assert not fm.design(inp0).feasible                     # the planned spacing has no line (brief B11 fix 2)
    inp, ch = fm.design_fit(inp0)
    assert ch.feasible
    assert inp0.spacing_fraction < inp.spacing_fraction <= max(sc.get("policy.relay_spacing_fallback"))
    assert ch.max_hop_m <= inp.r_comm_m                     # every hop inside the radio range
    assert inp.min_sep_m == inp0.min_sep_m                  # the separation planned for is unchanged


def test_a_line_that_fits_is_not_stretched(world):
    sc, man = world
    inp0 = fm.inputs_from_scenario(sc, man, 50.0, 20.0, 1200.0)
    inp, ch = fm.design_fit(inp0)
    assert inp is inp0 and ch == fm.design(inp0)


def test_the_console_starts_a_t_max_10_run():
    run = console_run({"scenario": "uavsim_forest_500", "seed": 1,
                       "params": {"R_COMM": 50, "R_SAFE": 20, "T_MAX_BATTERY": 10}})
    assert run["fleet"] > 0


def test_a_live_drop_to_10_min_gets_a_successor(world):
    sc, man = world
    s = schedule_from_scenario(sc, man, 50.0, 20.0, 1200.0, 20)
    u = s.with_tmax(300.0, 600.0)
    assert u.successor is not None
    assert u.successor.inp.t_max_s == 600.0 and u.successor.inp.spacing_fraction > s.inp.spacing_fraction
