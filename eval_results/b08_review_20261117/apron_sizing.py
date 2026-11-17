import sys, dataclasses, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world
sc = load_scenario("uavsim_forest_500"); ep = load_params(); w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<review>")
inp0 = fm.inputs_from_scenario(sc, man, 100, ep.r_safe_m, ep.t_max_battery_s)
print("input fields:", [f.name for f in dataclasses.fields(inp0)])
print("pads:", len(inp0.pads_xy), "params r_safe", ep.r_safe_m, "t_max", ep.t_max_battery_s)
tk = [f.name for f in dataclasses.fields(inp0) if 'takeoff' in f.name or 'land' in f.name]
print("apron fields:", tk, {k: getattr(inp0, k) for k in tk})
def row(r, **kw):
    inp = dataclasses.replace(fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s), **kw)
    ch = fm.design(inp); tm = fm.step_timing(ch, inp)
    return f"feasible {ch.feasible}, slots {ch.n_slots} (link {ch.n_link}), covered {100*ch.covered_fraction:.1f} %, fleet {ch.fleet_needed}, period {ch.period_s:.1f} s, fill {tm.fill_period_s:.1f} s, timing ok {tm.ok}" + ("" if tm.ok else " ("+str(tm.reason)+")")
import itertools
names = tk
for r in (50, 75, 100):
    print("R_COMM", r)
    for tko, lnd in ((19, 45), (26, 45), (26, 34), (30, 34), (19, 34)):
        kw = {}
        for n in names:
            if 'takeoff' in n: kw[n] = float(tko)
            if 'land' in n: kw[n] = float(lnd)
        print(f"   take-off {tko} s, landing {lnd} s: {row(r, **kw)}")
