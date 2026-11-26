"""W9.2 F5 fix (07 D240), twin: where the route to the mast goes after a drop. From each record's `events.jsonl`, the
once-a-second `state` snapshots (per drone: `state`, `connected`, `pos`): airborne drone-seconds (height above 1 m,
not on the ground) and the share of them with a route to the mast, split into drones on an outer-search piece (state
`EXCURSION`, or `LANDING_OUT` with a piece order of their own) and the rest (the line, its land-outs, bridges). An
estimate of `metrics.py`'s `connectivity` (it integrates the topology at the radio tick; here 1 s samples), used only to
say which drones carry the change. Usage: python conn_split_f5.py --root <repo> record.json [--root <repo> record.json ...]"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", action="append", required=True)
ap.add_argument("records", nargs="+")
a = ap.parse_intermixed_args()
assert len(a.root) == len(a.records), "one --root per record"

print("| record | airborne drone-s | share with a route | line drone-s | line share | piece drone-s | piece share |")
print("|---|---|---|---|---|---|---|")
for root, rp in zip(a.root, a.records):
    d = json.loads(Path(rp).read_text())
    run = Path(root) / d["run_dir"]
    on_piece: set[str] = set()
    tot = {"all": [0, 0], "line": [0, 0], "piece": [0, 0]}
    for line in (run / "events.jsonl").read_text().splitlines():
        e = json.loads(line)
        ev = e.get("ev")
        if ev == "excursion_launch":
            on_piece.add(e["drone"])
        elif ev in ("excursion_down", "conveyor_landed_out"):
            on_piece.discard(e["drone"])
        elif ev == "state" and "drones" in e:
            for n, s in e["drones"].items():
                if s["pos"][2] <= 1.0 or s["state"] in ("PAD_READY", "LANDED_OUT", "DONE"):
                    continue
                k = "piece" if (s["state"] == "EXCURSION" or (n in on_piece and s["state"] == "LANDING_OUT")) else "line"
                for kk in ("all", k):
                    tot[kk][0] += 1
                    tot[kk][1] += bool(s.get("connected"))
    sh = {k: (v[1] / v[0] if v[0] else float("nan")) for k, v in tot.items()}
    print(f"| {Path(rp).name} | {tot['all'][0]} | {sh['all']:.3f} | {tot['line'][0]} | {sh['line']:.3f} "
          f"| {tot['piece'][0]} | {sh['piece']:.3f} |")
