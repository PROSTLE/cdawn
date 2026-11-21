"""07 D199 diagnosis on the tree given as first argument (run on defa352): see README.md, "What refused". Twin code, no flight."""
import sys, math
sys.path.insert(0, sys.argv.pop(1))
import numpy as np
from dataclasses import replace
from cdawn.config import load_scenario, parse_manifest
from cdawn.twin.world import build_world
from cdawn.twin.sim import make_manifest
from cdawn.autonomy import formation as fm
sc = load_scenario("uavsim_forest_500")
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<p>")
rc, rs = float(sys.argv[1]), float(sys.argv[2])
inp = fm.inputs_from_scenario(sc, man, rc, rs, 1200.0)
print("extent", inp.extent, "gcs", inp.gcs_xy, "fence", inp.fence)
pads = np.array(inp.pads_xy); print("pads x", sorted(set(pads[:,0].round(1))), "y", sorted(set(pads[:,1].round(1))))
ax, sign, un, width, gap, wmin, wmax = fm._frame(inp)
lane = inp.footprint_across_m*(1-inp.lane_overlap); edge=lane/2
print("axis", ax, "sign", sign, "width", width, "lane", lane, "hop", inp.hop_m)
span = width-2*edge; n_full = math.ceil(span/min(inp.hop_m,lane))+1; sp_full = span/(n_full-1)
for full, spacing in ((True, sp_full), (False, min(inp.hop_m, lane))):
    g = fm._geometry(inp, n_full, n_full, spacing, edge)
    if isinstance(g, str): print("geom", full, g); continue
    print("geom", full, "gate", g.gate_xy, "n_link", g.n_link, "arm_len", round(g.arm_len_m,1), "min_pair", round(g.min_pair_m,1), "step", round(g.min_pair_step_m,1), "pad", round(g.min_pad_m,1))
    e = fm._entry_point(g, inp); print("  entry", e)
    # diagnose
    sep = inp.min_sep_m + fm.ENTRY_MARGIN_M
    ws = np.array(fm._sweep_samples(g)); grid = fm._grid(g, ws, np.arange(fm.STEP_SAMPLES)/fm.STEP_SAMPLES)
    every = np.concatenate([grid[:,0].reshape(-1,2), grid[:,1:,:g.n_slots-1].reshape(-1,2)])
    beyond = grid[:,0,1:].reshape(-1,2)
    gate = np.array(g.gate_xy); x0,x1,y0,y1 = inp.fence
    for reach in (inp.hop_m, 2*inp.hop_m, 4*inp.hop_m):
        xs = np.arange(max(x0, gate[0]-reach), min(x1, gate[0]+reach)+1e-9, 2.0)
        ys = np.arange(max(y0, gate[1]-reach), min(y1, gate[1]+reach)+1e-9, 2.0)
        cand = np.stack(np.meshgrid(xs, ys), -1).reshape(-1,2)
        a = np.linalg.norm(cand[:,None]-pads[None],axis=-1).min(-1) >= sep
        b = np.array([np.linalg.norm(every-c,axis=-1).min() >= sep for c in cand])
        ok = cand[a&b]
        c1=c2=c3=0; found=None
        for p in ok:
            if fm._clear_of(pads, p[None], gate).min() < sep: c1+=1; continue
            if fm._clear_of(beyond, p[None], gate).min() < sep: c2+=1; continue
            if fm._clear_of(every, pads, p).min() < sep: c3+=1; continue
            if found is None or np.linalg.norm(p-gate) < np.linalg.norm(found-gate): found = p
        print(f"  reach {reach}: cand {len(cand)} padclear {a.sum()} slotclear {b.sum()} both {len(ok)} fail path-gate-pads {c1} path-gate-slots {c2} path-pads-in {c3} found {found}")
