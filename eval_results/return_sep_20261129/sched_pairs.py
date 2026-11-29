"""Planned separation of the line's own schedule (no flying): every line entry's `Schedule.where` sampled every DT s,
closest pairs among airborne setpoints. python sched_pairs.py <root> --rcomm R --rsafe S [--tmax M] [--t0 T]"""
import argparse, itertools, math, sys
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("root"); ap.add_argument("--rcomm", type=float, default=50); ap.add_argument("--rsafe", type=float, default=20)
ap.add_argument("--tmax", type=float, default=20); ap.add_argument("--t0", type=float, default=0.0)
ap.add_argument("--dt", type=float, default=0.5)
ap.add_argument("--scenario", default="uavsim_forest_1000"); ap.add_argument("--fleet", type=int, default=24)
a = ap.parse_args()
sys.path.insert(0, str(Path(a.root).resolve()))
from cdawn.eval import batch
from cdawn.autonomy import conveyor as cv
job = {"scenario": a.scenario, "seed": 1, "profile": "baseline", "schedule": [], "fleet": a.fleet,
       "params": {"R_COMM": a.rcomm, "R_SAFE": a.rsafe, "T_MAX_BATTERY": a.tmax},
       "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": False, "use_tuned": False}
sim = batch.make_sim(job)
s = next(ag.conv for ag in sim.agents.values() if getattr(ag, "conv", None) is not None)
m = s.inp.min_sep_m
import time as _tm
_t0 = _tm.time(); _air = [e for e in range(1, s.last_entry + 1) if s.exit_step(e) >= s.changes[-1][3]]
_meet = getattr(s, "_end_waits_meet", None)
print(f"fast steps {len(s.fast)}; end check {(_meet(_air) if _meet else 'n/a')} in {_tm.time() - _t0:.2f} s")
print(f"R_COMM {a.rcomm} R_SAFE {a.rsafe}: min_sep {m:.2f}, zs {s.zs:.1f} zr {s.zr:.1f}, period {s.ch.period_s:.1f} s, "
      f"time_home {s.ch.time_home_s:.1f} s, apron {getattr(s.ch, 'apron_mode', '?')}, line_end {s.line_end_t}, last_entry {s.last_entry}")
ents = range(1, s.last_entry + 1)
t_end = s.last_landing_s()
worst = {}
t = a.t0
while t <= t_end:
    pts = {}
    for e in ents:
        pad = s.pads[s.roster.owner(e)]
        sp = s.where(t, e, pad)
        if sp.phase != cv.PAD and sp.pos[2] > 1.0:
            pts[e] = (sp.phase, sp.pos)
    for e1, e2 in itertools.combinations(sorted(pts), 2):
        d = math.dist(pts[e1][1], pts[e2][1])
        if d < m - 1e-6 and (e1, e2) not in worst or (e1, e2) in worst and d < worst[(e1, e2)][0]:
            if d < m - 1e-6:
                worst[(e1, e2)] = (round(d, 2), round(t, 1), pts[e1][0], [round(v, 1) for v in pts[e1][1]], pts[e2][0], [round(v, 1) for v in pts[e2][1]])
    t += a.dt
rows = sorted(worst.items(), key=lambda kv: kv[1][0])
print(f"pairs planned below min_sep {m:.2f} m: {len(rows)}; below R_SAFE {a.rsafe}: {sum(r[1][0] < a.rsafe for r in rows)}")
for k, v in rows[:15]:
    print(k, v)
