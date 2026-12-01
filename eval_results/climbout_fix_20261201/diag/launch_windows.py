"""Twin probe: at how many launch times is an outer-search drone's way out (take-off column + legs to its climb point
on the cruise layer) clear of the schedule, with the old leg order (across low, climb over the climb point) and the new
one (07 D265: climb over its pad, across high)? 1 km, R_COMM 100, R_SAFE from argv, seed 1."""
import functools, hashlib, math, os, pickle, sys
from pathlib import Path
REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
RS = float(sys.argv[2]); RC = float(sys.argv[3]) if len(sys.argv) > 3 else 100.0
exec(open(os.path.join(os.path.dirname(__file__), "_cache.py")).read())
from cdawn.twin.sim import Simulation
from cdawn.autonomy import residual as rs, land_out as lo
sim = Simulation("uavsim_forest_1000", seed=1, fleet=24, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                 params_override={"R_COMM": RC, "R_SAFE": RS})
for _ in range(3): sim.step()
s = sim.gcs.residual._sched
tm = rs._timing(s, 3.0)
spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
def old(s, pad, cp, t_top, z_hi):
    lb = rs._LegBuilder(s, (pad[0], pad[1], s.zs), t_top)
    lb.go((cp[0], cp[1], s.zs), s.inp.v_max_mps); lb.go((cp[0], cp[1], z_hi), s.inp.climb_max_mps)
    return tuple(lb.out)
tot = {"old": 0, "new": 0}; n = 0
for x in spares:
    pad = s.pads[x]
    cps = sorted(lo.climb_points(s, pad), key=lambda q: math.dist(q, pad))[:rs.CLIMB_POINTS]
    if not cps: continue
    row = {"old": 0, "new": 0}
    for t0 in range(0, 2400, 5):
        n += 1 if x == spares[0] else 0
        chk = rs._RouteCheck(s, x, float(t0), s.roster.owner, (), spares, 3.0, s.inp.min_sep_m)
        for name, f in (("old", old), ("new", rs._out_legs)):
            ok = False
            for cp in cps:
                legs = f(s, pad, cp, t0 + tm["climb_s"], tm["z_hi"])
                r = rs._make(s, 0, x, pad, float(t0), tm, legs, legs[-1].t1 + 1.0, cp, 3.0)
                if chk.ground(r.t0, r.t0 + s.inp.arm_to_air_s + 3.0 - 1e-6) and chk.clear(r, r.t0, legs[-1].t1):
                    ok = True; break
            row[name] += ok
    tot["old"] += row["old"]; tot["new"] += row["new"]
    print(x, pad, "clear launch times of 480: old", row["old"], "new", row["new"], flush=True)
print("R_SAFE", RS, "R_COMM", RC, "total old", tot["old"], "new", tot["new"])
