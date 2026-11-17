"""B02 sixth session, F3: where the analyser plans a returning drone to hold over its own pad on the return layer
before its descent (`landing_start_s` - `time_home_s` > 0), at the scenario's landing budget, for R_COMM 40-120 m and
T_MAX_BATTERY 10-20 min (R_SAFE 20). Estimate from the analyser only; a long hold broke R_SAFE on the apron in gate
item 2's `rotations` case (budget_gate2_probe.txt).

    python eval_results/b02_worker6_20261118/hold_sweep.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

ep = load_params()
sc = load_scenario("uavsim_forest_500")
if len(sys.argv) > 1:
    sc = sc.with_overrides({"apron": {"landing_budget_s": float(sys.argv[1])}})
wd = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, wd, len(wd.pads)), "<h>")
print(f"landing budget {sc.num('apron.landing_budget_s'):g} s")
for tmax in (10, 12, 15, 18, 20):
    row = []
    for r in range(40, 125, 5):
        ch = fm.design(fm.inputs_from_scenario(sc, man, float(r), ep.r_safe_m, tmax * 60.0))
        if not ch.feasible:
            row.append(f"{r}:-")
            continue
        hold = ch.landing_start_s - ch.time_home_s
        row.append(f"{r}:{hold:.0f}" + ("!" if hold > 5.0 else ""))
    print(f"T_MAX {tmax:2d} min  " + " ".join(row))
