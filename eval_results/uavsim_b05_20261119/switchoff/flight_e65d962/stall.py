import sys, math, tempfile
# B05 step 2: pose-log checks of the switch-off flight. python <this>.py <tools dir of e65d962> <archive>from pathlib import Path
sys.path.insert(0, sys.argv[1])
import uavsim_bag_check as b
src = Path(sys.argv[2])
with tempfile.TemporaryDirectory() as td:
    s = b.read_poses(b.find_bag(src, Path(td)))
# fence margin: min over airborne samples of 250 - max(|x|,|y|)
worst = (1e9, None)
for t, ps in s:
    for n, (x, y, z) in ps.items():
        if z > 1.0:
            m = 250 - max(abs(x), abs(y))
            if m < worst[0]: worst = (m, (t, n, x, y, z))
print("fence margin airborne", worst)
# speed and path during stall windows (pose clock ~ runner clock - 0.07)
for a, c in [(736.74, 757.82), (770.24, 789.87), (802.39, 813.49), (825.94, 836.12)]:
    sa = min(s, key=lambda r: abs(r[0] - a)); sc = min(s, key=lambda r: abs(r[0] - c))
    moves = sorted(((math.dist(sa[1][n][:2], sc[1][n][:2]), n) for n in sa[1] if n in sc[1] and sa[1][n][2] > 1), reverse=True)
    print(f"stall {a}-{c}: largest moves", [(round(d, 1), n.split('_')[-1]) for d, n in moves[:5]])
