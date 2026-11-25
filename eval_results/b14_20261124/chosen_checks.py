"""The check numbers of the two lines `design_start` chose on the 1 km mirror (analyser output), rebuilt from their
shape keys (start_choice_fast.txt): R_COMM 50 (0, 0, 0, 1.0) at 0.95, R_COMM 100 (0, 0, 0, 0.7) at 0.95."""
import math, sys
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm, pivot as pv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world
sc = load_scenario("uavsim_forest_1000"); ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<b14>")
for r, key in ((50.0, (0, 0, 0, 1.0)), (100.0, (0, 0, 0, 0.7))):
    inp = replace(fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, 24), spacing_fraction=0.95, pivot=key)
    ch = fm.design(inp); tm = fm.step_timing(ch, inp)
    print(f"R_COMM {r:g}: gate {ch.gate_xy} half-angle {math.degrees(ch.pivot_theta):.1f} deg (corner {math.degrees(ch.pivot_theta / key[3]):.1f}) "
          f"ray {ch.pivot_ray_m:.0f} m fix {ch.pivot_fix_m:.0f} m slots {ch.n_link}+{ch.n_search} fleet {ch.fleet_needed} "
          f"cover {ch.covered_fraction:.3f} period {ch.period_s:.1f} s pass {ch.pass_s:.0f} s sortie {ch.sortie_s:.0f} s; "
          f"closest rest/step {ch.min_pair_m:.1f}/{ch.min_pair_step_m:.1f} m (R_SAFE+buffer {inp.min_sep_m:g}), longest hop {ch.max_hop_m:.1f} "
          f"(spacing {inp.hop_m:.1f}), pad {ch.min_pad_m:.1f} m, slot speed {ch.max_slot_speed_mps:.2f}, slide peak {tm.max_slide_speed_mps:.2f} "
          f"(limit {inp.v_max_mps / fm.SLIDE_MARGIN:.2f}), step {tm.step_s:.1f} s, tip accel "
          f"{pv.tip_accel(*ch.pivot_xy, ch.pivot_dir, ch.pivot_ray_m, ch.pivot_box, ch.pivot_theta, ch.pivot_p, inp.search_speed_mps):.2f} "
          f"(limit {inp.a_max_mps2 / fm.SLIDE_MARGIN:.2f}) m/s2, timed {tm.ok}", flush=True)
