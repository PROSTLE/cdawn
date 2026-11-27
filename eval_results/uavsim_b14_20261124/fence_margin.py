"""Closest any airborne drone came to the twin's geofence (`Airspace.fence_box`, the box the twin judges exits against,
as `../km1000_20261123/fly.py` samples it), from a uavsim archive's pose log (`tools/uavsim_bag_check.py`'s reader;
airborne = more than 1 m above the drone's own lowest point, S47).
    python fence_margin.py <archive.tar.gz>"""
import json, math, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from uavsim_bag_check import find_bag, read_poses  # noqa: E402
from cdawn.eval.batch import make_sim  # noqa: E402
sim = make_sim({"scenario": "uavsim_forest_1000", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 24,
                "params": {}, "overrides": {}, "log_dir": tempfile.mkdtemp(), "use_tuned": False})
x0, x1, y0, y1 = sim.air.fence_box()
with tempfile.TemporaryDirectory() as d:
    rows = read_poses(find_bag(Path(sys.argv[1]), Path(d)))
zmin = {}
for _, ps in rows:
    for n, (x, y, z) in ps.items():
        zmin[n] = min(zmin.get(n, math.inf), z)
best = (math.inf, None)
for t, ps in rows:
    for n, (x, y, z) in ps.items():
        if z - zmin[n] > 1.0:
            m = min(x - x0, x1 - x, y - y0, y1 - y)
            if m < best[0]:
                best = (m, (n, round(t, 1), round(x, 1), round(y, 1)))
print(json.dumps({"fence_box": [x0, x1, y0, y1], "min_margin_m": round(best[0], 2), "where": best[1]}))
