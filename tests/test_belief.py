"""Belief intensity map with births (M3, 06 B3.5)."""

import numpy as np

from cdawn.autonomy.maps import CellGrid, IntensityMap

TIMING = {"at_start": [1, 3], "window_s": [30.0, 1800.0], "last_at_window_end": True}


def bm():
    return IntensityMap(CellGrid.over((-250, 250, -250, 250), 10.0), 10, TIMING)


def test_births_follow_published_rule():
    b = bm()
    assert abs(b.total() - 2.0) < 1e-9                       # E[1..3] = 2 at t = 0
    for t in np.arange(0, 1801, 5.0):
        b.births(float(t))
    assert abs(b.total() - 10.0) < 1e-6                      # everything out by 1800 s (S12)


def test_negative_look_thins_and_births_refill():
    b = bm()
    sl = (slice(0, 10), slice(0, 10))
    mask = np.ones((10, 10), bool)
    before = b.lam[sl].sum()
    b.negative(sl, mask, 0.9)
    after = b.lam[sl].sum()
    assert after < 0.11 * before + 1e-12
    b.births(900.0)
    assert b.lam[sl].sum() > after                           # a searched cell regains belief (B3.5)


def test_found_removes_mass_and_caps_total():
    b = bm()
    for t in np.arange(0, 1801, 5.0):
        b.births(float(t))
    b.confirm_found(0.0, 0.0, 12.0)
    assert b.total() <= 9.0 + 1e-9
    i, j = b.grid.ij(b.grid.index(0.0, 0.0))
    assert b.lam[i, j] == 0.0
