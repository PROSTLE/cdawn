"""The split chain (brief B02 seventh session, F6, 07 D133, 08 I25): the split between arm relays and search slots
follows the sweep. Property tests at the ranges where the analyser chooses it, checked on a finer grid than
`design`'s own and independently of its arrays (`slot_point` and plain geometry)."""
from __future__ import annotations

import math
import random
from dataclasses import replace

import numpy as np
import pytest

from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

SC = load_scenario("uavsim_forest_500")
EP = load_params()
WORLD = build_world(SC, 1)
MANIFEST = parse_manifest(make_manifest(SC, WORLD, len(WORLD.pads)), "<test>")
GRID_TOL_M = 0.1 * SC.num("policy.separation_buffer_m")


def base(r_comm, **over) -> fm.ChainInputs:
    inp = fm.inputs_from_scenario(SC, MANIFEST, r_comm, EP.r_safe_m, EP.t_max_battery_s)
    return replace(inp, **over)


# the organisers' default range, and two neighbours of it with a different battery
CASES = [base(50.0), base(45.0), base(55.0, t_max_s=0.9 * EP.t_max_battery_s)]
CHAINS = [(inp, fm.design(inp)) for inp in CASES]
SPLIT = [(inp, ch) for inp, ch in CHAINS if ch.feasible and ch.split]


def fine_ws(ch, n=301):
    return [ch.w_lo + (ch.w_hi - ch.w_lo) * k / (n - 1) for k in range(n)]


def test_the_organisers_default_range_flies_a_split_chain_that_covers_more():
    inp, ch = CHAINS[0]
    classic = fm._design_classic(inp)
    assert ch.feasible and ch.split, ch.reason
    assert ch.covered_fraction >= classic.covered_fraction + fm.SPLIT_GAIN_MIN
    assert ch.sortie_s <= inp.t_max_s + 1e-6
    assert ch.fleet_needed <= inp.fleet
    assert len(SPLIT) >= 2, "the other cases should exercise the split chain too"


def test_full_width_ranges_keep_todays_line():
    """At R_COMM 100 the line is already full width: nothing changes (the check set's flights at 100 stand)."""
    inp = base(100.0)
    ch, classic = fm.design(inp), fm._design_classic(inp)
    assert not ch.split and ch == classic


def test_hops_and_separation_hold_at_rest_and_during_every_step_on_a_fine_grid():
    for inp, ch in SPLIT:
        for w in fine_ws(ch):
            rest = fm.slots_at(ch, w)
            assert math.dist(inp.gcs_xy, rest[0]) <= inp.hop_m + 1e-6
            for f in np.linspace(0.0, 1.0, 21):
                pts = rest if f == 0.0 else fm.step_points(ch, w, float(f))
                d = np.linalg.norm(np.array(pts)[:, None] - np.array(pts)[None], axis=-1)
                d[np.diag_indices(len(pts))] = np.inf
                assert d.min() >= inp.min_sep_m - GRID_TOL_M, (w, f, d.min())
                hops = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
                assert max(hops) <= inp.hop_m + 1e-6, (w, f, max(hops))


def test_every_slot_on_the_arc_is_one_hop_from_the_next_and_the_line_starts_where_the_arm_ends():
    for _inp, ch in SPLIT:
        for w in fine_ws(ch, 61):
            point, lam = fm._arm_world(ch, w)
            assert np.allclose(point(lam), fm._xy(ch, ch.u_join, w), atol=1e-3), "the arm does not reach the line"
            assert lam >= ch.arm_min_m - 1e-9
            for q in range(1, ch.n_slots + 1):
                link = fm.is_link(ch, w, q)
                assert link == ((q - 1) * ch.split_hop_m < lam - fm.TOL_M)
                if not link:      # a search slot lies on the line, at the sweep coordinate
                    assert fm.slot_point(ch, w, q)[1 - ch.axis] == pytest.approx(w)


def test_the_analysers_grid_is_the_curve_the_drones_are_given():
    rng = random.Random(3)
    for _inp, ch in SPLIT:
        ws = np.array([rng.uniform(ch.w_lo, ch.w_hi) for _ in range(7)] + [ch.w_lo, ch.w_hi, ch.w_start])
        fracs = np.array([0.0, 0.3, 0.77])
        grid = fm._grid(ch, ws, fracs)
        for a, w in enumerate(ws):
            assert np.allclose(grid[a, 0], np.array(fm.slots_at(ch, float(w))), atol=1e-6)
            for b, f in enumerate(fracs):
                assert np.allclose(grid[a, b, :-1], np.array(fm.step_points(ch, float(w), float(f))), atol=1e-6)


def test_slots_stay_in_the_fence_clear_of_the_pads_and_below_the_vehicles_speed():
    for inp, ch in SPLIT:
        x0, x1, y0, y1 = inp.fence
        pads = np.array(inp.pads_xy)
        v = fm.sweep_speed(ch, inp)
        assert v <= inp.search_speed_mps + 1e-9
        ws = fine_ws(ch)
        for w in ws:
            for f in (0.0, 0.5):
                for x, y in (fm.slots_at(ch, w) if f == 0.0 else fm.step_points(ch, w, f)):
                    assert x0 - 1e-6 <= x <= x1 + 1e-6 and y0 - 1e-6 <= y <= y1 + 1e-6
                    assert np.linalg.norm(pads - (x, y), axis=-1).min() >= inp.min_sep_m - GRID_TOL_M
        for a, b in zip(ws, ws[1:]):          # a slot's speed as the line sweeps at the chain's own speed
            pa, pb = fm.slots_at(ch, a), fm.slots_at(ch, b)
            speed = max(math.dist(p, q) for p, q in zip(pa, pb)) / (b - a) * v
            assert speed <= ch.max_slot_speed_mps + 0.05 and speed < inp.v_max_mps / fm.SLIDE_MARGIN


def test_the_covered_share_is_what_the_line_footprints_cover_over_the_area():
    """An independent scan: rows over the sweep, the line's slots from `slot_point`, its footprints across."""
    for inp, ch in SPLIT:
        width = fm._frame(inp)[3]
        half = inp.footprint_across_m / 2.0
        rows = []
        for w in fine_ws(ch, 121):
            us = [ch.sign * (fm.slot_point(ch, w, q)[ch.axis] - ch.u_near)
                  for q in range(1, ch.n_slots + 1) if not fm.is_link(ch, w, q)]
            cells = (np.arange(2000) + 0.5) * width / 2000
            rows.append(np.mean([any(abs(c - u) <= half for u in us) for c in cells]))
        assert ch.covered_fraction == pytest.approx(float(np.mean(rows)), abs=5e-3)


def test_a_step_fits_in_the_period_and_the_sortie_in_the_battery():
    for inp, ch in SPLIT:
        tm = fm.step_timing(ch, inp)
        assert tm.ok, tm.reason
        assert tm.step_s <= ch.period_s + 1e-6
        assert tm.max_slide_speed_mps <= inp.v_max_mps / fm.SLIDE_MARGIN + 1e-6
        assert ch.sortie_s <= inp.t_max_s + 1e-6
        assert ch.landing_start_s >= ch.time_home_s - 1e-6
