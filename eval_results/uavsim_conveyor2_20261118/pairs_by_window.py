"""Brief B09 flight 3: closest airborne pair (judges' poses, airborne = 1 m above the drone's lowest pose) during the
fill (before the chain is first whole, 355.7 s mission time from the runner's topology events) and with both drones
within 40 m of the apron centre. Run from a checkout of 487ddea:
    python eval_results/uavsim_conveyor2_20261118/pairs_by_window.py <archive> <t_start> <pose_minus_runner_s> <fill_end_mission_s>
"""
import itertools, math, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / "tools"))
from uavsim_bag_check import AIRBORNE_M, find_bag, read_poses
arc, t_start, off, fill_end = Path(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
with tempfile.TemporaryDirectory() as t:
    S = read_poses(find_bag(arc, Path(t)))
zmin = {}
for _, p in S:
    for n, x in p.items():
        zmin[n] = min(zmin.get(n, 1e9), x[2])
apron = (-362.0, 0.0)                                   # centre of the 24-pad grid in this manifest (x -374..-350, y -15..15)
best = {"fill": (1e9, None), "apron": (1e9, None)}
for t, p in S:
    mt = t - off - t_start
    air = {n: x for n, x in p.items() if x[2] > zmin[n] + AIRBORNE_M}
    for (a, xa), (b, xb) in itertools.combinations(air.items(), 2):
        d = math.dist(xa, xb)
        if mt < fill_end and d < best["fill"][0]:
            best["fill"] = (d, (round(mt, 1), a, b, [round(c, 1) for c in xa], [round(c, 1) for c in xb]))
        if math.dist(xa[:2], apron) < 40 and math.dist(xb[:2], apron) < 40 and d < best["apron"][0]:
            best["apron"] = (d, (round(mt, 1), a, b, [round(c, 1) for c in xa], [round(c, 1) for c in xb]))
for k, (d, w) in best.items():
    print(k, round(d, 2), w)
