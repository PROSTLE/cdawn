"""Brief B14: the pivot line (`cdawn/autonomy/pivot.py`). A ray turning about a point near the GCS, its tip on a circle
cut by the area's edges; built and checked by `formation` as any chain. Analyser only (no flight here)."""
import math
from dataclasses import replace

import numpy as np

from cdawn.autonomy import formation as fm
from cdawn.autonomy import pivot as pv
from cdawn.autonomy import residual
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world


def _inputs(name, r_comm, fleet=24, spacing=None):
    sc = load_scenario(name)
    ep = load_params()
    man = parse_manifest(make_manifest(sc, build_world(sc, 1), fleet), "<test>")
    inp = fm.inputs_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s, fleet)
    return sc, (inp if spacing is None else replace(inp, spacing_fraction=spacing))


def _built(r_comm=50.0, spacing=0.95, theta_frac=1.0):
    _sc, inp = _inputs("uavsim_forest_1000", r_comm, spacing=spacing)
    key, s = pv.shapes(inp)[0]
    ch, fix = pv.longest(inp, s, theta_frac)
    return inp, ch


def test_a_pivot_line_passes_every_check_and_stays_in_the_area():
    inp, ch = _built()
    assert ch.feasible and ch.pivot and fm.step_timing(ch, inp).ok
    assert ch.min_pair_m >= inp.min_sep_m - 1e-6 and ch.min_pair_step_m >= inp.min_sep_m - 1e-6
    assert ch.max_hop_m <= inp.hop_m + 1e-6 and ch.min_pad_m >= inp.min_sep_m - 1e-6
    assert ch.sortie_s <= inp.t_max_s and ch.fleet_needed <= inp.fleet
    x0, x1, y0, y1 = inp.fence
    for w in np.linspace(ch.w_lo, ch.w_hi, 301):
        pts = np.array(fm.slots_at(ch, w))
        assert (pts[:, 0] >= x0 - 1e-6).all() and (pts[:, 0] <= x1 + 1e-6).all()
        assert (pts[:, 1] >= y0 - 1e-6).all() and (pts[:, 1] <= y1 + 1e-6).all()
        bx0, bx1, by0, by1 = ch.pivot_box                       # the tip stays a lane inside the area's edges
        assert bx0 - 0.05 <= pts[-1, 0] <= bx1 + 0.05 and by0 - 0.05 <= pts[-1, 1] <= by1 + 0.05   # table interpolation


def test_no_slot_moves_faster_than_the_tip_and_the_tip_moves_at_the_search_speed():
    inp, ch = _built()
    ws = np.linspace(ch.w_lo, ch.w_hi, 2001)
    g = fm._grid(ch, ws, np.array([0.0]))[:, 0]                 # (W, n, 2) at rest
    dw = ws[1] - ws[0]
    v = np.linalg.norm(np.diff(g, axis=0), axis=-1) / dw * inp.search_speed_mps   # m/s at the search speed
    assert abs(float(v[:, -1].max()) - inp.search_speed_mps) < 0.05
    assert float(v.max()) <= inp.search_speed_mps + 0.05
    assert float(v[:, 0].max()) == 0.0                          # the gate does not move


def test_the_residual_sweep_sees_the_pivot_lines_uncovered_area():
    inp, ch = _built()
    area = residual.uncovered(ch, inp)
    x0, x1, y0, y1 = inp.extent
    share = (area.area_m2 + area.left_out_m2) / ((x1 - x0) * (y1 - y0))
    assert abs(share - (1.0 - ch.covered_fraction)) < 0.02


def test_the_500m_world_keeps_todays_line():
    for r in (50.0, 100.0):
        sc, inp = _inputs("uavsim_forest_500", r, 20)
        got, ch = fm.design_start(inp, sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None))
        assert got.pivot is None and got.sweep_band is None and ch.feasible and not ch.pivot


def test_the_footprint_test_agrees_with_the_coverage():
    inp, ch = _built()
    hit = 0
    for w in np.linspace(ch.w_lo, ch.w_hi, 7):
        for x, y in fm.slots_at(ch, w)[ch.n_link:]:
            assert pv.under_footprint(ch, inp, w, x, y)
            hit += 1
    assert hit > 0
    assert not pv.under_footprint(ch, inp, 0.0, 450.0, 450.0)    # the far corner, beyond the ray
    assert math.isclose(ch.pivot_xy[1], inp.gcs_xy[1])


def test_1km_start_flies_whichever_of_band_and_pivot_covers_more():
    sc, whole = _inputs("uavsim_forest_1000", 100.0)
    got, ch = fm.design_start(whole, sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None))
    band = fm.design(fm.fit_band(whole))
    assert ch.feasible and fm.step_timing(ch, got).ok and ch.fleet_needed <= 24
    assert ch.covered_fraction >= band.covered_fraction - 1e-9
    if got.pivot is not None:                                   # analyser, 2026-11-24: 0.671 against the band's 0.267
        assert ch.pivot and got.sweep_band is None and fm.design(got) == ch
