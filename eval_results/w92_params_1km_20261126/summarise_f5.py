"""W9.2 F5 fix (07 D240, D241), twin: one row per `fly_w92.py` record in `records_f5/` (or the records given). Columns:
sites found, reports inside 10 s, route to the mast (`connectivity`), line take-offs, outer-search launches (`excursion_launch`,
and how many after the first change), the longest sortie against the T_MAX_BATTERY in force, and hard-constraint
events. "In force" for a sortie is the smallest limit in force at any time between its take-off and its landing (the
twin judges each tick against the live value, `sim._check_sortie`), read from the run's `disturbance` `param` events;
the margin column is the smallest (limit - duration) over every sortie. Sortie records come from `judge.jsonl`
(`sortie`, pad to pad). Usage: python summarise_f5.py --root <repo> [records...]"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=".")
ap.add_argument("records", nargs="*")
a = ap.parse_args()
here = Path(__file__).parent
recs = a.records or sorted(glob.glob(str(here / "records_f5" / "*.json")))

print("| flight | seed | sites found | inside 10 s | route to the mast | line take-offs | outer launches (after 300 s) "
      "| longest sortie (s) vs T_MAX in force | smallest margin (s) | hard-constraint events | T_MAX reactions |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for p in recs:
    d = json.loads(Path(p).read_text())
    if "error" in d:
        print(f"| {d['tag']} | ERROR |")
        continue
    run = Path(a.root) / d["run_dir"]
    ev = [json.loads(x) for x in (run / "events.jsonl").read_text().splitlines()]
    jd = [json.loads(x) for x in (run / "judge.jsonl").read_text().splitlines()]
    tmax0 = d["params"]["T_MAX_BATTERY"] * 60.0
    steps = [(0.0, tmax0)] + [(e["t"], e["value"] * 60.0) for e in ev
                             if e.get("ev") == "disturbance" and e.get("name") == "T_MAX_BATTERY"]

    def in_force(t0: float, t1: float) -> float:
        lim = [v for (t, v) in steps if t <= t0][-1]
        return min([lim] + [v for (t, v) in steps if t0 < t <= t1])

    longest, margin = None, None
    for s in jd:
        if s.get("ev") != "sortie":
            continue
        lim = in_force(s["start"], s["start"] + s["duration_s"])
        m = lim - s["duration_s"]
        if longest is None or s["duration_s"] > longest[0]:
            longest = (s["duration_s"], lim)
        margin = m if margin is None else min(margin, m)
    launches = [e["t"] for e in ev if e.get("ev") == "excursion_launch"]
    m = d["metrics"]
    tag = d["tag"].split("_s")[-1]
    kind = tag.split("_", 1)[1] if "_" in tag else "undisturbed"
    react = ", ".join(f"{r['t']} s {r.get('kind') or r['ev']}" for r in d.get("reactions", [])
                      if r["ev"] in ("conveyor_tmax_gcs", "conveyor_tmax_kept"))
    print(f"| {kind} (T_MAX {d['params']['T_MAX_BATTERY']:g} min start) | {d['seed']} | {m['sites_found']}/{m['sites_spawned']} "
          f"| {m['in_deadline']} | {m['connectivity']:.3f} | {d['line_takeoffs']} | {len(launches)} "
          f"({sum(t > 300.0 for t in launches)}) | {longest[0]:.1f} vs {longest[1]:.0f} | {margin:.1f} "
          f"| {len(d['hard_events'])} | {react or 'none'} |")
