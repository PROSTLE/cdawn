"""B02 fifth review: the line the analyser gives on HEAD for landing budgets from 45 s down to 30 s (owed item "decide
apron.landing_budget_s with the analyser at all three ranges", not answered in the fifth Result). The budget is counted
from the scheduled descent start; B08 and B09 measured descent start -> disarm 27.3-28.0 s in uavsim (34 landings).
Estimate from the analyser only: nothing here was flown.

    python eval_results/b02_review5_20261118/budget_sweep.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import relay  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

ep = load_params()
for budget in (45, 40, 38, 36, 34, 32, 30):
    sc = load_scenario("uavsim_forest_500").with_overrides({"apron": {"landing_budget_s": float(budget)}})
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<b>")
    for r in (50, 75, 100):
        f = relay.conveyor_feasibility(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, None)
        print(f"budget {budget} s  R_COMM {r:3d}: timed {f.get('timed')}, airborne {f.get('airborne')}, covered "
              f"{f.get('covered_fraction')}, period {f.get('period_s')}, fleet needed {f.get('fleet_needed')}, reason "
              f"'{f.get('reason')}'")
