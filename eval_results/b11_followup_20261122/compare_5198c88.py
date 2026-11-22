"""Main's start rule (07 D209, D210, `formation.design_start`) against the friend's 5198c88 rule (his D204 + D205),
rebuilt on main's primitives, on one start (R_COMM m, R_SAFE m, T_MAX min). Usage: python compare_5198c88.py <repo> <rc> <rs> <tm> [--as-built]"""
import sys; sys.path.insert(0, sys.argv[1])
from dataclasses import replace
from cdawn.autonomy import formation as fm
from cdawn.config import load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

sc = load_scenario("uavsim_forest_500"); w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<t>")
CEIL, STEP = sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None)

def friend(inp):
    """5198c88: design_fit; else at each R' fit_spacing over {fallback} U {base + k x 0.02}, prefer hops inside live R."""
    inp2, ch = fm.design_fit(inp)
    if ch.feasible and fm.step_timing(ch, inp2).ok:
        return inp2, ch
    wide = tuple(float(f) for f in inp.spacing_fallback)
    grid, k = set(wide), 1
    while inp.spacing_fraction + k * 0.02 <= max(wide) + 1e-9:
        grid.add(round(inp.spacing_fraction + k * 0.02, 9)); k += 1
    grid = tuple(sorted(grid)); first = None; k = 1
    while inp.r_comm_m + k * STEP <= CEIL + 1e-9:
        r3 = replace(inp, r_comm_m=inp.r_comm_m + k * STEP)
        i3 = fit(r3, grid); c3 = fm.design(i3)
        if c3.feasible and fm.step_timing(c3, i3).ok:
            if c3.max_hop_m <= inp.r_comm_m + fm.TOL_M:
                return i3, c3
            first = first or (i3, c3)
        k += 1
    return first or (inp2, ch)

def narrowest(inp, wider):
    """`fit_spacing` as it was on 19ff025, which 5198c88 was built on (07 D199 before main's D200): the first that flies."""
    if fm.flies(inp):
        return inp
    for f in wider:
        cand = replace(inp, spacing_fraction=float(f))
        if f > inp.spacing_fraction + fm.TOL_M and fm.flies(cand):
            return cand
    return inp

fit = narrowest if "--as-built" in sys.argv else fm.fit_spacing

def show(i, c, live):
    if not (c.feasible and fm.step_timing(c, i).ok):
        return "refused"
    tag = "" if c.max_hop_m <= live + 1e-6 else " HOP>R"
    return f"R' {i.r_comm_m:g} @ {i.spacing_fraction:.2f} hop {c.max_hop_m:.1f}{tag} cov {c.covered_fraction:.3f} fleet {c.fleet_needed}"

rc, rs, tm = (float(a) for a in sys.argv[2:5])   # --as-built: his fit_spacing (narrowest)
inp = fm.inputs_from_scenario(sc, man, rc, rs, tm * 60.0)
if fm.flies(inp):
    print(f"   R_COMM {rc:g} R_SAFE {rs:g} T_MAX {tm:g}: a line at the live range, both leave it alone")
else:
    a = show(*fm.design_start(inp, CEIL, STEP), rc); b = show(*friend(inp), rc)
    print(f"{'  ' if a == b else '**'} R_COMM {rc:g} R_SAFE {rs:g} T_MAX {tm:g}: main {a} | friend {b}")
