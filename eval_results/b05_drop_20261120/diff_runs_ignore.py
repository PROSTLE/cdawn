"""B05 review F2: `../b05_stall_20261120/diff_runs.py` (07 D178's event-by-event comparison of the same flights on two
trees) with named event types left out of both sides as well, for a change meant to remove exactly those events.
    python eval_results/b05_drop_20261120/diff_runs_ignore.py <old out dir> <new out dir> <ev,ev,...>"""
import collections, json, re, sys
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


def main(a, b, ignore):
    la, lb = logs(a), logs(b)
    print(f"{len(la)} logs in old, {len(lb)} in new; only in one: {sorted(set(la) ^ set(lb))}")
    bad = lines = 0
    gone = collections.Counter()
    for k in sorted(set(la) & set(lb)):
        ra = [json.loads(x) for x in la[k].read_text().splitlines()]
        rb = [json.loads(x) for x in lb[k].read_text().splitlines()]
        gone.update({"old": sum(e.get("ev") in ignore for e in ra), "new": sum(e.get("ev") in ignore for e in rb)})
        ea = [clean(e) for e in ra if e.get("ev") != "provenance" and e.get("ev") not in ignore]
        eb = [clean(e) for e in rb if e.get("ev") != "provenance" and e.get("ev") not in ignore]
        lines += len(ea)
        if ea != eb:
            bad += 1
            i = next((i for i, (x, y) in enumerate(zip(ea, eb)) if x != y), min(len(ea), len(eb)))
            print("DIFFERS", k, len(ea), len(eb), "first at line", i + 1)
            if i < min(len(ea), len(eb)):
                print("  old", json.dumps(ea[i])[:300]); print("  new", json.dumps(eb[i])[:300])
    n = len(set(la) & set(lb))
    print(f"{n - bad} of {n} logs identical ({lines} lines) apart from {sorted(ignore)}: old {gone['old']}, new {gone['new']} "
          f"of those; dropped: provenance events, fields {sorted(WALL)}")


main(sys.argv[1], sys.argv[2], set(sys.argv[3].split(",")))
