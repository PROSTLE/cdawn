"""Step 2's case in the twin (fleet 20, R_COMM 50, seed 1, switch off of entry 17's drone at 700 s) to 900 s, with the
wall time of every GCS step and every agent step: which call stalls a runner?"""
import sys, time
sys.path.insert(0, ".")
from cdawn.eval import batch
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}}, "log_dir": None, "use_tuned": False}
sim = batch.make_sim(job)
def timed(name, f):
    def w(*a, **k):
        t0 = time.perf_counter(); r = f(*a, **k); d = time.perf_counter() - t0
        if d > 0.5:
            print(f"t {sim.t:.1f}: {name} {d:.1f} s wall", flush=True)
        return r
    return w
sim.gcs.step = timed("gcs.step", sim.gcs.step)
for n, ag in sim.agents.items():
    ag.step = timed(f"{n}.step", ag.step)
done = False
while sim.t < 900.0:
    if not done and sim.t >= 700.0:
        sid = sim.conveyor.roster.owner(17); name = next(n for n, a in sim.agents.items() if a.sysid == sid)
        sim.fail_uav(name); done = True; print("switched off", name, flush=True)
    sim.step()
    for e in sim.gcs.events[-5:] if hasattr(sim.gcs, "events") else []:
        pass
print("done")
