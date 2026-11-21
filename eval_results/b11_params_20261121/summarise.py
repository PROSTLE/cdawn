"""One table from fly_param.py's result *.json files (twin). Usage: python summarise.py <results dir> [> table.md]"""
import glob, json, sys
from pathlib import Path

out = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
rows = []
for f in sorted(glob.glob(str(out / "*.json"))):
    r = json.load(open(f))
    m = r.get("metrics") or {}
    s = r["start"]
    ch = "; ".join(f"{c['name']}->{c['value']:g} @{c['t']:g}s" for c in r.get("changes", [])) or "-"
    ann = r.get("announced") or []
    succ = "-" if not ann else ("none" if ann[-1].get("successor_t0") is None else f"{ann[-1]['successor_t0']:.0f}")
    status = "REFUSED" if r.get("refused") else "CRASH" if r.get("crash") else "flown"
    fnd = f"{m.get('sites_found')}/{m.get('sites_spawned', '?')}" if m else "-"
    conn = f"{m['connectivity']:.3f}" if m.get("connectivity") is not None else "-"
    lso = f"{m['longest_sortie_s']:.0f}" if m.get("longest_sortie_s") is not None else "-"
    hard = "-" if not m else sum(int(m.get(k) or 0) for k in ("collisions", "separation_violations", "geofence_exits",
                                                             "out_of_charge"))
    rows.append([r.get("tag", r["case"]), f"{s['R_COMM']}/{s['R_SAFE']}/{s['T_MAX_BATTERY']}", ch, status,
                 str(r.get("fleet", "-")), fnd, conn, str(hard), str(r.get("min_sep_m", "-")), lso,
                 str(r.get("launches", "-")), str(r.get("launches_after_change", "-")), succ,
                 (r.get("refused") or r.get("crash") or "")[:90]])
hdr = ["case", "start R_COMM/R_SAFE/T_MAX", "mid-run change", "status", "fleet", "sites found", "connectivity",
       "hard events", "min sep m", "longest sortie s", "launches", "launches after change", "new line starts s",
       "note"]
print("| " + " | ".join(hdr) + " |")
print("|" + "---|" * len(hdr))
for row in rows:
    print("| " + " | ".join(row) + " |")
