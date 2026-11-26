"""What `formation.design_start` flies on a world (analyser output, not a simulation): the band (07 D222) or the pivot
line (brief B14), with the time the choice takes.

    python eval_results/b14_20261124/start_choice.py <scenario> <R_COMM,...> [fleet]
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm, pivot as pv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

sc = load_scenario(sys.argv[1]); ep = load_params()
fleet = int(sys.argv[3]) if len(sys.argv) > 3 else 24
man = parse_manifest(make_manifest(sc, build_world(sc, 1), fleet), "<b14>")
for r in [float(x) for x in sys.argv[2].split(",")]:
    t0 = time.time()
    inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, fleet)
    got, ch = fm.design_start(inp, sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None))
    t1 = time.time()
    band = fm.fit_band(inp)
    bch = fm.design(band) if band is not inp else None
    tm = fm.step_timing(ch, got)
    print(f"R_COMM {r:g}: flies {'pivot ' + str(got.pivot) if got.pivot else ('band ' + str(got.sweep_band) if got.sweep_band else 'whole-area line')} "
          f"spacing {got.spacing_fraction:g}: slots {ch.n_link}+{ch.n_search}, fleet {ch.fleet_needed}, cover {ch.covered_fraction:.3f}, "
          f"period {ch.period_s:.1f} s, pass {ch.pass_s:.0f} s, timed {tm.ok}; band alone covers "
          f"{bch.covered_fraction if bch else float('nan'):.3f}; choice took {t1 - t0:.0f} s", flush=True)
