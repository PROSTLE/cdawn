"""Safety layer: no bypass, head-on resolution, geometry-aware vertical split, geofence (M8)."""

import math

import numpy as np
import pytest

from cdawn.autonomy.observations import Beacon
from cdawn.autonomy.safety import Airspace, SafeSetpoint, SafetyConfig, SafetyLayer, horizon_speed


def layer(sep_r=20.0):
    air = Airspace(extent=(-250, 250, -250, 250), gcs_xy=(-365, 0), apron_r=20.0, sep=sep_r + 5.0, turn_margin=5.0, fleet=8)
    return SafetyLayer(SafetyConfig(v_max=10, climb_max=3, descent_max=2, horizon_s=6, a_max=3, avoid_headings=16,
                                    avoid_speed_steps=4, avoid_right_bias=0.25), air)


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


def _fly_group(sl, drones, radio_m, r_safe=20.0, steps=150, dt=0.2, floor=8.0):
    """Drones fly to their goals at the horizon speed, as agents do; each hears only neighbours within
    `radio_m`."""
    dmin = math.inf
    v_cap = horizon_speed(sl.cfg.v_max, sl.cfg.a_max, radio_m, r_safe)
    for k in range(steps):
        for me in drones:
            d = me["goal"] - me["p"]
            v = d / max(np.linalg.norm(d), 1e-6) * v_cap
            heard = [Beacon(o["n"], o["id"], tuple(o["p"]), tuple(o["v"]), k * dt, "ENROUTE")
                     for o in drones if o is not me and np.linalg.norm(o["p"] - me["p"]) <= radio_m]
            me["cmd"] = sl.filter(k * dt, me["id"], me["p"], v, heard, floor_z=floor, v_now=me["v"], v_cap=v_cap).vel
        for me in drones:
            lim = np.array([sl.cfg.a_max, sl.cfg.a_max, 2 * sl.cfg.a_max]) * dt
            me["v"] = me["v"] + np.clip(me["cmd"] - me["v"], -lim, lim)
            me["p"] = me["p"] + me["v"] * dt
        for i, a in enumerate(drones):
            for b in drones[i + 1:]:
                dmin = min(dmin, float(np.linalg.norm(a["p"] - b["p"])))
    return dmin


def _drone(n, i, p, goal, v):
    return {"n": n, "id": i, "p": np.array(p, float), "goal": np.array(goal, float), "v": np.array(v, float)}


def test_head_on_inside_the_radio_horizon_with_a_third_drone_above():
    """07 D36, trace 500 m seed 5 R_COMM 50: uav_4 low on the floor and uav_5 above it closing head-on
    at 10 m/s each, heard only at 50 m; uav_7 just above uav_5 told it to descend into uav_4.
    The old push-apart rule reached 5.4 m. R_SAFE 20 must hold."""
    sl = layer(20.0)
    drones = [_drone("a", 4, (0.0, 45.0, 8.5), (0.0, -200.0, 8.5), (0.0, -10.0, 0.0)),
              _drone("b", 5, (1.0, -45.0, 13.5), (1.0, 200.0, 13.5), (0.0, 10.0, 0.0)),
              _drone("c", 7, (24.0, -30.0, 16.0), (24.0, 200.0, 16.0), (0.0, 0.0, 0.0))]
    assert _fly_group(sl, drones, radio_m=50.0) >= 20.0


def test_horizon_speed():
    """v <= sqrt(a_max (R_COMM - R_SAFE)): head-on vehicles that first hear each other at R_COMM stop by R_SAFE."""
    assert abs(horizon_speed(10.0, 3.0, 50.0, 20.0) - math.sqrt(90.0)) < 1e-9       # check value: 9.49 m/s
    assert horizon_speed(10.0, 3.0, 100.0, 20.0) == 10.0                           # far horizon: v_max
    assert horizon_speed(10.0, 3.0, 15.0, 20.0) == 10.0                            # undefined: not applied
    v = horizon_speed(10.0, 3.0, 50.0, 20.0)
    assert abs((2 * v) ** 2 / (2 * 2 * 3.0) - (50.0 - 20.0)) < 1e-9                # stopping distance = gap


def test_head_on_both_turn_right_not_the_same_way():
    """Exact head-on at equal height: the right-of-way bias sends each drone to its own right."""
    sl = layer(20.0)
    a = _drone("a", 1, (0.0, 40.0, 30.0), (0.0, -200.0, 30.0), (0.0, -10.0, 0.0))
    b = _drone("b", 2, (0.0, -40.0, 30.0), (0.0, 200.0, 30.0), (0.0, 10.0, 0.0))
    va = sl.filter(0.0, 1, a["p"], a["v"], [Beacon("b", 2, tuple(b["p"]), tuple(b["v"]), 0.0)], 10.0, v_now=a["v"]).vel
    vb = sl.filter(0.0, 2, b["p"], b["v"], [Beacon("a", 1, tuple(a["p"]), tuple(a["v"]), 0.0)], 10.0, v_now=b["v"]).vel
    assert va[0] < 0 < vb[0]          # a flies south: its right is west (-x); b flies north: its right is east


def test_landing_vehicle_never_dodges_downward():
    """07 D38: crossing to its pad at 4 m (landing, no floor), traffic above and closing must neither push
    the vehicle down into the ground nor lift it (an emergency lander lifted 18 m ran flat over its pad);
    it may slow, stop or side-step."""
    sl = layer(20.0)
    me = np.array([0.0, 0.0, 4.0])
    other = Beacon("o", 2, (6.0, 0.0, 14.0), (-3.0, 0.0, -1.0), 0.0, "RETURNING")    # above, inside sep
    sp = sl.filter(0.0, 1, me, [-3.0, 0.0, 0.0], [other], floor_z=-1e9, landing=True, v_now=np.zeros(3))
    assert sp.vel[2] == 0.0                                  # its own path is level: no dive, no climb
    assert sl.interventions


def test_two_landers_do_not_deadlock():
    """07 D40, trace 500 m seed 5 R_COMM 50: uav_4 and uav_5, both LANDING 26 m apart, each assumed the
    other would not yield; both stopped at 10 m and hovered until flat. Lower sysid has right of way."""
    sl = layer(20.0)
    p4, p5 = np.array([-344.3, -0.1, 10.0]), np.array([-361.5, 19.6, 10.2])
    v4 = np.array([-3.2, 2.5, 0.0])                                   # uav_4 crossing toward its pad
    v5 = (np.array([-356.0, 9.0, 10.2]) - p5)
    v5 = v5 / np.linalg.norm(v5) * 4.0                                # uav_5 crossing toward its own pad
    b4 = Beacon("uav_4", 4, tuple(p4), (0, 0, 0), 0.0, "LANDING")
    b5 = Beacon("uav_5", 5, tuple(p5), (0, 0, 0), 0.0, "LANDING")
    go4 = sl.filter(0.0, 4, p4, v4, [b5], floor_z=-1e9, landing=True, v_now=np.zeros(3), own_landing=True).vel
    go5 = sl.filter(0.0, 5, p5, v5, [b4], floor_z=-1e9, landing=True, v_now=np.zeros(3), own_landing=True).vel
    assert np.allclose(go4, v4)                                       # right of way: keeps its path
    assert float(go5[:2] @ (p4 - p5)[:2]) <= float(v5[:2] @ (p4 - p5)[:2]) + 1e-9   # the other gives way
    # the emptier battery goes first, whatever the sysids (uav_10 with 61 s left yielded to a fuller one)
    low5 = Beacon("uav_5", 5, tuple(p5), (0, 0, 0), 0.0, "LANDING", False, 40.0)
    held4 = sl.filter(0.0, 4, p4, v4, [low5], floor_z=-1e9, landing=True, v_now=np.zeros(3), own_landing=True,
                      own_endurance_s=300.0).vel
    assert float(held4[:2] @ (p5 - p4)[:2]) <= float(v4[:2] @ (p5 - p4)[:2]) + 1e-9
    first5 = sl.filter(0.0, 5, p5, v5, [Beacon("uav_4", 4, tuple(p4), (0, 0, 0), 0.0, "LANDING", False, 300.0)],
                       floor_z=-1e9, landing=True, v_now=np.zeros(3), own_landing=True, own_endurance_s=40.0).vel
    assert np.allclose(first5, v5)
    # a vehicle taking off (own_landing False) still yields to any lander, whatever the sysids
    up = sl.filter(0.0, 1, p5, np.array([0.0, 0.0, 2.0]), [b4], floor_z=-1e9, landing=True, v_now=np.zeros(3))
    assert sl.interventions and up.vel[2] <= 2.0


def test_lander_keeps_its_path_and_traffic_yields():
    """07 D40: a LANDING vehicle ignores non-landing traffic; the other vehicle, seeing LANDING, yields."""
    sl = layer(20.0)
    me, other = np.array([0.0, 0.0, 10.0]), np.array([15.0, 0.0, 12.0])
    cross = np.array([3.5, 0.0, 0.0])                                 # crossing toward its pad, at the other
    keep = sl.filter(0.0, 6, me, cross, [Beacon("h", 2, tuple(other), (0, 0, 0), 0.0, "HOLDING")],
                     floor_z=-1e9, landing=True, v_now=cross, own_landing=True).vel
    assert np.allclose(keep, cross)
    give = sl.filter(0.0, 2, other, np.zeros(3), [Beacon("l", 6, tuple(me), tuple(cross), 0.0, "LANDING")],
                     floor_z=8.0, v_now=np.zeros(3)).vel
    assert float(give @ (other - me)) > 0                             # the holder moves out of the way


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
