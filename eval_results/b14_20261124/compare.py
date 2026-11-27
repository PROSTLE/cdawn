"""Brief B14 twin table: the pivot line (this batch) against the band (B13's batch on d470922), same seeds, from the
records alone. Twin only.

    python eval_results/b14_20261124/compare.py
"""
import json, statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = {"pivot (B14, 8bd6c6e)": HERE / "twin", "band (B13, d470922)": HERE.parent / "km1000_20261123" / "batch_d470922"}
rows = defaultdict(list)
seeds = set()
for p in sorted((HERE / "twin").glob("*.json")):
    r = json.loads(p.read_text())
    if "metrics" in r:
        seeds.add(r["seed"])
for name, d in SRC.items():
    for p in sorted(d.glob("conveyor_*.json")):
        r = json.loads(p.read_text())
        if "metrics" not in r or r["seed"] not in seeds or r["profile"] not in ("baseline", "fail1") or r["fleet"] != 24:
            continue
        rows[(r["R_COMM"], r["profile"], name)].append((r["seed"], r["metrics"]))
print(f"seeds {sorted(seeds)}; twin only, fleet 24, uavsim_forest_1000\n")
print("| R_COMM | profile | line | flights | sites found mean (min–max) | inside 10 s mean | route to the mast mean | "
      "closest pair min (m) | longest sortie max (s) | fence margin min (m) | hard-constraint events |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for key in sorted(rows):
    ms = [m for _s, m in rows[key]]
    f = [m["sites_found"] for m in ms]
    bad = sum((m.get("collisions") or 0) + (m.get("separation_violations") or 0) + (m.get("geofence_exits") or 0)
              + (m.get("out_of_charge") or 0) + (m.get("sortie_overtime") or 0) for m in ms)
    print(f"| {key[0]:g} | {key[1]} | {key[2]} | {len(ms)} | {st.mean(f):.2f} ({min(f)}–{max(f)}) | "
          f"{st.mean(m['in_deadline'] for m in ms):.2f} | {st.mean(m['connectivity'] for m in ms):.3f} | "
          f"{min(m['min_sep_m'] for m in ms):.2f} | {max(m['longest_sortie_s'] for m in ms):.1f} | "
          f"{min(m['fence_margin_m'] for m in ms if m.get('fence_margin_m') is not None):.2f} | {bad} |")
print("\nper seed (sites found / inside 10 s):")
for key in sorted(rows):
    print(f"  R_COMM {key[0]:g} {key[1]:8s} {key[2]:22s} " + "  ".join(f"s{s}: {m['sites_found']}/{m['in_deadline']}" for s, m in sorted(rows[key], key=lambda x: x[0])))
