import sys, tempfile, math
# B05 step 2: pose-log checks of the switch-off flight. python <this>.py <tools dir of e65d962> <archive>from pathlib import Path
sys.path.insert(0, sys.argv[1])
import uavsim_bag_check as b
with tempfile.TemporaryDirectory() as td:
    s = b.read_poses(b.find_bag(Path(sys.argv[2]), Path(td)))
a, c = "ardupilot_iris_gimbal_4", "ardupilot_iris_gimbal_2"
g = {n: min(ps[n][2] for _, ps in s if n in ps) for n in (a, c)}
best = None
for t, ps in s:
    if 830 <= t <= 860 and a in ps and c in ps:
        p, q = ps[a], ps[c]; d = math.dist(p, q)
        if best is None or d < best[0]: best = (d, t, p, q)
        if int(t * 2) % 4 == 0: print(round(t, 1), "d %.2f" % d, "z4 %.2f z2 %.2f" % (p[2] - g[a], q[2] - g[c]))
print("closest", best, "ground", g)
both = [(math.dist(ps[a], ps[c]), t) for t, ps in s if a in ps and c in ps and ps[a][2] > g[a] + 1.0 and ps[c][2] > g[c] + 1.0 and 800 < t < 900]
print("both more than 1 m up: closest", min(both) if both else None)
