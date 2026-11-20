"""The combined uavsim flight's case in the twin (fleet 20, R_COMM 50, seed 1, its `inject_combined.jsonl` applied as
`fly_twin_combined.py` applies it) to 1320 s, with the wall time of every GCS and agent step over 0.5 s from 1200 s on:
does the T_MAX_BATTERY drop at 1250 s (the unwind, the land-outs, the bridge recall) stall a runner?
In `uavsim` the runner logged no `state` for 2.0 and 2.64 s of simulation time just after the drop.
    python eval_results/b05_stall_20261120/time_drop.py <code root>"""
import sys, time
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(ROOT))
from cdawn.backends.uavsim.inject import load_schedule  # noqa: E402
from cdawn.eval import batch  # noqa: E402
sched = load_schedule(Path(__file__).resolve().parents[1] / "uavsim_b05_20261119/combined/inject_combined.jsonl")
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}}, "log_dir": None, "use_tuned": False}
sim = batch.make_sim(job)
names = {}


def twin_name(n):            # the uavsim drone -> the twin drone holding its turn (entry 14, fly_twin_combined.py)
    if n not in names:
        sid = sim.conveyor.roster.owner(14)
        names[n] = next(x for x, ag in sim.agents.items() if ag.sysid == sid)
    return names[n]


def timed(name, f):
    def w(*a, **k):
        t0 = time.perf_counter(); r = f(*a, **k); d = time.perf_counter() - t0
        if d > 0.5 and sim.t >= 1200.0:
            print(f"t {sim.t:.1f}: {name} {d:.1f} s wall", flush=True)
        return r
    return w


sim.gcs.step = timed("gcs.step", sim.gcs.step)
for n, ag in sim.agents.items():
    ag.step = timed(f"{n}.step", ag.step)
k = 0
print("code", ROOT.name, flush=True)
while sim.t < 1320.0:
    while k < len(sched) and sim.t >= float(sched[k]["t"]):
        m = sched[k]; k += 1
        if m["cmd"] == "radio":
            sim.set_radio(twin_name(m["name"]), bool(m["on"]))
        elif m["cmd"] == "emergency":
            sim.emergency(float(m["x"]), float(m["y"]), spawn_site=False)
        elif m["cmd"] == "set_param":
            sim.set_param(m["name"], float(m["value"]))
        print(f"t {sim.t:.1f}: {m['cmd']} {m.get('name', '')} {m.get('value', m.get('on', ''))}", flush=True)
    sim.step()
print("done")
