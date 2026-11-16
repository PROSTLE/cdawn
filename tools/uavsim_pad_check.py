#!/usr/bin/env python3
"""After a run: did every drone come back to the pad it started on? (docs/05 W1.2, W2.6; 06 B6.1, B6.7)

Run inside the organisers' container, **after `uavsim down`** (it reads the judges' pose log,
which is off limits during a run, S17):

    python3 tools/uavsim_pad_check.py <run log dir or .tar.gz> [--uavsim /workspace/uavsim]

Uses the organisers' own loader (`uavsim.review.load`), so the poses are exactly what their
`uavsim review` reads. For each vehicle: first and last pose, the horizontal distance between
them, and whether that is inside the pad radius of their world (`uavsim.site.SiteLayout`).
Exit code 0 only if every vehicle ends within its pad radius of where it started.
"""
from __future__ import annotations

import argparse
import json
import math
import sys


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", help="run log directory or .tar.gz")
    ap.add_argument("--uavsim", default="/workspace/uavsim", help="organisers' uavsim checkout (for its loader)")
    ap.add_argument("--json", help="also write the result here")
    args = ap.parse_args()

    sys.path.insert(0, args.uavsim)
    from uavsim.review import load          # the organisers' code, read-only use
    from uavsim.site import SiteLayout

    pad_r = SiteLayout().pad_radius_m
    run = load(args.log)
    rows, ok = [], True
    for name, tr in run.tracks.items():
        (x0, y0, z0), (x1, y1, z1) = tr.xyz[0], tr.xyz[-1]
        d = math.hypot(x1 - x0, y1 - y0)
        within = d <= pad_r
        ok &= within
        rows.append({"vehicle": name, "start": (x0, y0, z0), "end": (x1, y1, z1), "t_end": tr.t[-1],
                     "offset_m": d, "pad_radius_m": pad_r, "on_own_pad": within})
        print(f"{name:28s} start ({x0:8.2f},{y0:7.2f}) end ({x1:8.2f},{y1:7.2f},{z1:5.2f})  "
              f"offset {d:5.2f} m  pad radius {pad_r} m  {'ON PAD' if within else 'OFF PAD'}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"run": run.info.get("team"), "vehicles": rows, "pass": ok}, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
