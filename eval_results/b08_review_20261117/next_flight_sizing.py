"""B08 review: which fleets and battery limits give the analyser a line that can be timed, for the
flights the review asks for next. Arithmetic from the analyser, not a flight.

    python eval_results/b08_review_20261117/next_flight_sizing.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc = load_scenario("uavsim_forest_500")
ep = load_params()
w = build_world(sc, 1)
for fleet in (8, 12, 16, 18):
    man = parse_manifest(make_manifest(sc, w, fleet), "<b08 review>")
    for r in (100, 50):
        for tmax in (600.0, 1200.0):
            inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, tmax)
            ch = fm.design(inp)
            if not ch.feasible:
                print(f"fleet {fleet:2d}, R_COMM {r:3d}, T_MAX {tmax / 60:.0f} min: no line ({ch.reason})")
                continue
            tm = fm.step_timing(ch, inp)
            print(f"fleet {fleet:2d}, R_COMM {r:3d}, T_MAX {tmax / 60:.0f} min: {ch.n_slots} slots ({ch.n_link} link), "
                  f"covered {100 * ch.covered_fraction:.1f} %, needs {ch.fleet_needed}, period {ch.period_s:.1f} s, "
                  f"fill {tm.fill_period_s:.1f} s, timing ok {tm.ok}{'' if tm.ok else ' (' + str(tm.reason) + ')'}")
