import sys, time, cProfile, pstats, pickle
sys.path.insert(0, ".")
from cdawn.eval import batch
from cdawn.autonomy import bridge as br
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}}, "log_dir": None, "use_tuned": False}
sim = batch.make_sim(job); done = False
while sim.t < 712.0:
    if not done and sim.t >= 700.0:
        sid = sim.conveyor.roster.owner(17); name = next(n for n, a in sim.agents.items() if a.sysid == sid)
        sim.fail_uav(name); done = True
    sim.step()
g = sim.gcs; s = g.turns.s; view = g.turns.view(s)
spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
print("lead", g.bridge_lead, "refresh", g.plan_refresh, "spares", spares, "t_eff", s.t_eff, "landing_budget", s.landing_budget, "swap", s.swap, "last_landing", s.last_landing_s())
nxt = next((j for j in view.turns(spares[0], 0) if s.launches_on(j) and s.takeoff_at(j) >= 712 - 1e-9), None)
print("spare next turn", nxt, s.takeoff_at(nxt) if nxt else None)
owner_map = {j: view.owner(j) for j in range(1, 120)}
import collections, math
st = collections.Counter(); calls = collections.Counter(); orig = br._Check.clear_span
def cs(self, r, t1, t2):
    if abs(t1 - r.t0) < 1e-9: k = "takeoff"
    elif abs(t1 - r.t_go) < 1e-9: k = "transit"
    elif abs(t1 - r.t_join) < 1e-9: k = "follow+home"
    else: k = "wait+descent"
    calls[k] += 1; st[k] += max(0, int((t2 - t1) / 0.5))
    return orig(self, r, t1, t2)
br._Check.clear_span = cs
t0 = __import__("time").perf_counter()
r = br.plan(s, 17, spares[0], 712.0 + g.bridge_lead, view.owner, tuple(g.bridges.values()) + tuple(g.switch_routes.values()),
            spares=spares, reach_fraction=g.bridge_reach, takeoff_slack_s=g.bridge_slack)
print("calls", dict(calls), "samples spanned", dict(st), round(__import__("time").perf_counter() - t0, 1))
