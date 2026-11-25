"""B14-5: undisturbed flights with the takeover switch on are event-identical to the same flights with it off. Standard
library only. Pairs `<tag>.json` with `<tag>_to.json` in the records dir, and compares their raw events.jsonl and
judge.jsonl line by line, leaving out the `provenance` line (it names the overrides).

    python3 identity.py <records dir> <root holding runs/> [<root> ...]
"""
import json, sys
from pathlib import Path

recs, roots = Path(sys.argv[1]), [Path(a) for a in sys.argv[2:]]


def lines(r, name):
    d = next(Path(x) / r["run_dir"] for x in roots if (Path(x) / r["run_dir"] / name).exists())
    return [l for l in open(d / name) if '"ev": "provenance"' not in l]


ok = bad = 0
for f in sorted(recs.glob("*_to.json")):
    off = f.with_name(f.name[:-len("_to.json")] + ".json")
    if not off.exists():
        print("no switch-off flight for", f.name)
        continue
    a, b = json.loads(off.read_text()), json.loads(f.read_text())
    same = all(lines(a, n) == lines(b, n) for n in ("events.jsonl", "judge.jsonl"))
    na = len(lines(a, "events.jsonl"))
    print(f"{f.name[:-8]}: {'identical' if same else 'DIFFERENT'} ({na} events)")
    ok += same; bad += not same
print(f"\n{ok} identical, {bad} different")
