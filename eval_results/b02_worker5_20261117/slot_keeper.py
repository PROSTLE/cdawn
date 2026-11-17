"""B08 review finding (b): what moved the slot-1 keeper (drone 7, up to 10.3 m off its slot for about 5 s
in `uavsim`) while an entrant overshot the waiting point. In the twin, with the take-off delay (07 D106),
the B08 case: for every entry, the slot-1 keeper's largest distance from `Schedule.where` from the step
to the end of the entry + 5 s, and the safety layer's interventions on it in that window (count, the
largest velocity change, and the drone it reacted to as the layer records it).

    python eval_results/b02_worker5_20261117/slot_keeper.py --tag <tag>
"""
import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.eval import batch  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True)
ap.add_argument("--emulate-before", action="store_true",
                help="the code before the take-off change, on today's twin: schedule without the arm-to-air time "
                     "and no stoppable-approach cap (the twin keeps the scenario's 9 s)")
a = ap.parse_args()
if a.emulate_before:
    import cdawn.autonomy.agent as agent_mod
    agent_mod.stop_speed = lambda *args, **kw: math.inf
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 8,
       "params": {"R_COMM": 100.0, "T_MAX_BATTERY": 10.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 1100.0}},
       "log_dir": False, "use_tuned": False}
if a.emulate_before:
    from cdawn.config import load_scenario
    twin_takeoff = load_scenario("uavsim_forest_500").get("vehicle.takeoff")
    job["overrides"]["vehicle"] = {"takeoff": None}
sim = batch.make_sim(job)
if a.emulate_before:
    sim.takeoff_handoff = dict(twin_takeoff)
s = sim.conveyor
ag = sim.agents
by_sysid = {x.sysid: n for n, x in ag.items()}
dev = []                                          # (t, keeper, entry of keeper, distance from schedule)
while sim.t < sim.duration - 1e-9:
    sim.step()
    for n, v in sim.vehicles.items():
        e = ag[n].conv_entry
        if e is None or not v.alive or v.on_ground:
            continue
        sp = s.where(sim.t, e, tuple(ag[n].home[:2]))
        if sp.phase == cv.STATION and sp.q == 1.0:
            p = (sp.pos[0], sp.pos[1], ag[n].home[2] + sp.pos[2])
            dev.append((sim.t, n, e, math.dist(p, v.pos)))
iv = sim.safety.interventions
rows = []
j = 2
while s.clock.step_time(j) < sim.duration:
    t0 = s.clock.step_time(j)
    t1 = t0 + s.tm.climb_s + s.tm.slide_s + s.tm.enter_s + 5.0
    w = [d for d in dev if t0 <= d[0] <= t1]
    if w:
        worst = max(w, key=lambda d: d[3])
        keeper = worst[1]
        mine = [r for r in iv if by_sysid.get(r["sysid"]) == keeper and t0 <= r["t"] <= t1]
        acting = [r for r in mine if max(abs(x) for x in r["dv"]) > 0.01]
        rows.append({"entry": j, "keeper": keeper, "worst_off_slot_m": round(worst[3], 2), "at_t": round(worst[0], 1),
                     "interventions": len(mine), "acting": len(acting),
                     "max_dv_mps": round(max((max(abs(x) for x in r["dv"]) for r in mine), default=0.0), 2),
                     "keys": sorted({k for r in mine for k in r})})
    j += 1
out = Path(__file__).resolve().parent / f"slot_keeper_{a.tag}.json"
out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
for r in rows:
    print(r)
