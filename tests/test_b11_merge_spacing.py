"""07 D210 (B11 merged onto main's 07 D199, D200): at the live R_COMM the spacing is `fit_spacing`'s (the fallback that
flies and covers most); for a line built for a higher R_COMM (07 D209) it is the narrowest on B11's finer grid, so the
fewest hops are longer than the live range. The panel's feasibility line says when the hops cannot close."""
from __future__ import annotations

import pytest

from cdawn.autonomy import formation as fm
from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.autonomy.relay import feasibility_of
from cdawn.config import load_scenario, parse_manifest
from cdawn.server.app import feasibility_line
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world


@pytest.fixture(scope="module")
def world():
    sc = load_scenario("uavsim_forest_500")
    w = build_world(sc, 1)
    return sc, parse_manifest(make_manifest(sc, w, len(w.pads)), "<test>")


def test_at_the_live_range_the_spacing_is_the_one_covering_most(world):
    sc, man = world
    s = schedule_from_scenario(sc, man, 50.0, 21.0, 1200.0)             # main's D200 case: 0.95 covers most
    assert s.inp.r_comm_m == 50.0 and s.inp.spacing_fraction == max(sc.get("policy.relay_spacing_fallback"))


@pytest.mark.parametrize("r_comm,r_safe", [(40.0, 20.0), (50.0, 27.0), (50.0, 30.0)])
def test_a_line_built_for_a_higher_range_takes_the_narrowest_spacing_that_flies(world, r_comm, r_safe):
    sc, man = world
    s = schedule_from_scenario(sc, man, r_comm, r_safe, 1200.0)
    assert s.inp.r_comm_m > r_comm
    base, step = sc.num("policy.relay_spacing_fraction"), sc.num("policy.relay_spacing_fraction_step")
    narrower = [round(base + j * step, 9) for j in range(round((s.inp.spacing_fraction - base) / step))]
    assert narrower and all(not fm.flies(fm.replace(s.inp, spacing_fraction=f)) for f in narrower)


def test_the_panel_says_when_the_hops_are_longer_than_the_live_range(world):
    sc, man = world
    s = schedule_from_scenario(sc, man, 30.0, 20.0, 1200.0)
    f = feasibility_of(s.ch, s.tm, s.inp, 20)
    assert f["built_for_r_comm_m"] > 30.0 and f["max_hop_m"] > 30.0
    line = feasibility_line(f, 30.0)
    assert "longer than the range" in line and "held connected" not in line


def test_the_panel_is_unchanged_when_the_line_is_built_for_the_live_range(world):
    sc, man = world
    s = schedule_from_scenario(sc, man, 50.0, 20.0, 1200.0)
    f = feasibility_of(s.ch, s.tm, s.inp, 20)
    assert feasibility_line(f, 50.0) == "fleet 20 at R_COMM 50 m: 87% of the area held connected, the rest searched by " \
                                        "store-and-forward"
