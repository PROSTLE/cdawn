"""Paired table: compare.py <before dir> <after dir> [profile] -- records of fly.py on the same seeds (twin)."""
import json, statistics as st, sys
from pathlib import Path
B, A = Path(sys.argv[1]), Path(sys.argv[2])
rows = {}
for p in sorted(A.glob("conveyor_*.json")):
    a = json.loads(p.read_text()); q = B / p.name
    if "metrics" not in a or not q.exists(): continue
    rows.setdefault((a["R_COMM"], a["profile"]), []).append((a["seed"], json.loads(q.read_text())["metrics"], a["metrics"]))
hard = lambda m: sum(m.get(k) or 0 for k in ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime"))
print("| R_COMM | profile | seeds | sites found before -> after (min-max) | worse seeds | inside 10 s | route to the mast | detection latency p50 s | closest pair min (m) | longest sortie (s) | fence min (m) | hard events |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for k, v in sorted(rows.items()):
    f = lambda i, key: [r[i][key] for r in v]
    lat = [x for x in ("spawn_to_detect_mean_s", "t_find_mean_s", "spawn_to_report_mean_s", "time_to_find_mean_s") if x in v[0][1]]
    print(f"| {k[0]:g} | {k[1]} | {len(v)} | {st.mean(f(1,'sites_found')):.2f} ({min(f(1,'sites_found'))}-{max(f(1,'sites_found'))}) -> {st.mean(f(2,'sites_found')):.2f} ({min(f(2,'sites_found'))}-{max(f(2,'sites_found'))}) | "
          f"{sum(r[2]['sites_found'] < r[1]['sites_found'] for r in v)} | {st.mean(f(1,'in_deadline')):.2f} -> {st.mean(f(2,'in_deadline')):.2f} | {st.mean(f(1,'connectivity')):.3f} -> {st.mean(f(2,'connectivity')):.3f} | "
          f"{[ (x, round(st.mean(f(1,x))), round(st.mean(f(2,x)))) for x in lat]} | {min(f(1,'min_sep_m'))} -> {min(f(2,'min_sep_m'))} | {max(f(2,'longest_sortie_s'))} | {min(f(2,'fence_margin_m'))} | {sum(map(hard, f(1,'connectivity') and [r[1] for r in v]))} -> {sum(hard(r[2]) for r in v)} |")
