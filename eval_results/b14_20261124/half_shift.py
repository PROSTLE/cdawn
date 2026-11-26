"""Brief B14 variant 3 (estimate, not built): gapped rays (relay spacing longer than the camera lane) with the ray shifted
half a spacing inward on alternate passes. Prints, for the longest gapped ray of each shape and half-angle the analyser
sizes, its one-pass coverage and the union of the two shifted passes. The shift itself (a radial slide at each sweep
end) is not checked for separation, timing or the fence: the union is an upper bound, labelled estimate.

    python eval_results/b14_20261124/half_shift.py <R_COMM> <spacing>
"""
import sys
from dataclasses import replace
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm, pivot as pv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

sc = load_scenario("uavsim_forest_1000"); ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<b14>")
r, fr = float(sys.argv[1]), float(sys.argv[2])
inp = replace(fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, 24), spacing_fraction=fr)
x0, x1, y0, y1 = inp.extent
xs = np.arange(x0 + 2.5, x1, 5.0); ys = np.arange(y0 + 2.5, y1, 5.0)
X, Y = np.meshgrid(xs, ys)
for key, s in pv.shapes(inp, kinds=("hop",)):
    for th in pv.THETA_FRACTIONS:
        got = pv.longest(inp, s, th)
        if isinstance(got, str):
            print(f"stem {s['stem']:5.1f} gate {s['gate'][0]:7.1f} theta {th:.2f}: nothing flies ({got})", flush=True)
            continue
        ch, _fix = got
        a = pv.covered_xy(ch, inp, X, Y)
        stem = ch.pivot_stem_m
        shifted = replace(ch, pivot_c=tuple(c if c <= stem + 1e-9 else c - s["spacing"] / 2.0 for c in ch.pivot_c),
                          pivot_fix_m=max(ch.pivot_fix_m - s["spacing"] / 2.0, 0.0))
        b = pv.covered_xy(shifted, inp, X, Y)
        print(f"stem {s['stem']:5.1f} gate {s['gate'][0]:7.1f} theta {th:.2f}: {ch.n_link}+{ch.n_search} slots, fleet "
              f"{ch.fleet_needed}, one pass {a.mean():.3f}, two shifted passes {(a | b).mean():.3f} (estimate), "
              f"pass {ch.pass_s:.0f} s", flush=True)
