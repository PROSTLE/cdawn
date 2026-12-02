"""Comms severity at R_COMM 100 m, twin, 1 km, code 747332d: prints and writes table_severity_r100.md from the records here."""
import glob, json, statistics as st
from pathlib import Path
D = Path(__file__).parent
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
R = {}
for f in sorted(glob.glob(str(D / "rec_*/conveyor_*.json"))):
    r = json.load(open(f)); assert r["provenance"]["code_version"].startswith("747332d"); R.setdefault(r["profile"], []).append((r, json.load(open(Path(f).parent / ("fence_" + Path(f).name)))))
ms = lambda v: f"{st.mean(v):.1f} ± {st.stdev(v):.1f}" if len(v) > 1 else f"{v[0]:.1f}"
out = ["| profile (R_COMM 100 m) | flights | sites found (mean ± std; min) | inside 10 s | report delivery (%) | route to the GCS (%) | closest pair (m) | longest sortie (s) | hard-constraint events | drones outside the fence |", "|---|---|---|---|---|---|---|---|---|---|"]
for p, rs in R.items():
    m = [r["metrics"] for r, _ in rs]
    pdr = [100 * r["network"]["report"]["pdr"] for r, _ in rs if r.get("network", {}).get("report", {}).get("pdr") is not None]
    out.append(f"| `{p}` | {len(rs)} | {ms([min(x['sites_found'], 10) for x in m])}; {min(min(x['sites_found'], 10) for x in m)} | {ms([x['in_deadline'] for x in m])} | {ms(pdr) if pdr else '—'} | {ms([100 * x['connectivity'] for x in m])} | "
               f"{min((x['min_sep_m'] for x in m if x['min_sep_m'] is not None), default=float('nan')):.2f} | {max(x['longest_sortie_s'] for x in m):.1f} | {sum(x[k] for x in m for k in HARD)} | {sum(f['drones_outside'] for _, f in rs)} |")
(D / "table_severity_r100.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
print("wall h", round(sum(r["wall_s"] for rs in R.values() for r, _ in rs) / 3600, 1), "flights", sum(map(len, R.values())))
