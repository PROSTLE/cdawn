"""07 D199 diagnosis on the tree given as first argument (run on defa352): see README.md, "What refused". Twin code, no flight."""
import sys, math
sys.path.insert(0, sys.argv.pop(1))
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
    spacing = min(inp.hop_m, lane)
    span = width-2*edge; n_full = math.ceil(span/spacing)+1
    for n in range(17, 9, -1):
        c = fm._geometry_split(inp, n, n_full, spacing, edge)
        if isinstance(c, str): print(rs, n, "split:", c); continue
        es = [(fm.entry_point(g, inp)) for g in c]
        print(rs, n, "split shapes", len(c), "entry", sum(e is not None for e in es))
        fake = fm.Chain(True, "", n_link=n, n_search=0, n_search_full=n_full)
        # fake classic with n slots: run design_split with slide_max inf
        import cdawn.autonomy.formation as F
        orig = F.step_timing
        F.step_timing = lambda ch, i: F.StepTiming(False, "x") if ch is fake else orig(ch, i)
        got = F._design_split(inp, fake)
        F.step_timing = orig
        if got is not None:
            print("   design_split:", got.n_slots, round(got.covered_fraction,3), got.fleet_needed, got.reason, got.sweep_mps); break
