import sys, time
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm, pivot as pv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world
sc = load_scenario("uavsim_forest_1000"); ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<b14>")
r = float(sys.argv[1]); fr = float(sys.argv[2]) if len(sys.argv) > 2 else 0.8
inp = replace(fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, 24), spacing_fraction=fr)
shs = pv.shapes(inp)
for key, s in shs:
    print(key, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items() if k not in ("box",)})
key, s = shs[0]
t0 = time.time()
for n in (16, 14, 12):
    g = pv.build(inp, s, n, s["theta_corner"])
    print(n, "p", getattr(g, "pivot_p", g), "w", g.w_lo, g.w_hi)
    c = fm._check(g, inp)
    print("  check", c if isinstance(c, str) else (c.min_pair_m, c.min_pair_step_m, c.max_hop_m, c.min_pad_m, c.max_slot_speed_mps), time.time() - t0)
    if not isinstance(c, str):
        print("  cover", pv.coverage(c, inp)[0])
        tm = fm.step_timing(replace(c, period_s=1e9), inp)
        print("  step", tm.ok, tm.reason, tm.step_s, tm.slide_s, tm.entry_xy, time.time() - t0)
        sz = fm._sizing(inp, c)
        print("  size", sz, time.time() - t0)
