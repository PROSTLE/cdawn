#!/usr/bin/env python3
"""Tables for B03 step 2 from `tools/uavsim_apron_test.py` outputs (any machine, no ROS 2).

    python tools/uavsim_apron_table.py eval_results/uavsim_apron_<date>/run*  [--json out.json]

Each folder holds the tool's `summary.json` and `bag_check.json` (`tools/uavsim_bag_check.py`).
Prints one row per landing (arrival over the pad on the return layer → disarm, and where the time
went) and per take-off interval, then the two scenario values B03 hands to B02:

- `apron.landing_budget_s` = worst arrival → disarm over the runs with the default descent
  (within `uavsim.land_capture_r_m`), plus 20 % (B03 step 2);
- `apron.takeoff_cycle_s` = worst shortest-safe interval: the previous drone's take-off command
  to the moment it is `R_SAFE + separation_buffer_m` clear of the next drone's climb (when the
  next drone's launch is commanded).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

MARGIN = 1.2          # B03 step 2: worst value plus 20 %


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()

    land_rows, take_rows, run_rows = [], [], []
    for d in args.runs:
        s = json.loads((d / "summary.json").read_text())
        b = json.loads((d / "bag_check.json").read_text()) if (d / "bag_check.json").exists() else {}
        mode = "capture" if s["descend_r_m"] > 1.0 else "stall"
        if s.get("descent_override"):
            mode += f" at {s['descent_mps']} m/s (trial)"
        cp = b.get("closest_airborne_pair") or {}
        run_rows.append({"run": d.name, "mode": f"{mode} ({s['descend_r_m']} m)", "pass": s.get("pass"),
                         "closest_airborne_m": None if cp.get("d_m") is None else round(cp["d_m"], 2),
                         "longest_airborne_s": max((v.get("airborne_s", 0) for v in b.get("vehicles", {}).values()),
                                                   default=None)})
        for row in s.get("landings", []):
            land_rows.append({"run": d.name, "mode": mode, **row})
        order, marks = s["order"], s["marks"]
        for a, n in zip(order, order[1:]):
            ma, mn = marks.get(a, {}), marks.get(n, {})
            if "takeoff_cmd" in ma and "launch_cmd" in mn:
                take_rows.append({"run": d.name, "prev": a, "next": n,
                                  "prev_takeoff_to_clear_s": round(mn["launch_cmd"] - ma["takeoff_cmd"], 2),
                                  "prev_launch_to_next_launch_s": round(mn["launch_cmd"] - ma["launch_cmd"], 2)})

    def short(n: str) -> str:
        return n.rsplit("_", 1)[-1]

    print("| Run | Descent | Pass | Closest airborne pair (m) | Longest airborne (s) |")
    print("|---|---|---|---|---|")
    for r in run_rows:
        print(f"| {r['run']} | {r['mode']} | {r['pass']} | {r['closest_airborne_m']} | {r['longest_airborne_s']} |")
    print()
    print("| Run | Drone | Descent | Arrival → disarm (s) | Wait over pad (s) | Descent to hand-off (s) "
          "| Centring (s) | ArduCopter LAND (s) | Max wander in descent (m) | Pad error, telemetry (m) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in land_rows:
        print(f"| {r['run']} | {short(r['drone'])} | {r['mode']} | {r['arrival_to_disarm_s']} | {r['wait_over_pad_s']} "
              f"| {r['descent_s']} | {r['centring_s']} | {r['ardupilot_land_s']} | {r['max_wander_during_descent_m']} "
              f"| {r['pad_err_m_telemetry']} |")
    print()
    print("| Run | Previous → next | Previous take-off command → clear (s) | Launch → next launch (s) |")
    print("|---|---|---|---|")
    for r in take_rows:
        print(f"| {r['run']} | {short(r['prev'])} → {short(r['next'])} | {r['prev_takeoff_to_clear_s']} "
              f"| {r['prev_launch_to_next_launch_s']} |")
    out: dict = {"runs": run_rows, "landings": land_rows, "takeoffs": take_rows}
    for mode in ("capture", "stall"):
        a = [r["arrival_to_disarm_s"] for r in land_rows if r["mode"] == mode]
        if a:
            out[f"{mode}_arrival_to_disarm_s"] = {"n": len(a), "min": min(a), "max": max(a),
                                                 "mean": round(sum(a) / len(a), 2)}
    for mode in sorted({r["mode"] for r in land_rows} - {"capture", "stall"}):
        a = [r["arrival_to_disarm_s"] for r in land_rows if r["mode"] == mode]
        out[f"{mode}: arrival_to_disarm_s"] = {"n": len(a), "min": min(a), "max": max(a),
                                              "mean": round(sum(a) / len(a), 2)}
    cap = out.get("capture_arrival_to_disarm_s")
    if cap:
        out["apron.landing_budget_s"] = math.ceil(cap["max"] * MARGIN)
    if take_rows:
        out["apron.takeoff_cycle_s"] = math.ceil(max(r["prev_takeoff_to_clear_s"] for r in take_rows))
    print()
    print(json.dumps({k: v for k, v in out.items() if k not in ("runs", "landings", "takeoffs")}, indent=1))
    if args.json:
        args.json.write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
