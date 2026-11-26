"""B16: the figures summarise.py leaves out, from the same records (twin only): appearance -> detection (mean over the
sites found), detection -> GCS p95, the priority-weighted score of 02 §3 (time-to-find decay tau_find 600 s, late
credit 0.25), and the sites found / inside 10 s again for reference.

    python extra_table.py <records dir> [<records dir> ...]
"""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path

rows = defaultdict(list)
for d in sys.argv[1:]:
    for p in sorted(Path(d).glob("*.json")):
        r = json.loads(p.read_text())
        if "metrics" not in r:
            continue
        tag = (r.get("overrides_extra") or {}).get("policy", {})
        mode = r["mode"] + (" + early" if tag.get("spine_early") else "")
        rows[(mode, r["R_COMM"], r["profile"])].append(r["metrics"])


def mean(xs):
    xs = [x for x in xs if x is not None]
    return st.mean(xs) if xs else None


def f(v, n=1):
    return "—" if v is None else f"{v:.{n}f}"


print("| mode | R_COMM | profile | flights | sites found | inside 10 s | appearance → detection mean (s) |"
      " detection → GCS p95 (s) | priority-weighted score | route to the mast |")
print("|---|---|---|---|---|---|---|---|---|---|")
for k in sorted(rows):
    ms = rows[k]
    print(f"| {k[0]} | {k[1]:g} | {k[2]} | {len(ms)} | {mean(m['sites_found'] for m in ms):.2f} | "
          f"{mean(m['in_deadline'] for m in ms):.2f} | {f(mean(m.get('spawn_to_detect_mean_s') for m in ms))} | "
          f"{f(mean(m.get('detect_to_gcs_p95_s') for m in ms), 2)} | {f(mean(m.get('priority_score') for m in ms), 3)} | "
          f"{mean(m['connectivity'] for m in ms):.3f} |")
