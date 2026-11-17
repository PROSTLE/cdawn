"""Reviewer: how far ArduCopter runs past a point it was braked toward, from the pose log."""
import json, math, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from uavsim_bag_check import find_bag, read_poses
d, archive = sys.argv[1], sys.argv[2]
ev = [json.loads(l) for l in (Path(d) / "events.jsonl").open()]
start = ev[0]; holds = start["hold_points"]; brake = start["args"].get("brake")
hs = next(e["t"] for e in ev if e.get("ev") == "hold_start")
with tempfile.TemporaryDirectory() as tmp:
    samples = read_poses(find_bag(Path(archive), Path(tmp)))
out = []
for n, h in holds.items():
    pad = next(p[n] for _, p in samples if n in p)
    ux, uy = h[0] - pad[0], h[1] - pad[1]; L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
    reached, worst, vmax, prev = False, 0.0, 0.0, None
    for t, p in samples:
        if t > hs or n not in p: continue
        q = p[n]
        if prev is not None and t > prev[0]:
            vmax = max(vmax, math.hypot(q[0] - prev[1][0], q[1] - prev[1][1]) / (t - prev[0]))
        prev = (t, q)
        along = (q[0] - h[0]) * ux + (q[1] - h[1]) * uy          # metres past the hold point along the approach
        if math.hypot(q[0] - h[0], q[1] - h[1]) <= 1.0: reached = True
        if reached or along > 0: worst = max(worst, along)
    out.append((round(worst, 2), n.split("_")[-1], round(vmax, 1)))
out.sort(reverse=True)
print(f"{d.split('/')[-1]}: brake {brake} m/s2; run past the hold point (m), worst first: {[o[0] for o in out]}; top speed {max(o[2] for o in out)} m/s")
