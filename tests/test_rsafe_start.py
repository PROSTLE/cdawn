"""07 D199: R_SAFE above 20 m at the start of a run. At R_COMM 50 the line at the scenario's relay spacing (0.8 x
R_COMM) refuses R_SAFE 21 m and up, so the run had no mission (`Schedule` raises on an infeasible line). The line now
falls back to the first wider spacing in `policy.relay_spacing_fallback` at which it flies, keeping R_SAFE + buffer as
the planning distance; where it flies at the scenario's spacing nothing changes. The chains are checked here on a
finer grid than `design`'s own, from `slots_at` / `step_points` and plain geometry."""
from __future__ import annotations

import math

import numpy as np
import pytest

from cdawn.autonomy import formation as fm
from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

SC = load_scenario("uavsim_forest_500")
EP = load_params()
WORLD = build_world(SC, 1)
MANIFEST = parse_manifest(make_manifest(SC, WORLD, len(WORLD.pads)), "<test>")
BASE = SC.num("policy.relay_spacing_fraction")
WIDER = tuple(float(f) for f in SC.get("policy.relay_spacing_fallback"))
GRID_TOL_M = 0.1 * SC.num("policy.separation_buffer_m")
R_LOW = 50.0                                   # the organisers' R_COMM (S22): the range that refused
RAISED = (21.0, 23.0, 25.0, 26.0)              # start-of-run R_SAFE that refused at R_LOW before D199


def inputs(r_comm, r_safe, t_max=None):
    return fm.inputs_from_scenario(SC, MANIFEST, r_comm, r_safe, EP.t_max_battery_s if t_max is None else t_max)


@pytest.mark.parametrize("r_safe", RAISED)
def test_a_raised_r_safe_at_the_start_flies_a_line_at_r_comm_50(r_safe):
    inp = inputs(R_LOW, r_safe)
    assert fm.flies(inp), fm.design(inp).reason
    assert inp.spacing_fraction in WIDER and inp.spacing_fraction > BASE
    assert inp.min_sep_m == pytest.approx(r_safe + SC.num("policy.separation_buffer_m"))   # separation kept whole
    ch = fm.design(inp)
    assert ch.n_search >= 1 and ch.covered_fraction > 0.5
    assert ch.fleet_needed <= len(MANIFEST.vehicles)
    assert ch.sortie_s <= inp.t_max_s + 1e-6


@pytest.mark.parametrize("r_safe", RAISED)
def test_the_fallback_line_keeps_separation_hops_fence_and_pads_on_a_fine_grid(r_safe):
    inp = inputs(R_LOW, r_safe)
    ch = fm.design(inp)
    assert inp.hop_m <= max(WIDER) * inp.r_comm_m + 1e-9 < inp.r_comm_m
    x0, x1, y0, y1 = inp.fence
    pads = np.array(inp.pads_xy)
    for w in np.linspace(ch.w_lo, ch.w_hi, 151):
        rest = fm.slots_at(ch, float(w))
        assert math.dist(inp.gcs_xy, rest[0]) <= inp.hop_m + 1e-6
        for f in np.linspace(0.0, 1.0, 11):
            pts = rest if f == 0.0 else fm.step_points(ch, float(w), float(f))
            a = np.array(pts)
            d = np.linalg.norm(a[:, None] - a[None], axis=-1)
            d[np.diag_indices(len(pts))] = np.inf
            assert d.min() >= inp.min_sep_m - GRID_TOL_M, (w, f, d.min())
            assert max(math.dist(p, q) for p, q in zip(pts, pts[1:])) <= inp.hop_m + 1e-6
            assert np.linalg.norm(a[:, None] - pads[None], axis=-1).min() >= inp.min_sep_m - GRID_TOL_M
            assert (a[:, 0] >= x0 - 1e-6).all() and (a[:, 0] <= x1 + 1e-6).all()
            assert (a[:, 1] >= y0 - 1e-6).all() and (a[:, 1] <= y1 + 1e-6).all()
    tm = fm.step_timing(ch, inp)
    w = np.array(tm.entry_xy)
    assert np.linalg.norm(pads - w, axis=-1).min() >= inp.min_sep_m


@pytest.mark.parametrize("r_safe", (21.0, 25.0))
def test_every_drone_can_build_the_schedule_at_a_raised_r_safe(r_safe):
    """Before D199 this raised ValueError in the twin and in the uavsim runner: no mission."""
    s = schedule_from_scenario(SC, MANIFEST, R_LOW, r_safe, EP.t_max_battery_s)
    assert s.inp.spacing_fraction > BASE and s.inp.r_safe_m == r_safe


@pytest.mark.parametrize("r_comm", (50.0, 75.0, 100.0))
def test_where_the_line_flies_at_the_scenarios_spacing_nothing_changes(r_comm):
    inp = inputs(r_comm, EP.r_safe_m)
    assert inp.spacing_fraction == BASE
    assert inp == fm.fit_spacing(inp, ())


def test_no_fallback_or_no_line_at_any_spacing_leaves_the_inputs_as_they_were():
    inp = inputs(R_LOW, EP.r_safe_m)
    assert fm.fit_spacing(inp, WIDER) is inp                      # it flies already
    hard = fm.inputs_from_scenario(SC, MANIFEST, R_LOW, 40.0, EP.t_max_battery_s)
    assert not fm.flies(hard) and hard.spacing_fraction == BASE   # still refused, with today's reason
