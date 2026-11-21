"""Probe (twin, Flight 1's case on the fix): at the switch-off, which drones on their pads could bridge entry 17 with
a route down in time for their own next turn (bridge.plan with land_by), spares and rostered drones alike.
    python probe_pad_bridges.py <worktree> <t_off>"""
import math, sys, time
from pathlib import Path
WT = Path(sys.argv[1]); T_OFF = float(sys.argv[2]); sys.path.insert(0, str(WT))
from cdawn.autonomy import bridge as br  # noqa: E402
from cdawn.eval import batch  # noqa: E402
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}}, "log_dir": None, "use_tuned": False}
sim = batch.make_sim(job)
BER = [(86.2, 1e-5), (127.6, 1.0), (256.6, 1e-2), (298.8, 0.0)]
done = False
while sim.t < T_OFF + 12.0:
    while BER and sim.t >= BER[0][0]:
        sim.set_param("ber", BER.pop(0)[1])
    if not done and sim.t >= T_OFF:
        sid = sim.conveyor.roster.owner(17)
        sim.fail_uav(next(n for n, a in sim.agents.items() if a.sysid == sid)); done = True
    sim.step()
g = sim.gcs; s = g.turns.s; view = g.turns.view(s); t = sim.t
spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
end = s.last_landing_s()
print(f"t {t:.1f}; spares {spares}; ordered {[(k, r.sysid, round(r.t0), round(r.t_land)) for k, r in g.bridges.items()]}")
for f in g.fleet.values():
    tel = f.tel
    if tel is None or not tel["on_ground"] or tel.get("state") != "PAD_READY":
        continue
    x = f.sysid
    nxt = next((j for j in view.turns(x, 0) if s.launches_on(j) and s.takeoff_at(j) >= t - 1e-9), None)
    land_by = min(math.inf if end is None else end - s.landing_budget,
                  math.inf if nxt is None else s.takeoff_at(nxt) - s.landing_budget - s.swap)
    w = time.time()
    r = br.plan(s, 17, x, t + g.bridge_lead, view.owner, tuple(g.bridges.values()) + tuple(g.switch_routes.values()),
                spares=spares, reach_fraction=g.bridge_reach, takeoff_slack_s=g.bridge_slack, land_by=land_by)
    print(f"{f.name} sysid {x} spare={x in spares} next turn {nxt} @ {None if nxt is None else round(s.takeoff_at(nxt),1)} "
          f"land_by {round(land_by,1)}: {None if r is None else {k: round(v, 1) if isinstance(v, float) else v for k, v in r.as_dict().items() if k in ('t0','t_join','t_leave','t_land')}} ({time.time()-w:.1f} s)")
