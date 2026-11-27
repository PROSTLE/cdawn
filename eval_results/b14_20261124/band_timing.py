"""Print the 1 km inputs and the band line's step timing (analyser), the baseline B14 compares against."""
import sys
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

sc = load_scenario("uavsim_forest_1000")
ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<b14>")
for r in (50.0, 100.0):
    inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, 24)
    if r == 50.0:
        print({k: v for k, v in inp.__dict__.items() if k != "pads_xy"})
        print("pads x", min(p[0] for p in inp.pads_xy), max(p[0] for p in inp.pads_xy),
              "y", min(p[1] for p in inp.pads_xy), max(p[1] for p in inp.pads_xy))
    b = fm.fit_band(inp)
    ch = fm.design(b)
    tm = fm.step_timing(ch, b)
    print(f"R_COMM {r}: band {b.sweep_band} spacing {b.spacing_fraction} slots {ch.n_link}+{ch.n_search} "
          f"period {ch.period_s:.1f} sortie {ch.sortie_s:.1f} home {ch.time_home_s:.1f} fleet {ch.fleet_needed} "
          f"cov {ch.covered_fraction:.3f} pass {ch.pass_s:.1f} vslot {ch.max_slot_speed_mps:.2f} reason {ch.reason!r}")
    print(f"   step: climb {tm.climb_s:.1f} slide {tm.slide_s:.1f} enter {tm.enter_s:.1f} takeoff {tm.takeoff_s:.1f} "
          f"vertical {fm.takeoff_vertical_s(b):.1f} step {tm.step_s:.1f} fill {tm.fill_period_s:.1f} "
          f"apron hold {fm.takeoff_apron_s(b, tm.entry_xy):.1f} gate {ch.gate_xy} entry {tm.entry_xy}")
