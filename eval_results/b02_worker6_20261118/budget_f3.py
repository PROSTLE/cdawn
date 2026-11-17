"""B02 sixth session, F3: the analyser's line for landing budgets 45, 40, 38, 36 s at R_COMM 50, 75, 100 on this
tree (estimate, not flown), with the fleet it needs and whether the line can be timed.

    python eval_results/b02_worker6_20261118/budget_f3.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import relay  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

ep = load_params()
for budget in [float(b) for b in sys.argv[1:]] or (45, 40, 38, 36):
    sc = load_scenario("uavsim_forest_500").with_overrides({"apron": {"landing_budget_s": float(budget)}})
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<b>")
    for r in (50, 75, 100):
        f = relay.conveyor_feasibility(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, None)
        print(f"budget {budget} s  R_COMM {r:3d}: timed {f.get('timed')}, slots {f.get('airborne')}, covered "
              f"{f.get('covered_fraction')}, period {f.get('period_s')} s, fill {f.get('fill_period_s')}, "
              f"fleet needed {f.get('fleet_needed')}, sortie {f.get('sortie_s')}, reason '{f.get('reason')}'")
