"""Twin probe: fly fail2 R_COMM 100 seed 1 to just past the bridge order for uav_13's slot and compare the bridge route
as planned with the schedule's drones (every pad the check gives each entry) and with where uav_9 is scheduled."""
import math, os, sys
from pathlib import Path
REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_cache.py")).read())
import yaml
from cdawn.config.loader import SCENARIOS_DIR
from cdawn.eval.batch import _apply, make_sim, vary_schedule
from cdawn.autonomy import bridge as br
got = []
orig = br.plan_refill
def plan(s, *a, **k):
    r = orig(s, *a, **k)
    got.append((s, r, a, k))
    return r
br.plan_refill = plan
profiles = yaml.safe_load((SCENARIOS_DIR / "eval_profiles.yaml").read_text())
job = {"scenario": "uavsim_forest_1000", "seed": 1, "profile": "fail2", "fleet": 24, "params": {"R_COMM": 100.0},
       "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": str(Path(sys.argv[2]) / "bridge_probe_log"), "vary": True,
       "schedule": profiles["fail2"]}
sim = make_sim(job)
sched = sorted(vary_schedule(job["schedule"], 1), key=lambda s: s["t"]); k = 0
while sim.t < 1186.0:
    while k < len(sched) and sim.t >= sched[k]["t"]:
        _apply(sim, sched[k]); k += 1
    sim.step()
cands = [g for g in got if g[1] is not None and abs(getattr(g[1], "t0", -1) - 1233.0) < 1e-6]
print("bridge plans with t0 1233:", len(cands))
s, r, a, kw = cands[-1]
print("args", [x if not callable(x) else "fn" for x in a[:4]], {k2: v for k2, v in kw.items() if not callable(v)})
print("route", {k2: getattr(r, k2) for k2 in ("sysid", "pad", "t0", "z", "z_relay") if hasattr(r, k2)})
owner = a[3]
print("pads", {x: s.pads[x] for x in (10, 18)})
for t in [1255 + 0.5 * i for i in range(0, 36)]:
    p = br.route_pos(s, r, t, None)
    near = []
    for e in range(max(1, s.clock.last_step(t) - 40), s.clock.last_step(t) + 5):
        if not s.launches_on(e):
            continue
        o = owner(e) if owner else None
        pad = s.pads.get(o) if o is not None else None
        if pad is None:
            continue
        sp = s.where(t, e, pad)
        if p is not None and sp.pos[2] > 1.0 and math.dist(p, sp.pos) < 40:
            near.append((e, o, [round(c, 1) for c in sp.pos], round(math.dist(p, sp.pos), 1)))
    print(t, None if p is None else [round(c, 1) for c in p], near)
