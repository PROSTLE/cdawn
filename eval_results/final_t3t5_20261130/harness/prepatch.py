"""Move records written before the harness kept `network` and `dist_events` into prepatch_<world>/ and print their jobs
(set mode R_COMM seed profile) so they are flown again with the same harness (same seed, same flight)."""
import json, re, sys
from pathlib import Path
rec, setname = Path(sys.argv[1]), sys.argv[2]
old = rec.parent / ("prepatch_" + rec.name.split("_", 1)[1]); old.mkdir(exist_ok=True)
for p in sorted(rec.glob("*.json")):
    r = json.loads(p.read_text())
    if "dist_events" in r:
        continue
    p.rename(old / p.name)
    print(setname, r["mode"], f"{r['R_COMM']:g}", r["seed"], r["profile"])
