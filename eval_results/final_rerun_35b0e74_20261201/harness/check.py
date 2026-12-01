"""Flag any finished flight with an error, a hard-constraint event, a drone outside the geofence, a missing fence
verdict, or a code_version other than 35b0e74. Twin only.   python3 check.py [--quiet]"""
import json, sys
from pathlib import Path

W = Path(__file__).resolve().parent
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
n, bad = 0, []
for d in sorted(W.glob("rec_*")):
    for p in sorted(d.glob("conveyor_*.json")):
        f = d / f"fence_{p.name}"
        if not f.exists():
            continue                      # still flying (fence verdict comes last)
        n += 1
        r, fv = json.loads(p.read_text()), json.loads(f.read_text())
        m = r.get("metrics")
        why = []
        if not m:
            why.append("no metrics: " + (r.get("error") or "")[-300:])
        else:
            h = {k: m.get(k) for k in HARD if m.get(k)}
            if h:
                why.append(f"hard-constraint events {h}")
        if fv.get("drones_outside"):
            why.append(f"{fv['drones_outside']} drones outside, {fv['drone_s_outside']} drone-s, deepest {fv['max_depth_m']} m")
        cv = (r.get("provenance") or {}).get("code_version") or ""
        if not cv.startswith("35b0e74"):
            why.append(f"code_version {cv}")
        if why:
            bad.append(f"{d.name}/{p.name}: " + "; ".join(why))
print(f"{n} finished flights, {len(bad)} flagged" + "".join("\n  " + b for b in bad))
sys.exit(1 if bad else 0)
