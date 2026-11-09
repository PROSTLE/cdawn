"""Gate 1 world checks (06 B1.4–B1.7)."""

import math

import numpy as np
import pytest

from cdawn.config import load_scenario
from cdawn.twin.world import build_world


@pytest.fixture(scope="module")
def w1k():
    return build_world(load_scenario("forest_1km"), 3)


@pytest.fixture(scope="module")
def w500():
    return build_world(load_scenario("uavsim_forest_500"), 3)


def test_deterministic(w500):
    again = build_world(load_scenario("uavsim_forest_500"), 3)
    assert again.fingerprint() == w500.fingerprint()
    other = build_world(load_scenario("uavsim_forest_500"), 4)
    assert other.fingerprint() != w500.fingerprint()


@pytest.mark.parametrize("which", ["w1k", "w500"])
def test_site_rules(which, request):
    w = request.getfixturevalue(which)
    sc = load_scenario("forest_1km" if which == "w1k" else "uavsim_forest_500")
    types = sc.get("sites.types")
    assert len(w.sites) == 10
    for s in w.sites:
        assert s.type == types[s.marker_id % len(types)]                       # S14
    for a in w.sites:
        for b in w.sites:
            if a is not b:
                assert math.dist((a.x, a.y), (b.x, b.y)) >= 15.0 - 1e-6       # S14
    x0, x1, y0, y1 = w.extent
    for s in w.sites:
        assert x0 + 5 <= s.x <= x1 - 5 and y0 + 5 <= s.y <= y1 - 5            # S14 edge margin
    t = sorted(s.appear_s for s in w.sites)
    at_start = sum(1 for v in t if v == 0.0)
    assert 1 <= at_start <= 3                                                  # S12
    assert t[-1] == 1800.0                                                     # S12: last at window end
    assert all(v == 0.0 or 30.0 <= v <= 1800.0 for v in t)


def test_tree_heights_vary(w1k):
    f = w1k.forest
    for k, name in enumerate(f.species_names):
        h = f.height[f.species == k]
        assert h.std() > 2.0, f"{name} heights too uniform"                     # U8
    assert w1k.ground.max() - w1k.ground.min() > 10.0                          # terrain relief exists


def test_uavsim_preset_fidelity(w500):
    assert w500.extent == (-250.0, 250.0, -250.0, 250.0)                        # S1
    assert w500.gcs_pose[0] == -365.0 and len(w500.pads) == 24                  # S2
    assert len(w500.forest) == 726                                              # S1
    counts = [int((w500.forest.species == k).sum()) for k in range(2)]
    assert counts == [436, 290]                                                 # roi_forest generator args
    assert float(np.ptp(w500.ground)) == 0.0                                    # flat
    assert not any(s.under_canopy for s in w500.sites)                          # S13
    xs = sorted({round(p[0], 3) for p in w500.pads})
    assert xs[0] == -374.0 and xs[-1] == -356.0                                 # S2 pad rows


def test_under_canopy_sites_exist_in_1km(w1k):
    under = [s for s in w1k.sites if s.under_canopy]
    assert len(under) == 3 and all(s.vertical_transmittance <= 0.5 for s in under)
