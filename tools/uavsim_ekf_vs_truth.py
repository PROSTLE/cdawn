#!/usr/bin/env python3
"""After a run: how far was the autopilot's position estimate from the judges' truth? (docs/10 §8)

Run inside the organisers' container, **after `uavsim down`** (the pose log is off limits during
a run, S17):

    python3 tools/uavsim_ekf_vs_truth.py <run log dir or .tar.gz> <link.jsonl> [--vehicle NAME]

`link.jsonl` is what `tools/uavsim_one_drone.py` writes: one `tick` row per control step with our
telemetry position (ENU, from LOCAL_POSITION_NED) at simulation time `t` (autopilot boot time).
The judges' poses come from the organisers' own loader. The two clocks are aligned by the offset
(searched in 0.1 s steps over ±20 s) that minimises the mean horizontal error; the offset is
printed so it can be checked.
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import sys


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log")
    ap.add_argument("link_jsonl")
    ap.add_argument("--vehicle", help="track name (default: the vehicle in link.jsonl's start row)")
    ap.add_argument("--uavsim", default="/workspace/uavsim")
    ap.add_argument("--json", help="also write the result here")
    args = ap.parse_args()

    sys.path.insert(0, args.uavsim)
    from uavsim.review import load

    rows = [json.loads(line) for line in open(args.link_jsonl, encoding="utf-8")]
    start = next(r for r in rows if r["ev"] == "start")
    name = args.vehicle or start["vehicle"]
    ticks = [r for r in rows if r["ev"] == "tick"]
    tr = load(args.log).tracks[name]

    def truth_at(t: float) -> list[float]:
        i = min(max(bisect.bisect_left(tr.t, t), 1), len(tr.t) - 1)
        a, b = tr.t[i - 1], tr.t[i]
        f = 0.0 if b == a else (t - a) / (b - a)
        return [tr.xyz[i - 1][k] + (tr.xyz[i][k] - tr.xyz[i - 1][k]) * f for k in range(3)]

    def errors(off: float) -> list[float]:
        out = []
        for r in ticks:
            p = truth_at(r["t"] + off)
            out.append(math.hypot(p[0] - r["pos"][0], p[1] - r["pos"][1]))
        return out

    best = min(((sum(e) / len(e), off / 10, e) for off in range(-200, 201) for e in [errors(off / 10)]),
               key=lambda x: x[0])
    mean, off, e = best
    es = sorted(e)
    dz = [truth_at(r["t"] + off)[2] - r["pos"][2] for r in ticks]
    res = {"vehicle": name, "ticks": len(e), "clock_offset_s": off, "h_mean_m": mean,
           "h_median_m": es[len(es) // 2], "h_p95_m": es[int(0.95 * (len(es) - 1))], "h_max_m": es[-1],
           "v_mean_m": sum(dz) / len(dz)}
    print(json.dumps(res, indent=1))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
