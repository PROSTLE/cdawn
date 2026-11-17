"""Reviewer: launch command -> NAV_TAKEOFF sent -> velocity control, for every take-off in B03's logs.

    python eval_results/b03_review_20261117/takeoff_delay.py
"""
import glob
import json
import statistics as st

rows = []
for d in sorted(glob.glob("eval_results/uavsim_apron_20261116/run*") + glob.glob("eval_results/uavsim_scale_20261116/fleet*")
                + glob.glob("eval_results/uavsim_scale_20261116/dead4")):
    mk = json.load(open(d + "/summary.json"))["marks"]
    order = sorted(mk, key=lambda n: mk[n].get("launch_cmd", 1e9))
    for i, n in enumerate(order):
        m = mk[n]
        if all(k in m for k in ("launch_cmd", "arming", "takeoff_cmd", "air")):
            rows.append((d.split("/")[-1], len(mk), i, m["takeoff_cmd"] - m["launch_cmd"], m["air"] - m["launch_cmd"],
                         m["air"] - m["takeoff_cmd"]))


def q(v, f):
    v = sorted(v)
    return v[min(len(v) - 1, int(f * (len(v) - 1)))]


for name, g in (("first launch of a run", [r for r in rows if r[2] == 0]), ("later launches", [r for r in rows if r[2] > 0])):
    for j, lab in ((3, "launch command -> NAV_TAKEOFF sent"), (4, "launch command -> velocity control"),
                   (5, "NAV_TAKEOFF -> velocity control")):
        v = [r[j] for r in g]
        print(f"{name:22s} {lab:36s} n={len(v):3d} min {min(v):.2f} median {st.median(v):.2f} p95 {q(v, 0.95):.2f} max {max(v):.2f}")
by = {}
for r in rows:
    if r[2] > 0:
        by.setdefault(r[1], []).append(r[4])
print("later launches, launch command -> velocity control, by fleet (n, min, median, max):",
      {k: (len(v), round(min(v), 2), round(st.median(v), 2), round(max(v), 2)) for k, v in sorted(by.items())})
