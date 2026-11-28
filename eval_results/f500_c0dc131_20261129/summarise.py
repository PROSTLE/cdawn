"""Per-cell table of records/ (500 m twin check, c0dc131): python summarise.py > table.md"""
import glob, json, statistics as st
from pathlib import Path
rs = [json.load(open(f)) for f in sorted(glob.glob(str(Path(__file__).parent / "records" / "*.json")))]
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
print("| R_COMM | profile | flights | sites found (min–max) | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | fence margin (m) | hard-constraint events | per seed (sites, inside 10 s) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
cells = {}
for r in rs:
    cells.setdefault((r["R_COMM"], r["profile"]), []).append(r)
for (rc, p) in sorted(cells, key=lambda k: (-k[0], k[1])):
    L = sorted(cells[(rc, p)], key=lambda r: r["seed"]); m = [r["metrics"] for r in L]
    f = [x["sites_found"] for x in m]
    print(f"| {rc:g} | {p} | {len(L)} | {st.mean(f):.2f} ({min(f)}–{max(f)}) | {st.mean(x['in_deadline'] for x in m):.2f} | "
          f"{st.mean(x['connectivity'] for x in m):.3f} | {min(x['min_sep_m'] for x in m):.2f} | "
          f"{max(x['longest_sortie_s'] for x in m):.1f} | {min(x['fence_margin_m'] for x in m):.1f} | "
          f"{sum(x[h] for x in m for h in HARD)} | " + ", ".join(f"s{r['seed']} {r['metrics']['sites_found']}/{r['metrics']['in_deadline']}" for r in L) + " |")
