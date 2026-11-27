"""07 D232's twin check: the same flights on two code trees must be event-identical. Compares each flight's `events.jsonl`
and `judge.jsonl` under `<root>/runs/km1000/<tag>/*/` (as `../km1000_20261123/fly.py` writes them), dropping only fields
that hold wall-clock time (any key with `wall` in it) and the `provenance` record (the run's start time and the tree's
paths).
    python compare_twin.py <old root> <new root>"""
import json, sys
from pathlib import Path


def load(p):
    out = []
    for line in p.read_text().splitlines():
        e = json.loads(line)
        if e.get("ev") == "provenance":
            continue
        out.append({k: v for k, v in e.items() if "wall" not in k})
    return out


old, new = Path(sys.argv[1]) / "runs/km1000", Path(sys.argv[2]) / "runs/km1000"
bad = 0
for d in sorted(old.iterdir()):
    for name in ("events.jsonl", "judge.jsonl"):
        a = sorted(d.glob(f"*/{name}")) or sorted(d.glob(name))
        b = sorted((new / d.name).glob(f"*/{name}")) or sorted((new / d.name).glob(name))
        if not a or not b:
            print(f"{d.name} {name}: missing ({len(a)} / {len(b)})"); bad += 1; continue
        ea, eb = load(a[-1]), load(b[-1])
        same = ea == eb
        bad += not same
        first = next((i for i, (x, y) in enumerate(zip(ea, eb)) if x != y), None)
        print(f"{d.name} {name}: {len(ea)} / {len(eb)} records, {'IDENTICAL' if same else f'DIFFER at {first}'}")
print("ALL IDENTICAL" if bad == 0 else f"{bad} differ")
