"""Plan one mission's excursions offline on a pickled schedule (dump_sched.py), no twin: the Planner of <repo> with a
fake GCS whose spares sit on their pads, and what the routes would find: 2000 site layouts (S12 timing, uniform over
the area), a site counted found if a lane passes within half a lane of it after it appears and the report hover follows
by the mission's end. Estimate only (no radio, no decode, the line's own band not counted).
    python offline.py <repo> <sched.pkl> [fleet kept spares]"""
import functools; print = functools.partial(print, flush=True)
import math, pickle, sys, time, types
import numpy as np
repo = sys.argv[1]; sys.path.insert(0, repo)
from cdawn.autonomy import residual as rs, conveyor as cv
from cdawn.config.loader import load_scenario
d = pickle.load(open(sys.argv[2], "rb")); s = d["s"]
sc = load_scenario("uavsim_forest_1000")
p = rs.Planner.from_scenario(sc)
spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
if len(sys.argv) > 3:
    spares = spares[: int(sys.argv[3])]
class F: pass
g = types.SimpleNamespace(events=[], bridges={}, switch_routes={}, _bridge_busy={}, t_eff=s.t_eff or 360.0, buffer=5.0,
                          live=types.SimpleNamespace(snapshot=lambda: {"r_safe_m": s.inp.min_sep_m - 5.0}), power=None)
w = types.SimpleNamespace(weight_n=1.0, climb_eff=1.0, hover=1.0 / d["k"]); g.power = w
view = types.SimpleNamespace(owner=s.roster.owner, turns=s.roster.turns)
g.turns = types.SimpleNamespace(s=s, view=lambda _s: view)
g.fleet = {}
for x in spares:
    f = F(); f.sysid, f.name, f.lost, f.battery_fault = x, f"uav_{x-1}", False, False
    f.tel = {"t": 0.0, "on_ground": True, "state": "PAD_READY", "roster_h": 0.0, "pos": (*s.pads[x], 0.0), "conv_excursion": None}
    g.fleet[f.name] = f
flown, landed_out = [], set()
t_wall = time.time()
for t in np.arange(0.0, 2400.0, 2.0):
    t = float(t)
    for f in g.fleet.values():
        f.tel["t"] = t; f.tel["roster_h"] = t
        r = next((r for r in p.routes.values() if r.sysid == f.sysid), None)
        f.tel["conv_excursion"] = None if r is None else r.part
        if f.sysid in landed_out: f.tel.update(state="LANDED_OUT"); continue
        if r is None: f.tel.update(state="PAD_READY", on_ground=True)
        elif t >= r.t0: f.tel.update(state="EXCURSION", on_ground=False)
        if r is not None and t > r.t_land and r.spot is not None: landed_out.add(f.sysid)
        if t < g._bridge_busy.get(f.sysid, -1) and r is None: f.tel.update(state="CHARGING")
    n0 = dict(p.routes); ne = len(g.events); tw = time.time(); p.step(g, t); tw = time.time() - tw
    if tw > 1.0 or any(e["ev"] != "excursion_none" for e in g.events[ne:]): print(f"  t {t:.0f} step {tw:.1f} s", [(e["ev"], e.get("part"), e.get("candidates")) for e in g.events[ne:]])
    for k, r in p.routes.items():
        if n0.get(k) is not r: flown.append(r)
for e in g.events:
    if e["ev"] in ("residual_early", "residual_late", "residual_area", "excursion_dropped"): print({k: v for k, v in e.items() if k != "tag"})
off = 0.0
for r in sorted(flown, key=lambda r: r.t0):
    off += r.t_home - r.t0
    print(f"part {r.part:6d} drone {r.sysid:2d} t0 {r.t0:6.0f} home {r.t_home:6.0f} land {r.t_land:6.0f} search {r.search_s():5.0f} {'spot' if r.spot else 'PAD'} told {r.report_hold().t1:.0f}")
# expected finds
rng = np.random.default_rng(1); a = d["area"]
cells = np.array([a.xy(a.cu[i], a.cw[j]) for i, j in a.open])
half = s.inp.footprint_across_m / 2
P = cells[rng.integers(0, len(cells), 4000)] + rng.uniform(-5, 5, (4000, 2))
nst = np.where(rng.random(4000) < 0.2, 0.0, rng.uniform(30, 1800, 4000)); nst = np.where(rng.random(4000) < 0.1, 1800.0, nst)
seen = np.full(4000, np.inf); told = np.full(4000, np.inf)
for r in flown:
    end = r.report_hold().t1
    for lg in r.legs:
        if not lg.search: continue
        A, B = np.array(lg.a[:2]), np.array(lg.b[:2]); L = np.linalg.norm(B - A)
        if L < 1e-6: continue
        u = (B - A) / L; q = P - A; al = q @ u; ac = np.abs(q @ np.array([-u[1], u[0]]))
        tt = lg.t0 + np.clip(al, 0, L) / L * (lg.t1 - lg.t0)
        ok = (ac <= half) & (al > -23) & (al < L + 23) & (tt >= nst)
        ok2 = ok & (end <= 2400)
        seen = np.where(ok2 & (tt < seen), tt, seen); told = np.where(ok2 & (end < told), end, told)
fnd = np.isfinite(seen)
print(f"outer sites found {fnd.mean():.3f}  (missed: never-flown-after {1-fnd.mean():.3f}); appear->seen mean {np.mean((seen-nst)[fnd]):.0f} s; appear->told {np.mean((told-nst)[fnd]):.0f} s; "
      f"out-of-home drone-s {off:.0f}; flights {len(flown)}; wall {time.time()-t_wall:.0f} s")
