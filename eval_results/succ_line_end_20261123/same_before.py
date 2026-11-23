"""07 D211: the row-2 twin flight with and without the fix, event by event (the `provenance` record skipped): identical
up to which mission second? Usage: python same_before.py <log dir A> <log dir B>"""
import json, sys


def load(d, f):
    return [e for e in (json.loads(l) for l in open(f"{d}/{f}")) if e.get("ev") != "provenance"]


for f in ("events.jsonl", "judge.jsonl"):
    a, b = load(sys.argv[1], f), load(sys.argv[2], f)
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    print(f"{f}: {i} of {len(a)} / {len(b)} records identical; first difference at t = "
          f"{a[i].get('t') if i < len(a) else None} ({a[i].get('ev') if i < len(a) else '-'}) / "
          f"{b[i].get('t') if i < len(b) else None} ({b[i].get('ev') if i < len(b) else '-'})")
