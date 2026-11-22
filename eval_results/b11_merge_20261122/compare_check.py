"""B04's check set on two trees: every result *.json under each out dir compared field by field, `run_dir` and `wall_s`
(and any key holding a path or wall time) ignored. Usage: python compare_check.py <dir A> <dir B>"""
import json, sys
from pathlib import Path

A, B = Path(sys.argv[1]), Path(sys.argv[2])
SKIP = {"run_dir", "wall_s", "log_dir", "out", "wall_time_s", "started", "finished"}


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if k not in SKIP}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


fa = {p.relative_to(A) for p in A.rglob("*.json") if "logs" not in p.parts}
fb = {p.relative_to(B) for p in B.rglob("*.json") if "logs" not in p.parts}
same, diff = [], []
for rel in sorted(fa & fb):
    (same if clean(json.load(open(A / rel))) == clean(json.load(open(B / rel))) else diff).append(str(rel))
print(f"{len(same)} of {len(fa & fb)} result files identical ({', '.join(sorted(SKIP))} ignored)")
for d in diff:
    print("DIFFERS:", d)
for rel in sorted(fa ^ fb):
    print("ONLY IN", "A" if rel in fa else "B", rel)
