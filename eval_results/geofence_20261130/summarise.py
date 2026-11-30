"""Twin only. Gate 1 table: the fix's records (fly15.py JSON + fence_watch.py fence_*.json) against the final batch's
records of the flying code (final_twin_20261129/rec_1km, code 217af60 = 81beeb5), seed by seed.
    python summarise.py <fix records dir> <baseline records dir> > gate1.md"""
import json, sys
from pathlib import Path

NEW, OLD = Path(sys.argv[1]), Path(sys.argv[2])
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
rows, agg = [], {}
for f in sorted(NEW.glob("conveyor_*.json")):
    n = json.loads(f.read_text()); o = OLD / f.name
    if not o.exists():
        continue
    o = json.loads(o.read_text())
    fw = NEW / f"fence_{f.stem}.json"
    fw = json.loads(fw.read_text()) if fw.exists() else {}
    mn, mo = n["metrics"], o["metrics"]
    hard = sum(int(mn.get(k) or 0) for k in HARD)
    key = (n["R_COMM"], n["profile"])
    a = agg.setdefault(key, {"n": 0, "sites": [0, 0], "in10": [0, 0], "conn": [0.0, 0.0], "minsep": 99.0, "hard": 0,
                             "exits_drones": 0, "max_out": 0.0, "same": 0})
    a["n"] += 1
    a["sites"][0] += mo["sites_found"]; a["sites"][1] += mn["sites_found"]
    a["in10"][0] += mo["in_deadline"]; a["in10"][1] += mn["in_deadline"]
    a["conn"][0] += mo["connectivity"]; a["conn"][1] += mn["connectivity"]
    a["minsep"] = min(a["minsep"], mn["min_sep_m"]); a["hard"] += hard
    a["exits_drones"] += fw.get("drones_outside", 0); a["max_out"] = max(a["max_out"], fw.get("max_depth_m", 0.0))
    same = (mo["sites_found"], mo["in_deadline"], mo["connectivity"]) == (mn["sites_found"], mn["in_deadline"], mn["connectivity"])
    a["same"] += same
    rows.append(f"| {n['R_COMM']:g} | {n['profile']} | {n['seed']} | {mo['sites_found']} → {mn['sites_found']} | "
                f"{mo['in_deadline']} → {mn['in_deadline']} | {mo['connectivity']:.4f} → {mn['connectivity']:.4f} | "
                f"{mo['min_sep_m']} → {mn['min_sep_m']} | {hard} | {fw.get('drones_outside', '?')} / "
                f"{fw.get('max_depth_m', '?')} | {mn['longest_sortie_s']} | {'same' if same else ''} |")
print("Twin only. Old = final batch on the flying code (217af60 = 81beeb5); new = the fix. Fence = drones ever outside "
      "the organisers' geofence / deepest (m), every pose, `fence_watch.py`.\n")
print("| R_COMM | profile | flights | sites old → new (sum) | inside 10 s old → new | route to the mast old → new (mean) | "
      "closest pair (min) | hard-constraint events | fence: drones outside / max m | sites, inside 10 s, route identical |")
print("|---|---|---|---|---|---|---|---|---|---|")
for (rc, p), a in sorted(agg.items()):
    k = a["n"]
    print(f"| {rc:g} | {p} | {k} | {a['sites'][0]} → {a['sites'][1]} | {a['in10'][0]} → {a['in10'][1]} | "
          f"{a['conn'][0]/k:.4f} → {a['conn'][1]/k:.4f} | {a['minsep']} | {a['hard']} | {a['exits_drones']} / "
          f"{a['max_out']} | {a['same']} of {k} |")
print("\n| R_COMM | profile | seed | sites | inside 10 s | route to the mast | closest pair (m) | hard-constraint events | "
      "fence: drones out / max m | longest sortie (s) | |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
print("\n".join(rows))
