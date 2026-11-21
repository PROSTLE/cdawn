"""07 D197: per-flight result files (*.json, from fly_gate.py / fly.py / fly_extra.py) of the same flights on two trees,
compared field by field after dropping the fields that hold paths or wall time (DROP). Event logs are compared with
eval_results/b05_stall_20261120/diff_runs.py.
    python eval_results/airspace_20261121/compare_json.py <old out dir> <new out dir>"""
import json
import sys
from pathlib import Path

DROP = {"run_dir", "wall_s", "log_dir", "path", "design_wall_s", "started", "created", "code_version", "git", "dirty",
        "host", "platform", "python"}


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if k not in DROP}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


def files(d):
    return {str(p.relative_to(d)): p for p in Path(d).rglob("*.json") if "logs" not in p.parts}


a, b = files(sys.argv[1]), files(sys.argv[2])
print(f"{len(a)} result files in old, {len(b)} in new; only in one: {sorted(set(a) ^ set(b))}")
same = 0
for k in sorted(set(a) & set(b)):
    x, y = clean(json.loads(a[k].read_text())), clean(json.loads(b[k].read_text()))
    if x == y:
        same += 1
    else:
        keys = sorted(k2 for k2 in set(x) | set(y) if x.get(k2) != y.get(k2)) if isinstance(x, dict) else ["(list)"]
        print("DIFFERS", k, "fields:", keys[:12])
print(f"{same} of {len(set(a) & set(b))} result files identical, dropped fields {sorted(DROP)}")
