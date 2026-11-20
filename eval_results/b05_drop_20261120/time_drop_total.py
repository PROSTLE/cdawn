"""B05 review F2 twin filter: `time_drop.py`'s case (the combined uavsim flight's in the twin: fleet 20, R_COMM 50,
seed 1, `inject_combined.jsonl`, T_MAX_BATTERY 20 -> 15 min at mission 1250 s), with the wall time of EVERY agent and
GCS step summed per tick from 1245 s to 1260 s (time_drop.py printed only steps over 0.5 s). Gate: the ticks at the
drop total at most 2 s wall on the Mac (07 D179, F2).
    python eval_results/b05_drop_20261120/time_drop_total.py <code root> [t_end]"""
import sys, time
from collections import defaultdict
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(ROOT))
from cdawn.backends.uavsim.inject import load_schedule  # noqa: E402
from cdawn.eval import batch  # noqa: E402
T_END = float(sys.argv[2]) if len(sys.argv) > 2 else 1260.0
sched = load_schedule(Path(__file__).resolve().parents[1] / "uavsim_b05_20261119/combined/inject_combined.jsonl")
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}}, "log_dir": None, "use_tuned": False}
sim = batch.make_sim(job)
names = {}
per_tick = defaultdict(lambda: [0.0, 0.0, 0.0, ""])     # t -> agents, gcs, worst single step, its owner


def twin_name(n):            # the uavsim drone -> the twin drone holding its turn (entry 14, fly_twin_combined.py)
    if n not in names:
        sid = sim.conveyor.roster.owner(14)
        names[n] = next(x for x, ag in sim.agents.items() if ag.sysid == sid)
    return names[n]


def timed(name, kind, f):
    def w(*a, **k):
        t0 = time.perf_counter(); r = f(*a, **k); d = time.perf_counter() - t0
        if sim.t >= 1245.0:
            row = per_tick[round(sim.t, 1)]
            row[kind] += d
            if d > row[2]:
                row[2], row[3] = d, name
        return r
    return w


sim.gcs.step = timed("gcs", 1, sim.gcs.step)
for n, ag in sim.agents.items():
    ag.step = timed(n, 0, ag.step)
k = 0
print("code", ROOT.name, flush=True)
while sim.t < T_END:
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
base = sorted(a + g for a, g, _, _ in per_tick.values())[len(per_tick) // 2]
print(f"ticks from 1245 s: {len(per_tick)}, median agents + GCS per tick {base:.3f} s wall")
print("ticks over 0.25 s wall (t, agents, gcs, total, worst step):")
for t, (a, g, w, who) in sorted(per_tick.items()):
    if a + g > 0.25:
        print(f"  t {t:7.1f}  agents {a:6.2f}  gcs {g:5.2f}  total {a + g:6.2f} s  worst {who} {w:.2f} s")
drop = [(t, a + g) for t, (a, g, _, _) in per_tick.items() if 1250.0 <= t < 1252.0]
print(f"at the drop (ticks 1250-1252 s): {sum(x for _, x in drop):.2f} s wall in all; largest tick "
      f"{max(x for _, x in drop):.2f} s")
