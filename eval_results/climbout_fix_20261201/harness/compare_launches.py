"""Outer-search launches (twin), flight by flight: the new code's ev_<tag>.jsonl against ab2a26b's (35b0e74's flying
code; with no emergency mark the same decisions as 91f002d, identity 24/24 in emergency_dispatch_20261201). Launches =
`excursion_launch` events; the k-th launch of one flight is paired with the k-th of the other.
    python3 compare_launches.py <new rec dir> <ref ev dir>"""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path
new, ref = Path(sys.argv[1]), Path(sys.argv[2])
def launches(p):
    return sorted(json.loads(l)["t"] for l in p.open() if '"ev": "excursion_launch"' in l)
cells = defaultdict(lambda: {"n": 0, "new": 0, "old": 0, "dropped": 0, "added": 0, "shift": []})
for p in sorted(ref.glob("ev_*.jsonl")):
    q = new / p.name
    if not q.exists() or not (new / ("fence_" + p.name[3:-6] + ".json")).exists():
        continue
    a, b = launches(q), launches(p)
    tag = p.name[3:-6]; prof, rc = tag.split("_r")[0][9:], tag.split("_r")[1].split("_")[0]
    c = cells[(rc, prof)]
    c["n"] += 1; c["new"] += len(a); c["old"] += len(b)
    c["dropped"] += max(0, len(b) - len(a)); c["added"] += max(0, len(a) - len(b))
    c["shift"] += [x - y for x, y in zip(a, b)]
print("| R_COMM | profile | flights | outer launches new / ab2a26b | fewer launches (flights summed) | k-th launch later by (median, mean s) | k-th launch later in |")
print("|---|---|---|---|---|---|---|")
T = {"n": 0, "new": 0, "old": 0, "dropped": 0, "shift": []}
for (rc, prof), c in sorted(cells.items(), key=lambda kv: (int(kv[0][0]), kv[0][1])):
    sh = c["shift"]; later = sum(1 for x in sh if x > 0.5)
    print(f"| {rc} | {prof} | {c['n']} | {c['new']} / {c['old']} | {c['dropped']} | "
          f"{st.median(sh) if sh else float('nan'):.1f}, {st.mean(sh) if sh else float('nan'):.1f} | {later} of {len(sh)} |")
    for k in ("n", "new", "old", "dropped"):
        T[k] += c[k]
    T["shift"] += sh
sh = T["shift"]
print(f"\nall: {T['n']} flights, launches {T['new']} / {T['old']}, fewer launches summed {T['dropped']}, "
      f"k-th launch later by median {st.median(sh) if sh else float('nan'):.1f} s, mean {st.mean(sh) if sh else float('nan'):.1f} s")
