"""B05 step 2: the switched-off drone from the pose log: closest airborne neighbour from the switch-off to touchdown, and
its last pose.   python d16.py <tools dir of e65d962> <archive>"""
import sys, tempfile, math
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import uavsim_bag_check as b
with tempfile.TemporaryDirectory() as td:
    s = b.read_poses(b.find_bag(Path(sys.argv[2]), Path(td)))
v = "ardupilot_iris_gimbal_16"
g = {n: min(ps[n][2] for _, ps in s if n in ps) for n in s[0][1]}
best, down = None, None
for t, ps in s:
    if t < 723.0 or v not in ps:
        continue
    p = ps[v]
    if p[2] <= g[v] + 1.0:
        down = down or (t, p); continue
    for n, q in ps.items():
        if n != v and q[2] > g[n] + 1.0:
            d = math.dist(p, q)
            if best is None or d < best[0]: best = (round(d, 2), round(t, 2), n)
print("closest airborne neighbour after the switch-off (pose time 723 s on):", best)
print("first pose within 1 m of the ground:", down[0], [round(x, 2) for x in down[1]])
print("spot (-296.0, -74.6): offset %.2f m" % math.dist(down[1][:2], (-296.0, -74.6)))
