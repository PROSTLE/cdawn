"""B05 step 2: how long does the GCS's bridge search take for the switch-off of entry 17? bridge_probe.py's case (twin,
fleet 20, R_COMM 50, seed 1) flown to mission time 712 s, then `bridge.plan` timed as `GCSBrain`'s bridge loop calls it.
In `uavsim` the runner stalled 10-21 s after the loss, each stall ending at a `bridge_none` (step 2's README)."""
import sys, time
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
g = sim.gcs; s = g.turns.s; view = g.turns.view(s)
spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
for t in (712.0, 744.0, 776.0):
    for x in spares:
        t0 = time.perf_counter()
        r = br.plan(s, 17, x, t + g.bridge_lead, view.owner, tuple(g.bridges.values()) + tuple(g.switch_routes.values()),
                    spares=spares, reach_fraction=g.bridge_reach, takeoff_slack_s=g.bridge_slack)
        print(f"t {t}: br.plan(entry 17, spare {x}) {time.perf_counter() - t0:.2f} s wall, t0 {None if r is None else r.t0}")
