"""Gate 2 table (twin): every T3 flight on the climb-out fix, with the same flight on 35b0e74 where the 35b re-run has
it. Hard-constraint events from the record's metrics; drones outside and closest pair from fence_watch.py's verdict.
    python3 summarise_gate2.py <rec dir> [35b rec dir] [code_version prefix]"""
import json, sys
from pathlib import Path
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
rec, old = Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None
cvp = sys.argv[3] if len(sys.argv) > 3 else ""
def load(d, name):
    p, f = d / name, d / f"fence_{name}"
    if not (p.exists() and f.exists()):
        return None
    return json.loads(p.read_text()), json.loads(f.read_text())
rows, bad = [], 0
print("| flight | R_SAFE | R_COMM | seed | sites | inside 10 s | route to mast | closest pair m (fence_watch) | hard events | drones outside | code | 35b0e74: closest pair m, hard events |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for p in sorted(rec.glob("conveyor_*.json"), key=lambda p: (p.stem.split("_t3_")[1], int(p.stem.split("_r")[1].split("_")[0]), int(p.stem.split("_s")[1].split("_")[0]))):
    got = load(rec, p.name)
    if got is None:
        continue
    r, fv = got
    m = r.get("metrics") or {}
    ev = {k: m.get(k) for k in HARD if m.get(k)}
    cv = (r.get("provenance") or {}).get("code_version", "")[:7]
    o = load(old, p.name) if old else None
    os_ = "not flown" if o is None else f"{o[1]['min_sep_m']:.2f}, {sum((o[0].get('metrics') or {}).get(k) or 0 for k in HARD)}"
    rs = (r.get("params_extra") or {}).get("R_SAFE")
    flag = bool(ev) or fv.get("drones_outside") or not m or (cvp and not cv.startswith(cvp))
    bad += bool(flag)
    ms = fv.get("min_sep_m")
    print(f"| {p.stem} | {rs} | {r['R_COMM']:g} | {r['seed']} | {m.get('sites_found')} | {m.get('in_deadline')} | "
          f"{m.get('connectivity')} | {'—' if ms is None else f'{ms:.2f}'} | {sum(ev.values()) if ev else 0} | {fv.get('drones_outside')} | {cv} | {os_} |")
print(f"\n{bad} flagged (hard-constraint event, drone outside, no metrics, or other code)")
