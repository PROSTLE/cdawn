"""B05 review F3's third gate item: the same flights on two trees, event by event (07 D178's comparison,
`../b05_stall_20261120/diff_runs.py`), split by whether the flight holds a `T_MAX_BATTERY` drop (a `conveyor_tmax`
event in the old log). Flights without a drop must be identical; flights with one may differ (07 D182, D183 change
only the drop path) and are listed with their first difference.

    python eval_results/b05_f3_20261120/nodrop_diff.py <old out dir> <new out dir>
"""
import json
import re
import sys
from pathlib import Path

WALL = {"design_wall_s", "wall_s", "wall", "started", "created", "time_utc", "code_version", "git", "platform", "python",
        "host", "dirty", "log_dir", "path"}


def logs(d):
    return {re.sub(r"_\d{8}T\d{6}", "", str(p.relative_to(d))): p for p in Path(d).rglob("*.jsonl")}


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if k not in WALL}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


def events(p):
    return [clean(e) for e in map(json.loads, p.read_text().splitlines()) if e.get("ev") != "provenance"]


def main(a, b):
    la, lb = logs(a), logs(b)
    both = sorted(set(la) & set(lb))
    print(f"{len(la)} logs in old, {len(lb)} in new; only in one: {sorted(set(la) ^ set(lb))}")
    stats = {False: [0, 0, 0], True: [0, 0, 0]}          # drop -> [logs, identical, lines]
    for k in both:
        # a flight holds a drop if its events log does: the judge log beside it never carries `conveyor_tmax`
        ev = la[k].parent / "events.jsonl"
        drop = '"conveyor_tmax' in (ev if ev.exists() else la[k]).read_text()
        ea, eb = events(la[k]), events(lb[k])
        s = stats[drop]
        s[0] += 1
        s[2] += len(ea)
        if ea == eb:
            s[1] += 1
            continue
        i = next((i for i, (x, y) in enumerate(zip(ea, eb)) if x != y), min(len(ea), len(eb)))
        print(f"DIFFERS ({'drop' if drop else 'NO DROP'}) {k} {len(ea)} {len(eb)} first at line {i + 1}")
        if i < min(len(ea), len(eb)):
            print("  old", json.dumps(ea[i])[:240])
            print("  new", json.dumps(eb[i])[:240])
    for drop in (False, True):
        n, same, lines = stats[drop]
        print(f"{'with a drop' if drop else 'no drop'}: {same} of {n} logs identical ({lines} lines)")
    print(f"dropped before comparing: provenance events, fields {sorted(WALL)}")
    return 0 if stats[False][0] == stats[False][1] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
