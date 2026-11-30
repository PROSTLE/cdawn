"""07 D263: the organisers' geofence (e-mail 2026-11-30, 03 S72) is the forest, the corridor from the apron's front edge
to the forest edge across the forest's full width, and the apron (pad grid + half a spacing + `apron_margin_m`). The
code plans and flies inside it: open-ground spots, climb points and report points lie on its open ground; a leg from a
pad to a climb point stays inside; the safety layer's fence and the twin's exit count are this shape."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import geofence
from cdawn.autonomy import land_out as lo
from cdawn.autonomy import residual as rs
from cdawn.autonomy.safety import Airspace
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import uavsim_fence_check as tool  # noqa: E402

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, len(WD.pads)), "<test>")


def _pads_1km():
    """The 1 km site as uavsim's site.py lays it out: GCS (-615, 0), 4 x 6 pads 6 m apart."""
    return [(-615 + (r - 1.5) * 6.0, (c - 2.5) * 6.0) for r in range(4) for c in range(6)]


def test_the_1km_shape_is_the_emails():
    f = geofence.derive((-500, 500, -500, 500), _pads_1km(), 6.0, 3.0)
    assert f.main == (-600.0, 500.0, -500.0, 500.0)                      # forest + corridor
    assert f.boxes[1][0] == -630.0 and f.boxes[1][2:] == (-21.0, 21.0)    # the apron, 30 x 42 m, reaching into main
    assert f.contains(-624, 15) and f.contains(-630, -21) and f.contains(-600, 500) and f.contains(-560, -480)
    assert not f.contains(-624, 75)            # Q3's climb points beside the apron (24.1 m out)
    assert not f.contains(-605, 27)            # a corner cut
    assert not f.contains(-624, -21.4)         # an edge touch
    assert not f.contains(0, 505) and not f.contains(-631, 0)
    assert abs(f.depth_outside(-624, 75) - 24.0) < 1e-9


def test_the_tool_and_the_autonomy_agree():
    pads = _pads_1km()
    f = geofence.derive((-500, 500, -500, 500), pads, 6.0, 3.0)
    boxes = tool.shape((-500, 500, -500, 500), pads, 6.0, 3.0)
    rnd = random.Random(7)
    for _ in range(20000):
        x, y = rnd.uniform(-700, 560), rnd.uniform(-560, 560)
        assert (tool.depth(boxes, x, y) == 0.0) == f.contains(x, y), (x, y)
        assert abs(tool.depth(boxes, x, y) - f.depth_outside(x, y)) < 1e-9


def test_inset_and_clamp_stay_inside():
    f = geofence.derive((-500, 500, -500, 500), _pads_1km(), 6.0, 3.0)
    rnd = random.Random(3)
    for _ in range(5000):
        x, y = rnd.uniform(-700, 560), rnd.uniform(-560, 560)
        cx, cy = f.clamp(x, y, 1.0)
        assert f.contains(cx, cy, 1.0) and f.depth_outside(cx, cy) == 0.0
        if f.contains(x, y, 2.0):
            assert f.depth_outside(x + 1.9, y) == 0.0 and f.depth_outside(x, y - 1.9) == 0.0
    assert f.segment_inside((-624, 15), (-560, 0), 2.0)
    assert not f.segment_inside((-624, 15), (-560, 60), 2.0)       # across the apron's front corner


def test_the_twin_and_safety_layer_use_the_shape():
    shape = geofence.from_scenario(SC, MAN)
    air = Airspace.derive(MAN, 20.0, 5.0, SC.num("world.gcs.pads.spacing_m"), shape=shape)
    gx, gy = MAN.gcs_pose_enu[:2]
    assert air.copy().shape is shape
    assert air.in_fence(gx, gy) and not air.in_fence(gx - 9, gy + 60)      # beside the apron: outside
    bx0, bx1, by0, by1 = air.fence_box()
    assert bx0 <= gx - 9 <= bx1 and by0 <= gy + 60 <= by1                  # inside the old box
    cx, cy = air.clamp(gx - 9, gy + 60, 1.0)
    assert shape.contains(cx, cy, 1.0)


def test_planned_points_lie_inside_the_organisers_fence():
    s = cv.schedule_from_scenario(SC, MAN, 100.0, EP.r_safe_m, EP.t_max_battery_s, None)
    f = s.fence
    assert f is not None and f.margin == SC.num("policy.geofence_margin_m")
    boxes = tool.from_scenario("uavsim_forest_500", None)
    spots = lo.candidate_spots(s)
    assert spots
    for x, y in spots:
        assert f.in_main(x, y) and tool.depth(boxes, x, y) == 0.0
    for pad in s.pads.values():
        for q in lo.climb_points(s, pad):
            assert f.segment_inside(pad, q)
            n = 50
            assert all(tool.depth(boxes, pad[0] + (q[0] - pad[0]) * k / n, pad[1] + (q[1] - pad[1]) * k / n) == 0.0
                       for k in range(n + 1))
    assert sum(bool(lo.climb_points(s, p)) for p in s.pads.values()) >= len(s.pads) // 2
    for x, y, _z in rs.report_points(s, rs.Report.from_scenario(SC)):
        assert tool.depth(boxes, x, y) == 0.0
    # a successor schedule carries the fence
    u = s.with_tmax(1200.2, 900.0)
    succ = u.successor or u
    assert getattr(succ, "fence", None) is f


def test_an_old_spot_beside_the_apron_is_gone():
    """Before 07 D263 the 500 m schedule's spots included points west of the apron's front edge, beside the pads."""
    s = cv.schedule_from_scenario(SC, MAN, 100.0, EP.r_safe_m, EP.t_max_battery_s, None)
    gx = MAN.gcs_pose_enu[0]
    assert not [q for q in lo.candidate_spots(s) if q[0] < gx + 15.0]
    assert math.isfinite(len(lo.candidate_spots(s)))


def test_the_safety_layer_turns_a_drone_away_from_the_corner():
    """A drone in the corridor flying west past the apron's side is held inside: its stopping point stays in the shape."""
    import numpy as np
    from cdawn.autonomy.safety import SafetyConfig, SafetyLayer, stopping_distance
    shape = geofence.from_scenario(SC, MAN)
    air = Airspace.derive(MAN, 20.0, 5.0, SC.num("world.gcs.pads.spacing_m"), shape=shape)
    cfg = SafetyConfig.from_scenario(SC)
    lay = SafetyLayer(cfg, air)
    x_front = shape.main[0]                       # the apron's front edge
    y_side = shape.boxes[1][3]                    # the apron's side
    pos = np.array([x_front + 3.0, y_side + 15.0, 45.0])
    sp = lay.filter(0.0, 1, pos, np.array([-8.0, -2.0, 0.0]), [], -1e9)
    v = sp.vel[:2]
    hs = float(np.linalg.norm(v))
    stop = stopping_distance(hs, cfg.a_max, cfg.response_tau, cfg.response_delay) + 0.5 * hs
    nxt = pos[:2] + (v / hs * stop if hs > 1e-6 else 0.0)
    assert shape.contains(nxt[0], nxt[1])


def test_clamp_path_never_crosses_the_corner():
    f = geofence.derive((-500, 500, -500, 500), _pads_1km(), 6.0, 3.0)
    rnd = random.Random(11)
    for _ in range(4000):
        p = (rnd.uniform(-630, -560), rnd.uniform(-60, 60))
        if not f.contains(*p):
            continue
        q = (p[0] + rnd.uniform(-30, 30), p[1] + rnd.uniform(-30, 30))
        c = f.clamp_path(p, q, 1.0)
        assert f.segment_inside(p, c, 0.0, step=0.25), (p, q, c)
    assert f.clamp_path((-598, 35), (-610, 25), 1.0)[0] >= -599.0 - 1e-9     # slides along the front edge
    assert f.clamp_path((-598, 15), (-610, 10), 1.0) == (-610.0, 10.0)
