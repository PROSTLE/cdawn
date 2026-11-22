"""07 D201 step 1: could a GCS order have reached the spare while it flew its bridge? From a run's events (uavsim
runner `events.jsonl.gz` or a twin `events.jsonl`): every ordered route (bridge or rejoin), its launch and landing, and
the stretches its drone was airborne with and without a route to the mast (the `topology` events' `connected` list,
which is the radio model's own reachability from the GCS); then, at a given time, who is airborne and who is connected.
    python reach_check.py <events> [--at 721.6] [--drone ardupilot_iris_gimbal_19]
"""
import argparse, gzip, json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("events")
ap.add_argument("--at", type=float, action="append", default=[])
ap.add_argument("--drone", action="append", default=[])
a = ap.parse_args()
p = Path(a.events)
op = gzip.open if p.suffix == ".gz" else open
ev = [json.loads(x) for x in op(p, "rt") if x.strip()]
top = [e for e in ev if e.get("ev") == "topology"]
orders = [e for e in ev if e.get("ev") == "bridge_ordered"]
print("ordered routes (t, drone, entry, launch t0, t_join, t_leave, t_land, rejoin):")
for e in orders:
    print(f"  {float(e['t']):8.1f} {e['drone']:>26} entry {e['entry']:>3} t0 {e['t0']:7.1f} join {e['t_join']:7.1f} "
          f"leave {e['t_leave']:7.1f} land {e['t_land']:7.1f} {'rejoin' if e.get('rejoin') else 'bridge'}")
for e in ev:
    if e.get("ev") in ("bridge_launch", "bridge_down", "switched_off", "bridge_replaced", "bridge_replaced_taken"):
        print(f"  {float(e['t']):8.1f} {e['ev']} {e.get('drone')} entry {e.get('entry', '')}")
drones = a.drone or sorted({e["drone"] for e in orders})
for d in drones:
    print(f"\n{d}: airborne / route to the mast, by stretch")
    prev, t_prev = None, None
    for e in top:
        st = (d in e["airborne"], d in e["connected"])
        if st != prev:
            if prev is not None and prev[0]:
                print(f"  {t_prev:8.1f} - {float(e['t']):8.1f}  airborne, {'connected' if prev[1] else 'NO route to the mast'}")
            prev, t_prev = st, float(e["t"])
for t in a.at:
    e = min(top, key=lambda e: abs(float(e["t"]) - t))
    print(f"\nat {float(e['t']):.1f}: airborne {len(e['airborne'])}, connected {len(e['connected'])}")
    print("  airborne, no route:", sorted(set(e["airborne"]) - set(e["connected"])))
    print("  connected:", sorted(e["connected"]))
