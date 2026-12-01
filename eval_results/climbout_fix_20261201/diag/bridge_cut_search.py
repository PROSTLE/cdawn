"""Twin probe: on a tree's bridge.py, plan refills and bridges on the 1 km schedule (R_COMM 100, seed 1, no flight) for
every spare and a range of entries / order times, and list routes whose straight way-out or way-home leg leaves the
organisers' geofence."""
import math, os, sys
from pathlib import Path
REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_cache.py")).read())
from cdawn.twin.sim import Simulation
from cdawn.autonomy import bridge as br, geofence
sim = Simulation("uavsim_forest_1000", seed=1, fleet=24, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                 params_override={"R_COMM": float(sys.argv[2]) if len(sys.argv) > 2 else 100.0})
for _ in range(3): sim.step()
s = sim.gcs.residual._sched
f = geofence.of_schedule(s)
spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
own = s.roster.owner
def cut(a, b):
    return not f.segment_inside(a, b, f.margin if f.contains(a[0], a[1], f.margin) else 0.0)
n = bad = 0
for t_order in [float(v) for v in range(300, 2100, 100)]:
    e0 = s.clock.last_step(t_order)
    for e in range(e0 + 1, e0 + 2 * s.ch.n_slots):
        if not s.launches_on(e): continue
        for x in spares:
            for kind in ("refill", "bridge"):
                if kind == "refill":
                    r = br.plan_refill(s, e, x, t_order, own, (), spares=spares, gone_from=t_order, min_cover_s=s.ch.period_s)
                else:
                    r = br.plan(s, e, x, t_order, own, (), spares=spares)
                if r is None: continue
                n += 1
                legs = [(r.pad, r.join_xy)] + ([] if r.rejoin else [(r.leave_xy, r.spot or r.pad)])
                c = [l for l in legs if cut(*l)]
                if c:
                    bad += 1
                    print(kind, "t_order", t_order, "entry", e, "sysid", x, "pad", r.pad, "t0", r.t0, "z", r.z, "cut", [(tuple(round(v,1) for v in a), tuple(round(v,1) for v in b)) for a, b in c], flush=True)
print("routes", n, "cutting the fence", bad)
