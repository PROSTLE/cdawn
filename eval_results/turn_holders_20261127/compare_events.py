"""07 D246, twin only: compare two twin runs' raw `events.jsonl` event by event (provenance and wall-clock fields left
out). Usage: python compare_events.py <before events.jsonl> <after events.jsonl>. Prints `identical` or the first
differences and the count of events only one run has, by kind."""
from __future__ import annotations

import json
import sys
from collections import Counter

SKIP_EV = {"provenance"}
WALL = {"wall_s", "wall_start_utc", "code_version", "run_dir", "wall", "step_wall_s"}


def load(p: str) -> list[str]:
    out = []
    for line in open(p, encoding="utf-8"):
        e = json.loads(line)
        if e.get("ev") in SKIP_EV:
            continue
        out.append(json.dumps({k: v for k, v in e.items() if k not in WALL}, sort_keys=True))
    return out


def main(a: str, b: str) -> None:
    ea, eb = load(a), load(b)
    if ea == eb:
        print(f"identical: {len(ea)} events")
        return
    i = next((k for k, (x, y) in enumerate(zip(ea, eb)) if x != y), min(len(ea), len(eb)))
    print(f"DIFFERENT: {len(ea)} against {len(eb)} events; first difference at event {i}")
    for x, y in list(zip(ea, eb))[i:i + 3]:
        print("  before:", x[:300])
        print("  after: ", y[:300])
    ca, cb = Counter(ea), Counter(eb)
    only_a = Counter(json.loads(x)["ev"] for x in (ca - cb).elements())
    only_b = Counter(json.loads(x)["ev"] for x in (cb - ca).elements())
    print("  only before, by kind:", dict(only_a.most_common(12)))
    print("  only after, by kind: ", dict(only_b.most_common(12)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
