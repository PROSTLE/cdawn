"""07 D200: when no line flies at `policy.relay_spacing_fraction`, the line takes the spacing of
`policy.relay_spacing_fallback` whose line flies and covers the largest share of the width, the narrowest on a tie.
D199 took the first (narrowest) that flies: at R_COMM 50 and R_SAFE 21-24 m that was 0.85 or 0.9, whose lines cover
0.884-0.912 of the width against 0.936 at 0.95 and are cut from the mast longer each step (schedule alone, twin:
`eval_results/rsafe_loose_20261122/schedule_route_*.txt`). At R_COMM 75 and 30 m the widest covers least, so the rule
is the covered share, not "widest first"."""
from __future__ import annotations

from dataclasses import replace

import pytest

from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

SC = load_scenario("uavsim_forest_500")
EP = load_params()
WORLD = build_world(SC, 1)
MANIFEST = parse_manifest(make_manifest(SC, WORLD, len(WORLD.pads)), "<test>")
BASE = SC.num("policy.relay_spacing_fraction")
WIDER = tuple(float(f) for f in SC.get("policy.relay_spacing_fallback"))


def flying(inp):
    """(spacing, covered share) of every fallback spacing at which a line flies for `inp`'s other values."""
    out = []
    for f in WIDER:
        c = replace(inp, spacing_fraction=f)
        if fm.flies(c):
            out.append((f, fm.design(c).covered_fraction))
    return out


def chosen_by_rule(inp):
    fl = flying(inp)
    top = max(c for _, c in fl)
    return min(f for f, c in fl if c >= top - 1e-6)


@pytest.mark.parametrize("r_comm,r_safe", [(50.0, 21.0), (50.0, 22.0), (50.0, 23.0), (50.0, 24.0), (50.0, 25.0),
                                           (50.0, 26.0), (75.0, 30.0)])
def test_the_fallback_takes_the_spacing_that_covers_most(r_comm, r_safe):
    inp = fm.inputs_from_scenario(SC, MANIFEST, r_comm, r_safe, EP.t_max_battery_s)
    assert inp.spacing_fraction == chosen_by_rule(inp), flying(inp)
    assert fm.flies(inp)
    assert inp.min_sep_m == pytest.approx(r_safe + SC.num("policy.separation_buffer_m"))   # separation kept whole


@pytest.mark.parametrize("r_safe", (21.0, 22.0, 23.0, 24.0))
def test_at_r_comm_50_a_raised_r_safe_flies_the_line_that_covers_most(r_safe):
    """On D199 these flew 0.85 (21 m) or 0.9 (22-24 m): narrower, and covering less of the width."""
    inp = fm.inputs_from_scenario(SC, MANIFEST, 50.0, r_safe, EP.t_max_battery_s)
    ch = fm.design(inp)
    assert all(ch.covered_fraction >= c - 1e-6 for _, c in flying(inp))
    assert inp.spacing_fraction == max(WIDER)


def test_a_tie_keeps_the_narrowest():
    """At R_COMM 75 and 30 m, 0.85 and 0.9 cover the same 0.962 and 0.95 less: the narrowest of the best stays."""
    inp = fm.inputs_from_scenario(SC, MANIFEST, 75.0, 30.0, EP.t_max_battery_s)
    assert inp.spacing_fraction == min(f for f, _ in flying(inp))
    assert inp.spacing_fraction > BASE
