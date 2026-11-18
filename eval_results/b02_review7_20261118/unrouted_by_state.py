"""B02 seventh review: airborne drone-seconds with no route to the mast, by the drone's state, from the 1 s state rows
of a twin run (no cdawn import). The entrant waiting at the waiting point is in TAKEOFF (it is still its take-off).

    python unrouted_by_state.py <label=run log dir> [...]
"""
import collections
import json
import sys

for arg in sys.argv[1:]:
    label, d = arg.split("=", 1)
    rows = [e for e in map(json.loads, open(f"{d}/events.jsonl")) if e.get("ev") == "state" and "drones" in e]
    ts = [r["t"] for r in rows]
    dt = (ts[-1] - ts[0]) / max(len(ts) - 1, 1)
    air = 0.0
    off = collections.Counter()
    for r in rows:
        for v in r["drones"].values():
            if v["pos"][2] > 1.0 and v.get("status") != "failed":
                air += dt
                if not v.get("connected"):
                    off[v["state"]] += dt
    tot = sum(off.values())
    print(f"{label}: airborne {air:.0f} drone-s, without a route {tot:.0f} ({100 * tot / air:.2f} %); by state "
          + ", ".join(f"{k} {v:.0f} s ({100 * v / air:.2f} %)" for k, v in off.most_common()))
