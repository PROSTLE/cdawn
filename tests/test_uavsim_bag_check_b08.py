"""Brief B08 additions to `tools/uavsim_bag_check.py` on synthetic pose samples: the route to the mast,
the height held on a layer, and the closest encounters."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import uavsim_bag_check as B  # noqa: E402

GCS = (0.0, 0.0, 3.0)


def _samples():
    """a hovers 80 m from the mast at 20 m; b flies out from a at 20 m then on to 260 m; c sits on its pad."""
    out = []
    for k in range(101):
        t = k * 0.1 * 10                                 # 0 .. 100 s, 1 s apart
        bx = 80.0 + 1.8 * t                              # 80 -> 260 m
        out.append((t, {"a": (80.0, 0.0, 20.0 if t > 0 else 0.0), "b": (bx, 0.0, 20.0 if t > 0 else 0.0),
                        "c": (5.0, 5.0, 0.0)}))
    return out


def test_route_share_counts_relays_and_cuts_beyond_range():
    s = _samples()
    z = {n: 0.0 for n in "abc"}
    r = B._route_share(s, z, 100.0, GCS)
    # a: always routed (80 m). b: routed through a while within 100 m of it (bx <= 180, t <= 55.6 s)
    assert r["share"] is not None and 0.75 < r["share"] < 0.80
    assert B._route_share(s, z, 60.0, GCS)["route_s"] == 0.0


def test_layers_take_level_samples_only():
    s = [(t * 0.1, {"a": (0.0, 0.0, min(20.0, t * 0.5))}) for t in range(400)]   # climb at 5 m/s, then hold 20 m
    v = B._layers(s, {"a": 0.0}, [20.0, 45.0])
    assert v["20"]["min_m"] == 20.0 and v["20"]["max_m"] == 20.0
    assert "45" not in v


def test_encounters_one_per_pass_closest_first():
    s = []
    for k in range(200):
        t = k * 0.5
        d = 30.0 - 25.0 * max(0.0, 1.0 - abs(t - 50.0) / 10.0)          # one pass closing to 5 m at t = 50
        s.append((t, {"a": (0.0, 0.0, 20.0), "b": (d, 0.0, 20.0), "c": (200.0, 0.0, 20.0)}))
    e = B._encounters(s, {n: 0.0 for n in "abc"}, 35.0, 3)
    assert e[0]["d_m"] == 5.0 and e[0]["t_s"] == 50.0 and (e[0]["a"], e[0]["b"]) == ("a", "b")
    assert [x["d_m"] for x in e] == sorted(x["d_m"] for x in e)
    assert sum(1 for x in e if (x["a"], x["b"]) == ("a", "b")) == 1
