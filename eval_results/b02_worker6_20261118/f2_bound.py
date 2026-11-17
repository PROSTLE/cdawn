"""B02 sixth session, F2: what limits flat batteries after a live T_MAX_BATTERY drop, by arithmetic from a flight's own
state at the drop (estimate; no autonomy code is run).

For every airborne drone at the first 1 s state row after the drop: R = battery fraction x the new limit (hover-seconds
left; the twin rescales capacity to the new limit and keeps what was used, `Battery.rescale_capacity`), h = earliest
arrival over its own pad if it left at once (climb one separation to the return layer, then a straight leg at v_max,
a_max: `formation.leg_time`), and D = the time from over the pad to touchdown (the twin's measured landings at this
range, `--descent`). A drone lands in time if its touchdown is before t_c + R. The apron takes one landing per
`apron.landing_budget_s` (sequential, 07 D62). The best count is found exactly over landing orders (each drone either
lands in its turn or is given up), by dynamic programming over subsets in earliest-deadline order with release times.

    python eval_results/b02_worker6_20261118/f2_bound.py <run dir with events.jsonl> --t-drop 900 --t-max 15 [--descent 31]
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_scenario  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("--t-drop", type=float, required=True)
ap.add_argument("--t-max", type=float, required=True, help="new limit, min")
ap.add_argument("--descent", type=float, default=31.7, help="over the pad -> touchdown, s (twin: 22.3-31.7)")
a = ap.parse_args()
sc = load_scenario("uavsim_forest_500")
v, acc, climb = sc.num("vehicle.v_max_mps"), sc.num("vehicle.a_max_mps2"), sc.num("vehicle.climb_max_mps")
sep = 20.0 + sc.num("policy.separation_buffer_m")
L = sc.num("apron.landing_budget_s")
rows = [json.loads(x) for x in open(Path(a.run) / "events.jsonl", encoding="utf-8")]
pads = {}
for e in rows:
    if e.get("ev") == "state" and "drones" in e and not pads:
        pads = {n: d["pos"][:2] for n, d in e["drones"].items()}
st = next(e for e in rows if e.get("ev") == "state" and "drones" in e and e["t"] > a.t_drop)
tc = st["t"]
drones = []
for n, d in st["drones"].items():
    if d["state"] in ("CHARGING", "PAD_READY", "FAILED") or d["pos"][2] < 0.5:
        continue
    R = d["batt"] * a.t_max * 60.0
    dist = math.dist(d["pos"][:2], pads[n])
    h = fm.leg_time(sep, climb, acc) + fm.leg_time(dist, v, acc)
    drones.append((n, R, h))
drones.sort(key=lambda x: x[1])          # earliest deadline first
def feasible(sub) -> bool:
    """Every drone in `sub` lands in time, landing in order of latest allowed arrival (earliest deadline first)."""
    t = -math.inf
    for i in sorted(sub, key=lambda i: drones[i][1] - drones[i][2]):
        _, R, h = drones[i]
        arrive = max(tc + h, t)
        if arrive + a.descent > tc + R:
            return False
        t = arrive + L
    return True


n = len(drones)
best = (0, ())
for k in range(n, 0, -1):
    hit = next((sub for sub in itertools.combinations(range(n), k) if feasible(sub)), None)
    if hit is not None:
        best = (k, tuple(drones[i][0] for i in hit))
        break
print(f"{a.run}: drop at {tc:.1f} s to {a.t_max:g} min; {n} airborne; landing budget {L:g} s, descent {a.descent:g} s")
for nm, R, h in drones:
    print(f"  {nm:7s} left {R:6.1f} s  home {h:5.1f} s  slack alone {R - h - a.descent:7.1f} s")
print(f"  could each make it alone: {sum(1 for _, R, h in drones if R >= h + a.descent)}; best together (one landing "
      f"per {L:g} s, any order, the rest given up): {best[0]}, so at least {n - best[0]} cannot land on the apron in time")
