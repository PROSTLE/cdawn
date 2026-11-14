"""Safety layer: no bypass, head-on resolution, geometry-aware vertical split, geofence (M8)."""

import math

import numpy as np
import pytest

from cdawn.autonomy.observations import Beacon
from cdawn.autonomy.safety import Airspace, SafeSetpoint, SafetyConfig, SafetyLayer


def layer(sep_r=20.0):
    air = Airspace(extent=(-250, 250, -250, 250), gcs_xy=(-365, 0), apron_r=20.0, sep=sep_r + 5.0, turn_margin=5.0, fleet=8)
    return SafetyLayer(SafetyConfig(v_max=10, climb_max=3, descent_max=2, horizon_s=6, a_max=3), air)


def test_setpoint_cannot_bypass_safety():
    with pytest.raises(PermissionError):
        SafeSetpoint([1, 0, 0], False, 0.0)


def _fly(sl, steps=300, dt=0.2):
    a = {"p": np.array([0.0, 0.0, 30.0]), "v": np.zeros(3), "goal": np.array([200.0, 0, 30.0]), "id": 1}
    b = {"p": np.array([200.0, 0.0, 30.0]), "v": np.zeros(3), "goal": np.array([0.0, 0, 30.0]), "id": 2}
    dmin = math.inf
    for k in range(steps):
        for me, other in ((a, b), (b, a)):
            d = me["goal"] - me["p"]
            v = d / max(np.linalg.norm(d), 1e-6) * 8.0
            sp = sl.filter(k * dt, me["id"], me["p"], v,
                           [Beacon("x", other["id"], tuple(other["p"]), tuple(other["v"]), k * dt)], floor_z=10.0)
            me["cmd"] = sp.vel
        for me in (a, b):
            dv = np.clip(me["cmd"] - me["v"], -0.6, 0.6)          # a_max * dt
            me["v"] = me["v"] + dv
            me["p"] = me["p"] + me["v"] * dt
        dmin = min(dmin, float(np.linalg.norm(a["p"] - b["p"])))
    return dmin


def test_head_on_is_resolved_above_r_safe():
    sl = layer(20.0)
    assert _fly(sl) >= 20.0
    assert sl.interventions                                        # and it was logged


def test_vertical_split_follows_geometry():
    sl = layer(20.0)
    me, other = np.array([0.0, 0, 50.0]), np.array([3.0, 0, 62.0])     # other is ABOVE me
    sp = sl.filter(0.0, 9, me, [0, 0, 3.0], [Beacon("o", 1, tuple(other), (0, 0, 0), 0.0)], floor_z=10.0)
    assert sp.vel[2] < 0                                               # I yield downward, despite higher sysid


def test_parked_drones_are_not_traffic():
    sl = layer(20.0)
    sp = sl.filter(0.0, 1, [0, 0, 5.0], [0, 0, -1.0], [Beacon("pad", 2, (3, 0, 0.2), (0, 0, 0), 0.0, "PAD_READY", True)],
                   floor_z=-1e9, landing=True)
    assert sp.vel[2] < 0 and not sl.interventions


def test_geofence_never_steers_out():
    sl = layer()
    x0, x1, y0, y1 = sl.air.fence_box()
    sp = sl.filter(0.0, 1, [x1 - 2, 0, 30], [10, 0, 0], [], floor_z=10.0)
    assert sp.vel[0] < 10                                               # slowed / pulled back at the fence
    assert sl.air.in_fence(-365, 0) and sl.air.in_fence(0, 0) and not sl.air.in_fence(0, 400)


def test_hold_points_spaced_and_away_from_area():
    air = Airspace(extent=(-250, 250, -250, 250), gcs_xy=(-365, 0), apron_r=23.5, sep=25.0, turn_margin=5.0, fleet=12)
    pts = [air.hold_point(k)[:2] for k in range(12)]
    for i in range(12):
        for j in range(i + 1, 12):
            assert math.dist(pts[i], pts[j]) >= 25.0 - 1e-6
    assert all(p[0] <= -365 + 1e-6 for p in pts)                       # semicircle facing away (west)


def test_final_descent_over_own_pad_is_not_lifted_by_traffic():
    """07 D24: a vehicle on final keeps descending; the other one, not on final, is the one that yields."""
    sl = layer()
    me = np.array([0.0, 0.0, 11.0])
    other = Beacon("uav_x", 9, (18.0, 0.0, 10.0), (-2.0, 0.0, 0.0), 0.0, "LANDING", False)   # closing, inside sep
    down = np.array([0.0, 0.0, -2.0])
    pushed = sl.filter(0.0, 1, me, down, [other], floor_z=-1e9, landing=True)
    assert pushed.vel[2] > 0 or np.linalg.norm(pushed.vel[:2]) > 0.5            # without the rule: climbs or is pushed off
    final = sl.filter(0.0, 1, me, down, [other], floor_z=-1e9, landing=True, on_final=True)
    assert final.vel[2] == -2.0 and np.linalg.norm(final.vel[:2]) < 1e-9        # keeps its descent on the pad column


def test_no_sideways_motion_below_the_obstacle_top():
    """07 D25: climb first, then go. floor = obstacle top + margin; below the top there is no ground speed."""
    sl = layer()
    fast, margin, floor = np.array([10.0, 0.0, 0.0]), 8.0, 50.0                 # check values
    free = sl.filter(0.0, 1, np.array([0.0, 0.0, 15.0]), fast, [], floor_z=floor)
    assert abs(free.vel[0] - 10.0) < 1e-9                                       # no margin given: unchanged
    p, dt = np.array([0.0, 0.0, 15.0]), 0.2
    while p[2] < floor - margin:                                                # below the obstacle top
        sp = sl.filter(0.0, 1, p, fast, [], floor_z=floor, floor_margin=margin)
        assert sp.vel[2] > 0 and abs(sp.vel[0]) < 1e-9
        p = p + sp.vel * dt
    assert p[0] == 0.0                                                          # it has not moved toward the trees
    half = sl.filter(0.0, 1, np.array([0.0, 0.0, floor - margin / 2]), fast, [], floor_z=floor, floor_margin=margin)
    assert abs(half.vel[0] - 5.0) < 1e-9                                        # proportional inside the clearance band
    level = sl.filter(0.0, 1, np.array([0.0, 0.0, floor + 1.0]), fast, [], floor_z=floor, floor_margin=margin)
    assert abs(level.vel[0] - 10.0) < 1e-9                                      # at or above the floor: full speed
