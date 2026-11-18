"""B02 seventh review: a re-flown run against the worker's run of the same case, every field but the run's folder and
wall time (and `metrics.t`, the simulation's last tick). Prints the fields that differ.

    python compare_refly.py <mine.json> <worker's.json, or runs.jsonl:profile:rcomm:seed>
"""
import json
import sys

SKIP = {"run_dir", "wall_s"}


def load(p):
    if ".jsonl:" in p:
        f, prof, rc, seed = p.split(":")
        for l in open(f):
            r = json.loads(l)
            if r["profile"] == prof and float(r["job"]["params"]["R_COMM"]) == float(rc) and r["job"]["seed"] == int(seed):
                return {**r["conveyor"], "metrics": r["metrics"]}
        raise SystemExit(f"not found: {p}")
    return json.load(open(p))


a, b = load(sys.argv[1]), load(sys.argv[2])
diff = [(k, a.get(k), b.get(k)) for k in sorted(set(a) | set(b)) if k not in SKIP | {"metrics"} and a.get(k) != b.get(k)]
ma, mb = a.get("metrics", {}), b.get("metrics", {})
diff += [("metrics." + k, ma.get(k), mb.get(k)) for k in sorted(set(ma) | set(mb)) if ma.get(k) != mb.get(k)]
n = len(set(a) | set(b)) + len(set(ma) | set(mb))
print(f"{sys.argv[1].split('/')[-1]} vs {sys.argv[2].split('/')[-1]}: {n} fields, {len(diff)} differ")
for k, x, y in diff:
    print(f"  {k}: {str(x)[:120]}  |  {str(y)[:120]}")
