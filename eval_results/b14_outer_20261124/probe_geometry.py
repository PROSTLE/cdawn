"""Ideation probe (twin, no flight scored): the pivot line's geometry and the outer-search pieces against it.
    python probe_geometry.py <repo> <R_COMM> <seed>
Builds the 1 km twin as fly.py does, steps it to the first outer-search orders, and prints: the chain (slots, hop,
ray length, sweep period), the ray tip's distance from the GCS, and for every ordered piece the share of its search
seconds within report reach (residual_report_range_fraction x R_COMM, 3-D) of a ray slot on station, per the schedule."""
import math, sys, json
from pathlib import Path
REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
RC, SEED = float(sys.argv[2]), int(sys.argv[3])
import yaml
from cdawn.config.loader import SCENARIOS_DIR
from cdawn.eval.batch import make_sim, vary_schedule, _apply
profiles = yaml.safe_load((SCENARIOS_DIR / "eval_profiles.yaml").read_text())
job = {"scenario": "uavsim_forest_1000", "seed": SEED, "profile": "baseline", "fleet": 24, "params": {"R_COMM": RC},
       "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": None, "vary": True, "schedule": profiles["baseline"]}
sim = make_sim(job)
g = sim.gcs if hasattr(sim, "gcs") else None
if g is None:
    g = next(v for k, v in vars(sim).items() if hasattr(v, "residual"))
T_STOP = float(sys.argv[4]) if len(sys.argv) > 4 else 400.0
while sim.t < T_STOP:
    sim.step()
s = g.turns.s
ch, inp = s.ch, s.inp
print("slots", ch.n_slots, "pivot", ch.pivot, "period_s", round(ch.period_s, 1), "w_lo/hi", round(ch.w_lo, 1), round(ch.w_hi, 1))
print("zs", s.zs, "R_SAFE", inp.min_sep_m, "R_COMM", inp.r_comm_m, "footprint across/along", inp.footprint_across_m,
      inp.footprint_along_m, "lane_overlap", inp.lane_overlap, "v_max", inp.v_max_mps, "search v", inp.search_speed_mps,
      "gcs", inp.gcs_xy, "t_max", inp.t_max_s)
gx, gy = inp.gcs_xy
ts = [s.clock.t0 + k * 5.0 for k in range(int(2400 / 5))]
tip = [s.point(t, float(ch.n_slots)) for t in ts]
ws = [s.w_at(t) for t in ts]
print("tip dist from GCS min/max", round(min(math.dist(p, (gx, gy)) for p in tip), 1), round(max(math.dist(p, (gx, gy)) for p in tip), 1))
# sweep half period: time between w extremes
ext = [ts[i] for i in range(1, len(ws) - 1) if (ws[i] - ws[i-1]) * (ws[i+1] - ws[i]) < 0]
print("sweep turns at", [round(x) for x in ext[:8]])
print("hop", round(math.dist(s.point(ts[100], 1.0), s.point(ts[100], 2.0)), 1), round(math.dist(s.point(ts[100], ch.n_slots-1.0), s.point(ts[100], float(ch.n_slots))), 1))
res = g.residual
reach = res.rep.range_fraction * inp.r_comm_m
print("report reach", reach, "area m2", None if res._area is None else round(res._area.area_m2),
      "parts", len(res._parts), "early", len(res._early))
for k, r in sorted(res.routes.items()):
    n = tot = 0
    for lg in r.legs:
        if not lg.search:
            continue
        t = lg.t0
        while t < lg.t1:
            p = r.pos(s, t)
            near = min(math.hypot(math.dist(p[:2], s.point(t, q)), p[2] - s.zs) for q in range(1, ch.n_slots + 1))
            n += near <= reach
            tot += 1
            t += 2.0
    print("piece", k, "drone", r.sysid, "t0", round(r.t0), "t_land", round(r.t_land), "search_s", round(r.search_s()),
          "in-reach share of search", round(n / max(tot, 1), 3),
          "lane dist from GCS", [round(math.dist(lg.a[:2], (gx, gy))) for lg in r.legs if lg.search][:6])
