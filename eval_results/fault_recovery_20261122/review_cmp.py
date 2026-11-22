# Reviewer's own comparison: every result .json of a set, base vs head, all fields but wall time, paths, commit.
import json, sys, glob, os, re
from pathlib import Path
SKIP = re.compile(r"wall|run_dir|code_version|log_dir|elapsed|^out$|path|commit|started|date", re.I)
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
def flat(x, p=""):
    if isinstance(x, dict):
        for k, v in x.items():
            if SKIP.search(k): continue
            yield from flat(v, f"{p}.{k}" if p else k)
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from flat(v, f"{p}[{i}]")
    else:
        yield p, x
def hard(j):
    m = j.get("metrics", j)
    return {k: m.get(k, j.get(k, 0)) for k in HARD if (m.get(k, j.get(k, 0)) or 0)}
base, head = Path(sys.argv[1]), Path(sys.argv[2])
fb = sorted(p.relative_to(base) for p in base.rglob("*.json") if "logs" not in p.parts)
fh = {p.relative_to(head) for p in head.rglob("*.json") if "logs" not in p.parts}
same = diff = 0; hard_head = []
for r in fb:
    if r not in fh: print("MISSING in head", r); continue
    a, b = json.load(open(base / r)), json.load(open(head / r))
    if hard(b): hard_head.append((str(r), hard(b)))
    da, db = dict(flat(a)), dict(flat(b))
    d = [k for k in sorted(set(da) | set(db)) if da.get(k) != db.get(k)]
    if not d: same += 1; continue
    diff += 1
    keys = [k for k in d if any(s in k for s in ("connectivity", "sites_found", "in_deadline", "min_sep", "longest_sortie", "all_home", "downtime_s"))
            and not k.startswith("metrics.")]
    print(f"DIFF {r} ({len(d)} fields):", "; ".join(f"{k} {da.get(k)} -> {db.get(k)}" for k in keys[:8]))
print(f"base files {len(fb)}, head files {len(fh)}, identical {same}, differ {diff}, head flights with hard-constraint counts > 0: {len(hard_head)} {hard_head}")
