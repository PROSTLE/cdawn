"""What blocks the spare's take-off column (twin, schedule only)? For each launch second in [--t0, --t1], the first
sample of the climb that is within one separation of traffic, by kind: a scheduled drone's apron column (take-off or
landing, which pad, how far) or a scheduled drone's point (which phase, how high).
    python eval_results/fault_recovery_20261122/takeoff_block.py --rcomm 50 --seed 1 --t0 1270 --t1 2060"""
import argparse, math, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdawn.autonomy import bridge as br, conveyor as cv, formation as fm  # noqa: E402
from cdawn.eval import batch  # noqa: E402
import fly_switchoff as fs  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument("--rcomm", type=float, default=50.0); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--t0", type=float, default=1270.0); ap.add_argument("--t1", type=float, default=2060.0); a = ap.parse_args()
job = {"scenario": "uavsim_forest_500", "seed": a.seed, "profile": "baseline", "schedule": [], "fleet": fs.fleet_for(a.rcomm, 1),
       "params": {"R_COMM": a.rcomm}, "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": False, "use_tuned": False, "vary": True}
sim = batch.make_sim(job)
while sim.gcs.turns is None or sim.t < 2.0:
    sim.step()
g = sim.gcs; s = g.turns.s; view = g.turns.view(s); inp = s.inp; m = inp.min_sep_m; z_hi = s.zs + 2 * m
climb_s = inp.arm_to_air_s + g.bridge_slack + fm.leg_time(z_hi - inp.takeoff_handoff_m, inp.climb_max_mps, inp.a_max_mps2)
x = [y for y in s.fleet_sysids if y not in s.roster.sysids][0]; pad = s.pads[x]
e_mid = s.clock.last_step((a.t0 + a.t1) / 2)
chk = br._Check(s, e_mid, x, a.t0, view.owner, (), [], g.bridge_slack)
padof = {}
for j, pl in chk.traffic.pads.items():
    for p in pl:
        padof.setdefault((round(p[0], 1), round(p[1], 1)), []).append(j)
print(f"spare {x} pad {pad}; landing budget {s.landing_budget:.1f} s; arm_to_air {inp.arm_to_air_s} s + slack {g.bridge_slack}; "
      f"return layer {s.zr:.1f} m, search {s.zs:.1f} m, cruise {z_hi:.1f} m; climb {climb_s:.1f} s")
kinds = Counter(); first_k = {}
for t0 in range(int(a.t0), int(a.t1)):
    r = br.Route(e_mid, x, pad, t0, t0 + climb_s, z_hi, t0 + climb_s, math.inf, math.inf, pad, (0, 0), 0, math.inf, 0, 0)
    hit = None
    for k in range(int(math.ceil(t0 / br.CHECK_DT_S)), int(math.floor((t0 + climb_s) / br.CHECK_DT_S)) + 1):
        b = br.band(s, r, k * br.CHECK_DT_S)
        for it in chk.traffic.at(k):
            if it[0] == "p":
                d = br._seg_dist(it[1], pad, b[1], max(b[0], 1.0)); what = f"point z={it[1][2]:.0f} at {math.dist(it[1][:2], pad):.0f} m"
            else:
                d = br._col_dist(pad, (max(b[0], 1.0), b[1]), it[1], (1.0, it[2]))
                ents = padof.get((round(it[1][0], 1), round(it[1][1], 1)), [])
                tk = k * br.CHECK_DT_S
                ph = [("takeoff" if s.takeoff_at(j) <= tk <= s.takeoff_at(j) + 30 else "landing", j) for j in ents
                      if s.takeoff_at(j) <= tk <= s.takeoff_at(j) + 30 or s.descent_start(j) <= tk <= s.descent_start(j) + s.landing_budget]
                what = f"apron column {ph} pad {math.dist(it[1], pad):.1f} m away"
            if d < m - 1e-6:
                hit = (round(k * br.CHECK_DT_S - t0, 1), what); break
        if hit:
            break
    kinds[hit[1].split(" ")[0] + " " + hit[1].split(" ")[1] if hit else "clear"] += 1
    if t0 % 15 == 0:
        print(t0, hit or "clear")
print(kinds)
