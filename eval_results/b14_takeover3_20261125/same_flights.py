"""B14-6: flights of two commits event-identical. Standard library only. Pairs records of the same name in two records
dirs and compares their raw events.jsonl and judge.jsonl line by line, leaving out the `provenance` line (it names the
commit).

    python3 same_flights.py <records dir A> <root A holding runs/> <records dir B> <root B holding runs/>

Each side reads its own root: the two flight worktrees name their run dirs alike.
"""
import json, sys
from pathlib import Path

a_dir, a_root, b_dir, b_root = (Path(x) for x in sys.argv[1:5])


def lines(root, r, name):
    d = root / r["run_dir"]
    return [l for l in open(d / name) if '"ev": "provenance"' not in l]


ok = bad = 0
for f in sorted(b_dir.glob("*.json")):
    g = a_dir / f.name
    if not g.exists():
        print("not in", a_dir.name, f.name)
        continue
    a, b = json.loads(g.read_text()), json.loads(f.read_text())
    same = all(lines(a_root, a, n) == lines(b_root, b, n) for n in ("events.jsonl", "judge.jsonl"))
    print(f"{f.stem}: {'identical' if same else 'DIFFERENT'} ({len(lines(a_root, a, 'events.jsonl'))} events)")
    ok += same; bad += not same
print(f"\n{ok} identical, {bad} different")
