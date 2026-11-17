"""The scripted-flight helpers of the B03 tools (cdawn/backends/uavsim/fleettest.py)."""

import itertools
import math

import pytest

pytest.importorskip("pymavlink")          # the twin image has no pymavlink; the organisers' image has

from cdawn.backends.uavsim.fleettest import FlightLimits, closing_on, hold_grid, velocity_toward  # noqa: E402

LIM = FlightLimits(cruise_mps=10.0, climb_mps=3.0, descent_mps=2.0, accel_mps2=3.0, gain=0.8, tol_m=1.0,
                   guard_m=22.5, approach_mps=0.5)


def test_hold_grid_spacing_and_order():
    for n in (4, 8, 12, 16, 20, 24):
        pts = hold_grid(n, x0=-300.0, y_centre=0.0, spacing_m=30.0, cols=6)
        assert len(pts) == n == len(set(pts))
        assert min(math.dist(a, b) for a, b in itertools.combinations(pts, 2)) >= 30.0 - 1e-9
        xs = [p[0] for p in pts]
        assert xs == sorted(xs, reverse=True)                       # farthest row first
        row = [p for p in pts if p[0] == xs[0]]
        assert [abs(p[1]) for p in row] == sorted((abs(p[1]) for p in row), reverse=True)   # outer first


def test_route_out_never_passes_a_holder():
    """A drone flying straight from any front-row pad to its hold point stays R_SAFE + buffer (25 m)
    from every drone already holding, with the default first-row gap of two spacings."""
    pads = [(-356.0, y) for y in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0)]
    pts = hold_grid(24, x0=-356.0 + 60.0, y_centre=0.0, spacing_m=30.0, cols=6, row_spacing_m=60.0)
    for k, p in enumerate(pts):
        for pad in pads:
            for h in pts[:k]:
                ax, ay = pad
                dx, dy = p[0] - ax, p[1] - ay
                s = max(0.0, min(1.0, ((h[0] - ax) * dx + (h[1] - ay) * dy) / (dx * dx + dy * dy)))
                assert math.dist((ax + s * dx, ay + s * dy), h) >= 25.0 - 1e-6, (k, pad, h)


def test_velocity_caps_and_braking():
    vx, vy, vz = velocity_toward((0, 0, 0), (100, 0, 50), LIM)
    assert math.isclose(math.hypot(vx, vy), 10.0) and vz == 3.0
    vx, _, vz = velocity_toward((0, 0, 10), (1.0, 0, 0), LIM)
    assert vx <= math.sqrt(2 * 3.0 * 1.0) and vz == -2.0
    assert velocity_toward((5, 5, 5), (5, 5, 5), LIM) == (0.0, 0.0, 0.0)


def test_guard_only_when_closing_inside_the_radius():
    me = (0.0, 0.0, 20.0)
    assert closing_on(me, (1.0, 0, 0), [("a", (20.0, 0, 20.0))], 22.5) == "a"
    assert closing_on(me, (-1.0, 0, 0), [("a", (20.0, 0, 20.0))], 22.5) is None
    assert closing_on(me, (1.0, 0, 0), [("a", (30.0, 0, 20.0))], 22.5) is None


def test_an_overshoot_toward_the_next_row_keeps_clear():
    """8 drones, 2026-11-16: a drone arriving at 10 m/s overshot its hold point by 10 m toward the
    row beyond (20.06 m). With rows two spacings apart, the same overshoot leaves 50 m along the
    track; across the track neighbours stay 30 m apart."""
    pts = hold_grid(24, x0=-296.0, y_centre=0.0, spacing_m=30.0, cols=6, row_spacing_m=60.0)
    xs = sorted({p[0] for p in pts})
    assert all(b - a == 60.0 for a, b in zip(xs, xs[1:]))
    assert min(b - a for a, b in zip(xs, xs[1:])) - 10.0 >= 25.0


def test_response_delay_is_timed_on_the_drones_own_clock():
    from types import SimpleNamespace
    from cdawn.backends.uavsim.fleettest import Flyer
    tel = SimpleNamespace(t=10.0, vel=(0.0, 0.0, 0.0), pos=(0.0, 0.0, 20.0))
    f = Flyer("d0", SimpleNamespace(tel=tel), pilot=None, lim=LIM, pad=(0.0, 0.0, 0.0))
    f._arm_response("hold")
    f.response_check((5.0, 0.0, 0.0))                     # first setpoint sent at t = 10.0
    for t, vx in ((10.25, 0.0), (10.5, 0.1), (10.75, 0.35)):
        tel.t, tel.vel = t, (vx, 0.0, 0.0)
        f.response_check((5.0, 0.0, 0.0))
    ev = [e for e in f.events if e["ev"] == "response"]
    assert len(ev) == 1 and ev[0]["delay_s"] == 0.75 and not ev[0]["timed_out"] and f.resp is None
