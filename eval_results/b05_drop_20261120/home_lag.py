"""B05 review F2: in the twin, how far each drone flying home after a T_MAX_BATTERY drop is from its own schedule
(`Schedule.where` of the schedule it holds, 3-D, every 0.5 s), by schedule phase: the combined uavsim flight's case
(time_drop.py's: fleet 20, R_COMM 50, seed 1, inject_combined.jsonl, the drop at mission 1250 s) to `t_end`.
In uavsim (combined flight) an inner-slot leaver of the unwind lagged 20.4 m behind its home leg for its whole transit.
    python eval_results/b05_drop_20261120/home_lag.py <code root> [t_end]"""
import math, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(ROOT))
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.backends.uavsim.inject import load_schedule  # noqa: E402
from cdawn.eval import batch  # noqa: E402
T_END = float(sys.argv[2]) if len(sys.argv) > 2 else 2000.0
sched = load_schedule(Path(__file__).resolve().parents[1] / "uavsim_b05_20261119/combined/inject_combined.jsonl")
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}}, "log_dir": None, "use_tuned": False}
sim = batch.make_sim(job)
names = {}


def twin_name(n):
    if n not in names:
        sid = sim.conveyor.roster.owner(14)
        names[n] = next(x for x, ag in sim.agents.items() if ag.sysid == sid)
    return names[n]


err = defaultdict(list)
worst = {}
k = 0
while sim.t < T_END:
    while k < len(sched) and sim.t >= float(sched[k]["t"]):
        m = sched[k]; k += 1
        if m["cmd"] == "radio":
            sim.set_radio(twin_name(m["name"]), bool(m["on"]))
        elif m["cmd"] == "emergency":
            sim.emergency(float(m["x"]), float(m["y"]), spawn_site=False)
        elif m["cmd"] == "set_param":
            sim.set_param(m["name"], float(m["value"]))
    sim.step()
    if sim.t < 1250.0 or abs(sim.t * 2 - round(sim.t * 2)) > 1e-6:
        continue
    for n, ag in sim.agents.items():
        v = sim.vehicles[n]
        e = ag.conv_entry
        if (e is None or v.on_ground or not v.alive or ag.conv_out is not None or ag.conv_bridge is not None
                or ag.state not in ("WORKING", "RETURNING", "LANDING")):
            continue
        sp = ag.conv.where(sim.t, e, tuple(ag.home[:2]))
        p = (sp.pos[0], sp.pos[1], float(ag.home[2]) + sp.pos[2])
        d = math.dist(p, tuple(v.pos))
        ph = cv.PHASE_NAME[sp.phase]
        err[ph].append(d)
        if d > worst.get(ph, (0.0,))[0]:
            worst[ph] = (round(d, 2), n, e, round(sim.t, 1))
print("code", ROOT.name)
for ph, v in sorted(err.items()):
    print(f"{ph:<9} n {len(v):>5} median {sorted(v)[len(v) // 2]:6.2f} max {max(v):6.2f}  worst {worst[ph]}")
