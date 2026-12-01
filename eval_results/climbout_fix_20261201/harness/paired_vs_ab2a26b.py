"""Per-flight paired differences (twin): new rec dir against ab2a26b's records (35b0e74's flying code; 64 flights),
which isolates D265 + D266 from 35b0e74 -> 91f002d differences.
    python3 paired_vs_ab2a26b.py <new rec dir> <ab2a26b records dir>"""
import json, os, glob, sys
from collections import defaultdict
new, old = sys.argv[1], sys.argv[2]
c = defaultdict(lambda: [0, [0, 0, 0], [0, 0, 0], 0.0, 0, 0])
for p in sorted(glob.glob(old + "/conveyor_*.json")):
    f = os.path.basename(p); a = json.load(open(os.path.join(new, f)))["metrics"]; b = json.load(open(p))["metrics"]
    prof = f[9:].split("_r")[0]; r = f.split("_r")[1].split("_")[0]; k = c[(r, prof)]
    k[0] += 1; x = a["in_deadline"] - b["in_deadline"]; k[1][0 if x > 0 else 1 if x == 0 else 2] += 1; k[4] += x
    y = a["connectivity"] - b["connectivity"]; k[2][0 if y > 5e-4 else 1 if abs(y) <= 5e-4 else 2] += 1; k[3] += y
    k[5] += a["sites_found"] - b["sites_found"]
print("| R_COMM | profile | flights | sites diff (sum) | inside 10 s +/=/- (sum) | route to mast +/=/- (mean diff) |\n|---|---|---|---|---|---|")
for (r, p), k in sorted(c.items(), key=lambda kv: (int(kv[0][0]), kv[0][1])):
    print(f"| {r} | {p} | {k[0]} | {k[5]:+d} | {'/'.join(map(str, k[1]))} ({k[4]:+d}) | {'/'.join(map(str, k[2]))} ({k[3]/k[0]:+.4f}) |")
