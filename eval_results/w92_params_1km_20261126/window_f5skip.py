"""W9.2 F5 follow-up (07 D242), twin: share of airborne drone-seconds with a route to the mast in a time window, from each
record's `topology` events (the twin's radio graph every half second: `airborne`, and `connected` = airborne with a
route to the mast). An estimate of `metrics.py`'s `connectivity` restricted to the window,
used to show where the rise flights' route to the mast changes. Usage:
    python window_f5skip.py --t0 1200 --t1 1900 --root <repo> record.json [--root <repo> record.json ...]"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--t0", type=float, default=1200.0)
ap.add_argument("--t1", type=float, default=1900.0)
ap.add_argument("--root", action="append", required=True)
ap.add_argument("--run-base", action="append", default=None,
                help="optional, one per record: the folder that now holds the record's run_dir (logs moved)")
ap.add_argument("records", nargs="+")
a = ap.parse_intermixed_args()
assert len(a.root) == len(a.records)
print(f"| record | airborne drone-samples {a.t0:g}-{a.t1:g} s | share with a route | skips (step, why) |")
print("|---|---|---|---|")
for i, (root, rp) in enumerate(zip(a.root, a.records)):
    d = json.loads(Path(rp).read_text())
    run = Path(root) / d["run_dir"]
    if a.run_base and a.run_base[i] != "-":
        run = Path(a.run_base[i]) / Path(*Path(d["run_dir"]).parts[2:])
    air = con = 0
    skips = []
    for line in open(run / "events.jsonl"):
        e = json.loads(line)
        if e.get("ev") == "conveyor_skip":
            skips.append((e["step"], e.get("why", "switched_off")))
        if e.get("ev") != "topology" or not (a.t0 <= e["t"] < a.t1):
            continue
        ab = set(e.get("airborne", ()))
        air += len(ab)
        con += len(ab & set(e.get("connected", ())))
    print(f"| {Path(rp).name} | {air} | {con / air if air else float('nan'):.3f} | {skips} |")
