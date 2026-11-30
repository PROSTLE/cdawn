"""Gate 2 (twin): every record's metrics, schedule_flown and dist_events equal the 91f002d record of the same flight.
    python compare_identity.py <new rec dir> <91f rec dir> <list file>"""
import json, sys
from pathlib import Path
new, old, lst = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
bad = n = 0
for line in lst.read_text().split():
    rc, s, p = line.split(":")
    t = f"conveyor_{p}_r{rc}_s{s}.json"
    a, b = new / t, old / t
    if not a.exists() or not b.exists():
        print("MISSING", t, a.exists(), b.exists()); bad += 1; continue
    A, B = json.loads(a.read_text()), json.loads(b.read_text())
    diff = [k for k in ("metrics", "schedule_flown", "dist_events") if A.get(k) != B.get(k)]
    fa, fb = json.loads((new / f"fence_{t}").read_text()), json.loads((old / f"fence_{t}").read_text())
    if fa.get("drones_outside") != 0:
        diff.append("fence")
    n += 1
    if diff:
        bad += 1
        print("DIFF", t, diff)
        for k in diff:
            if k in ("metrics",):
                print("   ", {x: (A[k].get(x), B[k].get(x)) for x in set(A[k]) | set(B[k]) if A[k].get(x) != B[k].get(x)})
    else:
        print("SAME", t)
print(f"{n} compared, {bad} differ or missing:", "PASS" if bad == 0 and n == len(lst.read_text().split()) else "FAIL")
