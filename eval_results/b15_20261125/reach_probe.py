"""How much of the uncovered area is within radio reach of the line at some phase of its sweep (analysis, twin geometry)."""
import sys; sys.path.insert(0, "."); import numpy as np, math
from cdawn.twin.sim import Simulation
from cdawn.autonomy import residual as rs, formation as fm
for rc in (50.0, 100.0):
    sim = Simulation("uavsim_forest_1000", seed=1, fleet=24, log_dir=False, overrides={"policy": {"mode": "conveyor"}}, params_override={"R_COMM": rc})
    for _ in range(3): sim.step()
    p = sim.gcs.residual; s = p._sched; ch, inp = s.ch, s.inp
    a = p._area
    print("R", rc, "slots", ch.n_slots, "w", ch.w_lo, ch.w_hi, "gate", ch.gate_xy, "entry", s.tm.entry_xy, "period", ch.period_s, "sweep", ch.sweep_mps, "zs", s.zs,
          "footprint", inp.footprint_across_m, inp.footprint_along_m, "lane", inp.footprint_across_m*(1-inp.lane_overlap), "overlap", inp.lane_overlap, "landing", s.landing_budget, "swap", s.swap, "t_eff", s.t_eff)
    for w in (ch.w_lo, 0, ch.w_hi):
        print("  pts at", w, [tuple(round(c) for c in q[:2]) for q in fm._points(ch, w, list(range(1, ch.n_slots + 1)))])
    cells = np.array([a.xy(a.cu[i], a.cw[j]) for i, j in a.open])
    ws = np.linspace(ch.w_lo, ch.w_hi, 41)
    D = np.full((len(cells), len(ws)), 1e9)
    for k, w in enumerate(ws):
        P = np.array(fm._points(ch, w, list(range(1, ch.n_slots + 1))), float)
        D[:, k] = np.sqrt(((cells[:, None] - P[None]) ** 2).sum(-1)).min(1)
    for R in (rc, rc + 30, rc + 60, rc+80):
        m = D <= R
        print(f"  reach {R}: ever {m.any(1).mean()*len(cells)*a.cell_m2/1e4:.1f} ha of {len(cells)*a.cell_m2/1e4:.1f}; phase-mean {m.mean()*len(cells)*a.cell_m2/1e4:.1f} ha")
    for part in p._early: print("  piece lanes", [len(x) for x in part], "s", [round(v) for v in rs.duration_s(s, part, list(s.pads.values())[0], 3.0, rep=p.rep)])
    print("  patches", [[(tuple(round(c) for c in l[0]), tuple(round(c) for c in l[1])) for l in q] for q in rs.lanes(a, ch, inp)])
