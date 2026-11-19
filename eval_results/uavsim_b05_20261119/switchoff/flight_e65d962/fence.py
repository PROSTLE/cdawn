import sys, tempfile
# B05 step 2: pose-log checks of the switch-off flight. python <this>.py <tools dir of e65d962> <archive>from pathlib import Path
sys.path.insert(0, sys.argv[1])
import uavsim_bag_check as b
with tempfile.TemporaryDirectory() as td:
    s = b.read_poses(b.find_bag(Path(sys.argv[2]), Path(td)))
# B10 review's fence box (recompute.py): x -399..250, y -250..250, every pose
xs = [(p[0], t, n) for t, ps in s for n, p in ps.items()]; ys = [(p[1], t, n) for t, ps in s for n, p in ps.items()]
print("west %.2f east %.2f south %.2f north %.2f m" % (min(xs)[0] + 399, 250 - max(xs)[0], min(ys)[0] + 250, 250 - max(ys)[0]))
print("east-most", max(xs)[1:], "north-most", max(ys)[1:], "south-most", min(ys)[1:])
