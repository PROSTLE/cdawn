"""B02 seventh session, F6: the reported batch at R_COMM 50 (seeds 1-5, Part 1's five profiles) against Part 1's old
planner (w33cal_20261116) and today's 16-slot line (the gate batch w33_20261118), paired on seed and profile, from the
runs.jsonl files alone (as the sixth review's recompute_kill.py).

    python eval_results/b02_worker7_20261118/pair50.py <new runs.jsonl>
"""
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROFILES = ("baseline", "ber_1e-4", "combined", "fail1", "fail3")


def load(p):
    out = {}
    for r in map(json.loads, open(p)):
        if float(r["job"]["params"]["R_COMM"]) == 50.0 and r["profile"] in PROFILES and r["job"]["seed"] <= 5:
            out[(r["job"]["seed"], r["profile"])] = r["metrics"]
    return out


old = load(ROOT / "eval_results/w33cal_20261116/runs.jsonl")
line = load(ROOT / "eval_results/w33_20261118/runs.jsonl")
new = load(sys.argv[1])
keys = sorted(set(old) & set(line) & set(new))
print(f"R_COMM 50, paired runs: {len(keys)} (seeds {sorted({k[0] for k in keys})}, profiles {sorted({k[1] for k in keys})})")
cols = [("sites found", "sites_found", 1, "{:.2f}"), ("reports inside 10 s", "in_deadline", 1, "{:.2f}"),
        ("connectivity %", "connectivity", 100, "{:.1f}"), ("appearance -> detection s", "spawn_to_detect_mean_s", 1, "{:.1f}")]
print("| | old planner (Part 1) | 16-slot line (gate batch) | split chain (this batch) |")
print("|---|---|---|---|")
for name, k, f, fmt in cols:
    vals = [st.mean(d[x][k] * f for x in keys if d[x].get(k) is not None) for d in (old, line, new)]
    print(f"| {name} | " + " | ".join(fmt.format(v) for v in vals) + " |")
for name, k in (("separation violations (sum)", "separation_violations"), ("collisions (sum)", "collisions"),
                ("flat batteries (sum)", "out_of_charge"), ("overtime sorties (sum)", "sortie_overtime"),
                ("geofence exits (sum)", "geofence_exits")):
    print(f"| {name} | " + " | ".join(str(sum(d[x].get(k, 0) for x in keys)) for d in (old, line, new)) + " |")
print(f"| closest pair m (min) | " + " | ".join(f"{min(d[x]['min_sep_m'] for x in keys):.2f}" for d in (old, line, new)) + " |")
print(f"| longest sortie s (max) | " + " | ".join(f"{max(d[x].get('longest_sortie_s') or 0 for x in keys):.1f}" for d in (old, line, new)) + " |")
print()
print("Per profile, sites found / reports inside 10 s (mean of seeds 1-5):")
print("| profile | old planner | 16-slot line | split chain |")
print("|---|---|---|---|")
for p in PROFILES:
    ks = [x for x in keys if x[1] == p]
    print(f"| `{p}` | " + " | ".join(f"{st.mean(d[x]['sites_found'] for x in ks):.1f} / {st.mean(d[x]['in_deadline'] for x in ks):.1f}"
                                    for d in (old, line, new)) + " |")
