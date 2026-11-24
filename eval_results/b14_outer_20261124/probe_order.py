"""Option "in-range search" (note from the parallel session; twin, estimate, nothing flown): how much of an outer-search
piece's search time could be in reach of the line (residual_report_range_fraction x R_COMM, 3-D, of a line drone on
station or the GCS) by choosing the order and direction of its lanes and its launch time, against the order flown.
    python probe_order.py <repo> <R_COMM> <seed> [stop s]
For every piece ordered by the stop time: the share flown (its own order, its own launch) and the best share over the
four serpentine variants (lanes forward/backward x first lane up/down, patches forward/backward) and launch delays of
0..one sweep half-period in 10 s steps. No route check, no battery check: an upper bound on what reordering gives."""
import math, sys
from pathlib import Path
REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
RC, SEED = float(sys.argv[2]), int(sys.argv[3])
T_STOP = float(sys.argv[4]) if len(sys.argv) > 4 else 400.0
import yaml
from cdawn.config.loader import SCENARIOS_DIR
from cdawn.eval.batch import make_sim
import cdawn.autonomy.residual as R
profiles = yaml.safe_load((SCENARIOS_DIR / "eval_profiles.yaml").read_text())
job = {"scenario": "uavsim_forest_1000", "seed": SEED, "profile": "baseline", "fleet": 24, "params": {"R_COMM": RC},
       "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": None, "vary": True, "schedule": profiles["baseline"]}
sim = make_sim(job)
g = next(v for v in vars(sim).values() if hasattr(v, "residual"))
while sim.t < T_STOP:
    sim.step()
s = g.turns.s
res = g.residual
reach = res.rep.range_fraction * s.inp.r_comm_m
tm = R._timing(s, res.slack_s)
ts = [x for x in (s.clock.t0 + k * 1.0 for k in range(3000))]
w = [s.w_at(x) for x in ts]
turns = [ts[i] for i in range(1, len(w) - 1) if (w[i] - w[i - 1]) * (w[i + 1] - w[i]) < 0]
half = (turns[1] - turns[0]) if len(turns) > 1 else 300.0


def share(legs):
    n = tot = 0
    for lg in legs:
        if not lg.search:
            continue
        t = lg.t0
        while t < lg.t1:
            n += R._in_reach(s, R._leg_at(lg, t, s.inp.a_max_mps2), t, reach)
            tot += 1
            t += 4.0
    return n / max(tot, 1), tot * 4.0


def variants(patches):
    for pord in (patches, patches[::-1]):
        for rev in (False, True):
            for flip in (False, True):
                out = []
                for segs in pord:
                    ss = segs[::-1] if rev else segs
                    ss = [(q, p) for p, q in ss] if flip else list(ss)
                    out.append(ss)
                yield out


key_of = {}
for k, r in sorted(res.routes.items()):
    idx = k % R.EARLY_KEY
    patches = res._early[idx] if k >= R.EARLY_KEY else res._parts[k]
    flown, secs = share(r.legs)
    start = r.legs[0].a
    first_search = next(i for i, lg in enumerate(r.legs) if lg.search)
    t_start = r.legs[0].t0
    best, best0, best60 = (flown, 0.0, "flown"), (flown, 0.0, "flown"), (flown, 0.0, "flown")
    for vi, var in enumerate(variants(patches)):
        for d in range(0, int(half) + 1, 10):
            core = R._core(s, start, t_start + d, var, tm["z_hi"])
            sh, _ = share(core)
            if sh > best[0]:
                best = (sh, d, vi)
            if d == 0 and sh > best0[0]:
                best0 = (sh, d, vi)
            if d <= 60 and sh > best60[0]:
                best60 = (sh, d, vi)
    print(f"R_COMM {RC:g} seed {SEED} piece {k}: search {secs:.0f} s, in reach as flown {flown:.3f}, best reorder "
          f"{best[0]:.3f} (variant {best[2]}, launch +{best[1]:.0f} s); no delay {best0[0]:.3f} (variant {best0[2]}); "
          f"delay <= 60 s {best60[0]:.3f} (variant {best60[2]}, +{best60[1]:.0f} s)", flush=True)
print("sweep half-period", round(half, 1))
