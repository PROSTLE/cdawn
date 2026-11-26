"""Brief B16 (B16-1): the spine and the crossbar (cdawn/autonomy/spine.py). The plan is proved on its own schedule:
these tests hold it to that proof on the 1 km mirror at both evaluator ranges (twin geometry, no flight)."""
import math

import numpy as np
import pytest

from cdawn.autonomy import spine
from cdawn.twin.sim import Simulation


def _inp(r_comm: float, fleet: int = 24):
    sim = Simulation("uavsim_forest_1000", seed=1, fleet=fleet, log_dir=False, params_override={"R_COMM": r_comm})
    return spine.inputs_from_scenario(sim.sc, sim.manifest, sim.live.r_comm_m, sim.live.r_safe_m,
                                      sim.live.t_max_battery_s, sim.air.fence_box())


@pytest.fixture(scope="module", params=[50.0, 100.0])
def planned(request):
    inp = _inp(request.param)
    p, why = spine.plan(inp)
    assert p is not None, why
    return inp, p


def test_schedule_keeps_every_hard_constraint(planned):
    inp, p = planned
    ck = spine.check(p, dt=0.25)
    assert ck["samples_below_sep"] == 0 and ck["min_pair_m"] >= inp.sep
    assert ck["longest_sortie_s"] <= inp.t_max_s - inp.landing_reserve_s + 1e-6
    assert ck["fence_margin_m"] >= 0.0


def test_crossbar_sweeps_only_in_range_of_the_gcs(planned):
    _inp_, p = planned
    assert spine.check(p)["bar_connected"] == 1.0


def test_launches_are_one_takeoff_cycle_apart_and_the_first_two(planned):
    inp, p = planned
    ts = sorted(tr.t_launch for tr in p.tracks.values())
    gaps = np.diff(ts)
    assert gaps.min() >= inp.takeoff_cycle_s - 1e-6
    assert gaps[0] >= 2.0 * inp.takeoff_cycle_s - 1e-6


def test_a_full_cycle_starts_when_the_last_site_has_appeared(planned):
    inp, p = planned
    assert p.meta["t_final"] == pytest.approx(inp.t_last_site_s)
    assert p.meta["t_form"] <= inp.t_last_site_s
    assert p.meta["t_end_bar"] <= inp.t_end_s


def test_every_drone_lands_on_open_ground_outside_the_area(planned):
    inp, p = planned
    x0, x1, y0, y1 = inp.extent
    for tr in p.tracks.values():
        sx, sy = tr.spot
        assert not (x0 - inp.sep < sx < x1 + inp.sep and y0 - inp.sep < sy < y1 + inp.sep)
        assert tr.pos(inp, tr.t_land + 1.0) is None
        assert tr.pos(inp, tr.t_land - 1e-6)[2] < 1.0


def test_wider_range_covers_more():
    p50, _ = spine.plan(_inp(50.0))
    p100, _ = spine.plan(_inp(100.0))
    assert p100.meta["cover"] > p50.meta["cover"] > 0.4
    assert p100.meta["cover"] > 0.9            # at R_COMM 100 the spine reaches the far edge (analyser)


def test_no_shape_choice_reads_the_area_size():
    # one logic for every area (brief B16 rules): the same function on the 500 m mirror gives a plan too
    sim = Simulation("uavsim_forest_500", seed=1, fleet=20, log_dir=False, params_override={"R_COMM": 100.0})
    inp = spine.inputs_from_scenario(sim.sc, sim.manifest, sim.live.r_comm_m, sim.live.r_safe_m,
                                     sim.live.t_max_battery_s, sim.air.fence_box())
    p, why = spine.plan(inp)
    assert p is not None, why
    assert p.meta["cover"] > 0.9


def test_loop_state_matches_the_crossbar_legs(planned):
    inp, p = planned
    fr = p.fr
    sh = spine._shapes(inp, fr, len(inp.pads) - inp.spares)
    k, n = p.meta["k"], p.meta["n"]
    shp = next(s for s in sh if s.k == k and s.n == n)
    lp = spine.make_loop(inp, shp, p.meta["t_form"], p.meta["cycles_before_final"])
    bars = sorted((tr for tr in p.tracks.values() if tr.kind == "sweep"), key=lambda r: r.role)
    for t in np.linspace(p.meta["t_form"] + 1.0, p.meta["t_end_bar"] - 1.0, 40):
        for tr in bars:
            j = int(tr.role.split()[1]) - 1
            a, b = spine.bar_pos(inp, fr, lp, j, float(t)), tr.pos(inp, float(t))
            assert math.dist(a, b) < 0.5
