"""B05 step 2: why does the twin's GCS order no bridge for the switch-off of entry 17 at 700 s (`bridge_none`)? Flies the
dry run's case to mission time 712 s, then evaluates each condition of `GCSBrain`'s bridge loop for every spare."""
import math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from cdawn.eval import batch
from cdawn.autonomy import bridge as br
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}}, "log_dir": None, "use_tuned": False}
sim = batch.make_sim(job)
done = False
while sim.t < 712.0:
    if not done and sim.t >= 700.0:
        sid = sim.conveyor.roster.owner(17); name = next(n for n, a in sim.agents.items() if a.sysid == sid)
        sim.fail_uav(name); done = True
    sim.step()
g = sim.gcs; s = g.turns.s; view = g.turns.view(s); t = sim.t
spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
by_sysid = {f.sysid: f for f in g.fleet.values()}
print("t", t, "spares", spares, "bridges", list(g.bridges))
for x in spares:
    f = by_sysid.get(x)
    tel = f.tel if f else None
    print("spare", f.name if f else x, "on_ground", tel and tel["on_ground"], "state", tel and tel.get("state"),
          "busy_until", g._bridge_busy.get(x), "battery_fault", f.battery_fault if f else None,
          "roster_h", tel and tel.get("roster_h"), "t_eff", g.t_eff)
    r = br.plan(s, 17, x, t + g.bridge_lead, view.owner, tuple(g.bridges.values()) + tuple(g.switch_routes.values()),
                spares=spares, reach_fraction=g.bridge_reach, takeoff_slack_s=g.bridge_slack)
    print("  br.plan ->", None if r is None else r.as_dict())
    nxt = next((j for j in view.turns(x, 0) if s.launches_on(j) and s.takeoff_at(j) >= t - 1e-9), None)
    print("  its next turn", nxt, None if nxt is None else round(s.takeoff_at(nxt), 1))
