"""B02 seventh review: `fail1` with the failure at other times, the 16-slot line (487ddea) against the split chain
(9a769af), twin, R_COMM 50, seed 1. Reads the driver's .json files only.

    python failtimes_table.py <flights_487ddea dir> <flights_9a769af dir>
"""
import glob
import json
import os
import statistics as st
import sys


def load(d):
    out = {}
    for p in glob.glob(os.path.join(d, "fail1*_s1_r50.json")):
        r = json.load(open(p))
        t = 600 if r["profile"] == "fail1" else int(r["profile"].split("_t")[1])
        out[t] = r
    return out


old, new = load(sys.argv[1]), load(sys.argv[2])
f = lambda x: "never" if x is None else f"{x:.0f}"
print("| fail at (s) | drone lost: line / split | connectivity % | found | inside 10 s | whole again s (driver) | "
      "recovery s (D121) | hand-overs | hard events |")
print("|---|---|---|---|---|---|---|---|---|")
rows = []
for t in sorted(set(old) & set(new)):
    a, b = old[t], new[t]
    ma, mb = a["metrics"], b["metrics"]
    hard = lambda m: sum(m[k] for k in ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime"))
    ra, rb = (ma["conveyor_recovery_s"] or [None])[0], (mb["conveyor_recovery_s"] or [None])[0]
    rows.append((a, b))
    print(f"| {t} | {a['failed_drone']} / {b['failed_drone']} | {100 * a['connectivity']:.1f} → {100 * b['connectivity']:.1f} | "
          f"{a['sites_found']} → {b['sites_found']} | {a['in_deadline']} → {b['in_deadline']} | "
          f"{f(a['recovery_whole_again_s'])} → {f(b['recovery_whole_again_s'])} | {f(ra)} → {f(rb)} | "
          f"{a['handovers']} / {b['handovers']} | {hard(ma)} / {hard(mb)} |")
m = lambda k, i: st.mean(r[i][k] for r in rows)
print(f"| **mean of {len(rows)}** | | {100 * m('connectivity', 0):.1f} → {100 * m('connectivity', 1):.1f} | "
      f"{m('sites_found', 0):.2f} → {m('sites_found', 1):.2f} | {m('in_deadline', 0):.2f} → {m('in_deadline', 1):.2f} | | | | |")
print(f"connectivity: split lower in {sum(r[1]['connectivity'] < r[0]['connectivity'] for r in rows)} of {len(rows)}; "
      f"closest pair {min(r[i]['min_sep_m'] for r in rows for i in (0, 1)):.2f} m")
