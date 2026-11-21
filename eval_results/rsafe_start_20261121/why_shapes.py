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
rc = float(sys.argv[1])
for rs in [float(a) for a in sys.argv[2].split(',')]:
    inp = fm.inputs_from_scenario(sc, man, rc, rs, 1200.0)
    ax, sign, un, width, gap, wmin, wmax = fm._frame(inp)
    lane = inp.footprint_across_m*(1-inp.lane_overlap); edge=lane/2
    span = width-2*edge; n_full = math.ceil(span/min(inp.hop_m,lane))+1; sp_full = span/(n_full-1)
    # replicate _geometry's candidate list
    hop, sep = inp.hop_m, inp.min_sep_m
    g0 = fm._geometry(inp, n_full, n_full, sp_full, edge)
    base = g0 if not isinstance(g0,str) else None
    half_along = inp.footprint_along_m/2; w_lo, w_hi = wmin+half_along, wmax-half_along
    gw = inp.gcs_xy[1]; w_start=min(max(gw,w_lo),w_hi)
    search_u = tuple(edge+k*sp_full for k in range(n_full))
    b0 = fm.Chain(feasible=True, reason="", axis=ax, sign=sign, u_near=un, w_lo=w_lo, w_hi=w_hi, w_start=w_start, n_search=n_full, n_search_full=n_full, search_u=search_u)
    firsts = [fm._xy(b0, search_u[0], ww) for ww in fm._sweep_samples(b0)]
    tot=ok=ent=0; good=[]
    for gi, gf in enumerate(fm.GATE_FRACTIONS):
        ga = (inp.gcs_xy[0]+sign*gf*hop, inp.gcs_xy[1])
        if min(math.dist(ga,p) for p in inp.pads_xy) < sep: continue
        d_arm=[math.dist(ga,p) for p in firsts]; dmin,dmax=min(d_arm),max(d_arm)
        for si, slack in enumerate(fm.ARM_SLACK):
            for ri, rf in enumerate(fm.ARM_RADIUS):
                lam, rho = dmax*(1+slack), rf*sep; fold=fm.ARM_FOLD_MARGIN*dmin
                if fold <= 4*rho: continue
                b = max((lam-2*math.pi*rho-math.sqrt(fold*fold-16*rho*rho))/2, 0.0)
                if (lam-b)/2-math.pi*rho < 0: continue
                for extra in (0,1):
                    m = max(math.ceil(lam/hop-fm.TOL_M),2)+extra
                    if lam/m < sep: continue
                    for side in (1.0,-1.0):
                        tot+=1
                        c = replace(b0, gate_xy=ga, n_link=m, arm_hops=m, arm_hop_m=lam/m, arm_len_m=lam, arm_mid_m=b, arm_radius_m=rho, arm_side=side)
                        got = fm._check(c, inp)
                        if isinstance(got,str): continue
                        ok+=1
                        e = fm._entry_point(got, inp)
                        if e is None: continue
                        ent+=1
                        tm = fm.step_timing(got, inp)
                        sz = fm._sizing(inp, got)
                        good.append(((m,(gi,si,ri,extra)), side, e, round(tm.step_s,1), sz if isinstance(sz,str) else (round(sz['period_s'],1), sz['fleet_needed'])))
    print(rs, "first", None if isinstance(g0,str) else (g0.n_link, round(g0.arm_len_m,1), g0.arm_side), "cands", tot, "pass_check", ok, "with_entry", ent)
    for gd in sorted(good)[:6]: print("   ", gd)
