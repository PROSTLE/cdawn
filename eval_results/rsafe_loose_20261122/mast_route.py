"""Issue 3 (07 D199 follow-up): where the route to the mast is lost as R_SAFE rises at the start of a run. From each
flight's event log alone (no project code): every `state` record (about 1 s apart) gives each drone's state, task,
position and whether it has a route to the mast (`connected`). Airborne = above 1 m. Disconnected airborne drone-seconds
are split by state/task, and by height band (the search layer, the return layer one separation up, other), with the
mean distance to the mast. Twin only.
    python eval_results/rsafe_loose_20261122/mast_route.py <out dir> [<repo root the run_dir paths are relative to>]"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

out = Path(sys.argv[1])
root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[2]
for f in sorted(out.glob("baseline_rc50_rs*_s1.json")):
    if "_f" in f.stem:
        continue
    r = json.loads(f.read_text())
    ev = [json.loads(line) for line in (root / r["run_dir"] / "events.jsonl").read_text().splitlines()]
    sch = next(e for e in ev if e.get("ev") == "conveyor_schedule")
    mast = next((e for e in ev if e.get("ev") == "provenance"), {}).get("gcs_xy")
    states = [e for e in ev if e.get("ev") == "state" and "drones" in e]
    air = 0.0
    off = defaultdict(float)
    dist = defaultdict(float)
    prev = None
    for e in states:
        dt = 0.0 if prev is None else e["t"] - prev
        prev = e["t"]
        for name, d in e["drones"].items():
            if d.get("status") != "ok" or d["pos"][2] <= 1.0:
                continue
            air += dt
            if d.get("connected"):
                continue
            key = f'{d["state"]} {d.get("task_kind") or d.get("task") or ""}'.strip()
            off[key] += dt
            dist[key] += dt * math.hypot(d["pos"][0], d["pos"][1])
    tot_off = sum(off.values())
    print(f'## R_SAFE {r["start"]["R_SAFE"]:g} m, spacing {r["relay_spacing_fraction"]:g}: route to the mast '
          f'{r["connectivity"]:.3f} (metrics), {1 - tot_off / air:.3f} from the state records; '
          f'disconnected {tot_off:.0f} of {air:.0f} airborne drone-s')
    for k, v in sorted(off.items(), key=lambda x: -x[1]):
        print(f"  {k:30s} {v:7.0f} s  {v / air:6.3f} of airborne  mean distance from the origin {dist[k] / v:6.1f} m")
    print()
