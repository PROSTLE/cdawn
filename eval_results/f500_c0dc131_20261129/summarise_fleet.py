"""Fleet curve table from records/ (fleet 24) and records_fleet/ (19, 20, 22): python summarise_fleet.py > table_fleet.md"""
import glob, json, statistics as st
from pathlib import Path
H = Path(__file__).parent
rs = [json.load(open(f)) for d in ("records", "records_fleet") for f in sorted(glob.glob(str(H / d / "*.json")))]
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
print("| R_COMM | profile | fleet | flights | sites found (min–max) | inside 10 s (min–max) | route to the mast | closest pair (m) | longest sortie (s) | hard-constraint events |")
print("|---|---|---|---|---|---|---|---|---|---|")
cells = {}
for r in rs:
    cells.setdefault((r["R_COMM"], r["profile"], r["fleet"]), []).append(r["metrics"])
for k in sorted(cells, key=lambda k: (-k[0], k[1], k[2])):
    m = cells[k]; f = [x["sites_found"] for x in m]; d = [x["in_deadline"] for x in m]
    print(f"| {k[0]:g} | {k[1]} | {k[2]} | {len(m)} | {st.mean(f):.2f} ({min(f)}–{max(f)}) | {st.mean(d):.2f} ({min(d)}–{max(d)}) | "
          f"{st.mean(x['connectivity'] for x in m):.3f} | {min(x['min_sep_m'] for x in m):.2f} | "
          f"{max(x['longest_sortie_s'] for x in m):.1f} | {sum(x[h] for x in m for h in HARD)} |")
