#!/usr/bin/env python3
"""W2.2 check (B03 step 3): was each report delivered only once a radio route to the GCS existed?

    python tools/uavsim_report_route.py <runner events.jsonl> [--scenario uavsim_forest_1000]

Reads a `cdawn.backends.uavsim.runner` log (any machine). For every `gcs_report` it prints the
detecting drone's state rows from detection to delivery: whether our radio model gave it a route
(`connected`, `hops`), its 3D distance to the GCS antenna (manifest pose from the log's
`provenance`, mast height `comms.gcs_antenna_m`) and to every other drone, against `R_COMM`.

A report passes when every state row strictly before delivery shows no route and the first row at
or after delivery shows one. The state rows come once per `mission.telemetry_log_period_s`, so
the moment the route appeared is known only to within that period: the log does not record the
network's per-tick edge set.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.config import load_scenario  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("events", type=Path)
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--gcs", help="GCS pose x,y,z (default: world.gcs.pose_enu of the scenario)")
    args = ap.parse_args()
    sc = load_scenario(args.scenario)
    g = [float(v) for v in args.gcs.split(",")] if args.gcs else [float(v) for v in sc.get("world.gcs.pose_enu")]
    mast = (g[0], g[1], g[2] + sc.num("comms.gcs_antenna_m"))

    rows, reports, r_comm = [], [], None
    for line in args.events.open(encoding="utf-8"):
        e = json.loads(line)
        if e.get("ev") == "state" and "drones" in e:
            rows.append(e)
        elif e.get("ev") == "gcs_report":
            reports.append(e)
        elif e.get("ev") == "provenance":
            r_comm = (e.get("params") or {}).get("R_COMM")
    ok_all = True
    for rep in reports:
        n, t0, t1 = rep["drone"], rep["t_detect"], rep["t"]
        print(f"report {rep['key']}: detected {t0} s, delivered {t1:.2f} s ({t1 - t0:.1f} s later); R_COMM {r_comm} m")
        print("  t (s)    route  hops  to GCS mast (m)  nearest other drone (m, connected?)")
        before, after = [], None
        for r in rows:
            if r["t"] < t0 - 1e-6:
                continue
            d = r["drones"][n]
            p = d["pos"]
            others = [(math.dist(p, v["pos"]), v["connected"]) for k, v in r["drones"].items() if k != n]
            near = min(others) if others else (math.nan, None)
            print(f"  {r['t']:7.2f}  {str(d['connected']):5}  {str(d['hops']):4}  {math.dist(p, mast):15.1f}"
                  f"  {near[0]:.1f} ({near[1]})")
            if r["t"] < t1:
                before.append(d["connected"])
            else:
                after = d["connected"]
                break
        ok = bool(before) and not any(before) and after is True
        ok_all &= ok
        print(f"  → {'PASS' if ok else 'FAIL'}: {len(before)} rows before delivery, route in "
              f"{sum(map(bool, before))} of them; first row after delivery: route {after}")
    if not reports:
        print("no gcs_report in this log")
    return 0 if ok_all and reports else 1


if __name__ == "__main__":
    raise SystemExit(main())
