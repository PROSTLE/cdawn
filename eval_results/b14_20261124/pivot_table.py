"""B14 analyser table: the pivot line's candidates at each R_COMM and relay spacing (analyser output, not a simulation).

    python eval_results/b14_20261124/pivot_table.py 50 0.8,0.85,0.9,0.95
"""
import sys, time
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm, pivot as pv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

sc = load_scenario(sys.argv[3] if len(sys.argv) > 3 else "uavsim_forest_1000"); ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<b14>")
r = float(sys.argv[1])
for fr in [float(x) for x in sys.argv[2].split(",")]:
    t0 = time.time()
    inp = replace(fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, 24), spacing_fraction=fr)
    print(f"R_COMM {r:g} spacing {fr:g} (hop {inp.hop_m:.1f} m, lane {inp.footprint_across_m * (1 - inp.lane_overlap):.1f} m)", flush=True)
    best = pv.design(inp, log=lambda m: print(m, flush=True))
    if best:
        ch, info = best
        tm = fm.step_timing(ch, inp)
        print(f"  BEST {info['kind']} gate {ch.gate_xy} pivot {ch.pivot_xy} theta {ch.pivot_theta * 57.2958:.1f} deg "
              f"ray {ch.pivot_ray_m:.0f} m fix {ch.pivot_fix_m:.0f} m p {ch.pivot_p:g}: slots {ch.n_link}+{ch.n_search}, "
              f"fleet {ch.fleet_needed}, cover {ch.covered_fraction:.3f}, pass {ch.pass_s:.0f} s, period {ch.period_s:.1f} s, "
              f"sortie {ch.sortie_s:.0f} s, home {ch.time_home_s:.0f} s, closest rest/step {ch.min_pair_m:.1f}/{ch.min_pair_step_m:.1f} m, "
              f"longest hop {ch.max_hop_m:.1f} m, pad {ch.min_pad_m:.1f} m, slot speed {ch.max_slot_speed_mps:.2f} m/s, "
              f"slide peak {tm.max_slide_speed_mps:.2f} m/s (limit {inp.v_max_mps / fm.SLIDE_MARGIN:.2f}), "
              f"step {tm.step_s:.1f} s, tip accel {pv.tip_accel(*ch.pivot_xy, ch.pivot_dir, ch.pivot_ray_m, ch.pivot_box, ch.pivot_theta, ch.pivot_p, inp.search_speed_mps):.2f} m/s2, "
              f"timed {tm.ok}", flush=True)
    print(f"  ({time.time() - t0:.0f} s)", flush=True)
