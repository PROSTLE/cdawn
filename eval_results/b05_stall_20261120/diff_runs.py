"""07 D178: the same flights on two trees, compared event by event. Logs are matched by name less the start time;
the `provenance` event (paths, code version, wall start) and fields that hold wall time (WALL) are dropped first;
every other field of every event must be equal.
    python eval_results/b05_stall_20261120/diff_runs.py <old out dir> <new out dir>"""
import json, re, sys
from pathlib import Path

WALL = {"design_wall_s", "wall_s", "wall", "started", "created", "time_utc", "code_version", "git", "platform", "python",
        "host", "dirty", "log_dir", "path"}


def logs(d):
    out = {}
    for p in Path(d).rglob("*.jsonl"):
        key = re.sub(r"_\d{8}T\d{6}", "", str(p.relative_to(d)))
        out[key] = p
    return out


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if k not in WALL}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


def main(a, b):
    la, lb = logs(a), logs(b)
    print(f"{len(la)} logs in old, {len(lb)} in new; only in one: {sorted(set(la) ^ set(lb))}")
    bad = 0
    lines = 0
    for k in sorted(set(la) & set(lb)):
        ea = [clean(e) for e in map(json.loads, la[k].read_text().splitlines()) if e.get("ev") != "provenance"]
        eb = [clean(e) for e in map(json.loads, lb[k].read_text().splitlines()) if e.get("ev") != "provenance"]
        lines += len(ea)
        if ea != eb:
            bad += 1
            i = next((i for i, (x, y) in enumerate(zip(ea, eb)) if x != y), min(len(ea), len(eb)))
            print("DIFFERS", k, len(ea), len(eb), "first at line", i + 1)
            if i < min(len(ea), len(eb)):
                print("  old", json.dumps(ea[i])[:300]); print("  new", json.dumps(eb[i])[:300])
    print(f"{len(set(la) & set(lb)) - bad} of {len(set(la) & set(lb))} logs identical ({lines} lines), dropped: provenance events, fields {sorted(WALL)}")


main(sys.argv[1], sys.argv[2])
