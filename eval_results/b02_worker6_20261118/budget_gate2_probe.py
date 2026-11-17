"""B02 sixth session, F3: gate item 2's `rotations` case (clock fleet, no loss, seed 1) at landing budgets 45, 40, 38 and
36 s and R_COMM 50, 75, 100, with the analyser's landing pattern beside it: how long a returning drone holds over its
own pad on the return layer before its descent (`landing_start_s` - `time_home_s`, 0 = it lands on arrival).

    python eval_results/b02_worker6_20261118/budget_gate2_probe.py [budget ...]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.eval.conveyor_harness import World, clock_fleet, run_case  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

ep = load_params()
budgets = [float(b) for b in sys.argv[1:]] or [45.0, 40.0, 38.0, 36.0]
for budget in budgets:
    sc = load_scenario("uavsim_forest_500").with_overrides({"apron": {"landing_budget_s": budget}})
    wd = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, wd, len(wd.pads)), "<p>")
    for r in (50.0, 75.0, 100.0):
        w = World.build(sc, man, r, ep.r_safe_m, ep.t_max_battery_s)
        ch = w.ch
        hold = ch.landing_start_s - ch.time_home_s
        res = run_case(w, clock_fleet, "rotations", 0.0, 1, 3.0 * ch.n_slots * ch.period_s)
        print(f"budget {budget:g} s R_COMM {r:g}: slots {ch.n_slots}, period {ch.period_s:.2f} s, hold over pad "
              f"{hold:.1f} s; rotations: closest pair {res.min_pair_m:.2f} m, breach ticks {res.breach_ticks}"
              f"{'' if not res.breach_ticks else f' ({res.breach_kind}, first at {res.first_breach.t:.1f} s)'}", flush=True)
