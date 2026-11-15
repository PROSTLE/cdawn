"""Brief-B01 comparison table: per R_COMM and shared profile, mean ± std of finds, in-10 s reports, connectivity,
appearance → detection, recovery, separation violations (total) and longest sortie (max).

    python tools/compare_metrics.py A=<a>/runs.jsonl B=<b>/runs.jsonl
"""
import json, sys
import numpy as np
KEYS = [("sites_found", "finds", 1), ("in_deadline", "in 10 s", 1), ("connectivity", "connectivity %", 100),
        ("spawn_to_detect_mean_s", "appear→detect s", 1), ("recovery_mean_s", "recovery s", 1),
        ("separation_violations", "sep. violations (total)", None), ("longest_sortie_s", "longest sortie min", 1 / 60)]
def load(p):
    return [json.loads(l) for l in open(p) if l.strip()]
batches = [(a.split("=")[0], load(a.split("=")[1])) for a in sys.argv[1:]]
profs = sorted(set.intersection(*[{r["profile"] for r in rs} for _, rs in batches]))
print("| R_COMM | profile | metric | " + " | ".join(n for n, _ in batches) + " |")
print("|---|---|---|" + "---|" * len(batches))
rcs = sorted({(r["job"].get("params") or {}).get("R_COMM") for _, rs in batches for r in rs}, key=lambda x: x or 0)
for rc in rcs:
    for prof in profs:
        for key, label, scale in KEYS:
            cells = []
            for _, rs in batches:
                g = [r for r in rs if r["profile"] == prof and (r["job"].get("params") or {}).get("R_COMM") == rc]
                vals = [r["metrics"].get(key) for r in g if r["metrics"].get(key) is not None]
                if not vals:
                    cells.append("not measured")
                elif scale is None:
                    cells.append(f"{int(sum(vals))} in {len(g)} runs")
                elif key == "longest_sortie_s":
                    cells.append(f"{max(vals) * scale:.1f} (max)")
                else:
                    a = np.array(vals, float) * scale
                    cells.append(f"{a.mean():.1f} ± {a.std(ddof=1) if len(a) > 1 else 0:.1f} (N={len(a)})")
            print(f"| {rc if rc is None else format(rc, 'g')} | {prof} | {label} | " + " | ".join(cells) + " |")
